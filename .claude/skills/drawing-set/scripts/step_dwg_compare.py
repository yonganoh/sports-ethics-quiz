"""STEP ↔ DWG/DXF 1대1 대조: 부품마다 구멍 지름·개수, 외형 치수를 양쪽에서 읽어 비교한다.
쓰는 법: python3 step_dwg_compare.py --step STEP폴더 --dwg DWG폴더 [--code '정규식'] [--csv 결과.csv]
  파일 이름 속 품번(기본: 영문-숫자, 예 AB-01)으로 짝을 짓는다. 한 품번의 도면이 여러 장이면 합쳐서 본다.
  '다름' = 고쳐야 함(종료 코드 1). '확인' = 도구가 판정 못 함, 사람이 본다. 읽지 못한 것은 0건으로 치지 않는다.
필요: cadquery, ezdxf, ezdwg (.claude/scripts/setup_tools.sh)
못 보는 것: 구멍 위치, 깊이, 굽힘, 재질. 이것은 drawing-set 점검표로 따로 본다."""
import argparse, collections, csv, math, os, re, sys, tempfile

NUM = r'(\d+(?:\.\d+)?)'
TOL = 0.06

def files(root, exts):
    return [os.path.join(d, f) for d, _, fs in os.walk(root) for f in sorted(fs) if f.lower().endswith(exts)]

def read_step(path):
    import cadquery as cq
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
    shp = cq.Compound.makeCompound(cq.importers.importStep(path).vals())
    b = shp.BoundingBox()
    sweep, dias = collections.defaultdict(float), set()
    for f in shp.Faces():
        if f.geomType() != 'CYLINDER': continue
        ad = BRepAdaptor_Surface(f.wrapped); c = ad.Cylinder(); ax = c.Axis(); d = ax.Direction(); p = ax.Location()
        # 축을 방향 부호와 무관한 하나의 선으로 바꾼다 (여러 면으로 나뉜 같은 구멍을 1개로)
        v = [d.X(), d.Y(), d.Z()]; q = [p.X(), p.Y(), p.Z()]
        s = next((1 if x > 0 else -1 for x in v if abs(x) > 1e-6), 1); v = [x * s for x in v]
        t = sum(a * b_ for a, b_ in zip(q, v)); q = [round(a - t * b_, 1) + 0.0 for a, b_ in zip(q, v)]
        direct = c.Position().Direct()
        if (f.wrapped.Orientation() == TopAbs_REVERSED) != direct: continue  # 바깥 면(축·모서리 R) 제외
        dia = round(2 * c.Radius(), 2)
        ends = sorted((ad.FirstVParameter(), ad.LastVParameter()))
        sweep[(dia, tuple(round(x, 3) + 0.0 for x in v), tuple(q), round(ends[1] - ends[0], 1))] += abs(ad.LastUParameter() - ad.FirstUParameter())
    axes, walls = collections.defaultdict(set), collections.Counter()
    for (dia, v, q, _), a in sweep.items():
        if a > math.radians(350): axes[dia].add((v, q)); walls[dia] += round(a / math.tau)
    for e in shp.Edges():
        if e.geomType() == 'CIRCLE': dias.add(round(2 * BRepAdaptor_Curve(e.wrapped).Circle().Radius(), 2))
    return {'size': [round(x, 2) for x in (b.xlen, b.ylen, b.zlen)], 'holes': {d: len(s) for d, s in axes.items()}, 'walls': walls, 'dias': dias}

def read_dwg(path, tmp):
    import ezdxf
    used = None
    if path.lower().endswith('.dwg'):
        import ezdwg
        used = {e.dxf['anonymous_block_name']: e.dxf for e in ezdwg.read(path).modelspace().query('DIMENSION')}
        out = os.path.join(tmp, '%d.dxf' % abs(hash(path))); ezdwg.to_dxf(path, out); path = out
    doc = ezdxf.readfile(path); msp = doc.modelspace()
    call, dia, lin, unread = collections.Counter(), set(), set(), 0; scaled = 0
    body = lambda e: re.sub(r'(?<=\d),(?=\d{1,2}(?!\d))', '.', re.sub(r'%%[cC]|[⌀Φφ]', 'Ø', e.plain_text() if e.dxftype() == 'MTEXT' else e.dxf.text))  # 소수점이 쉼표인 치수
    def dim_text(s):
        nonlocal unread
        m = re.search(NUM, s)
        if not m: unread += 1; return
        (dia if 'Ø' in s else lin).add(round(float(m.group(1)), 2))
    # 치수는 도면에 실제로 보이는 글자(*D 블록)로 읽는다. 확대·축소 보기의 배율이 이미 반영된 값이다.
    for blk in doc.blocks:
        if re.fullmatch(r'\*D\d+', blk.name) and (used is None or blk.name in used):   # 안 쓰는 예전 치수 블록 제외
            t = [body(e) for e in blk if e.dxftype() in ('TEXT', 'MTEXT')]
            dim_text(' '.join(t))
            x = used and used[blk.name]; m = re.search(NUM, ' '.join(t))
            if x and m and x['dimtype'] == 'LINEAR' and '<>' in (x['text'] or '<>') and x.get('defpoint3'):
                an, p, q = math.radians(x['angle'] or 0), x['defpoint2'], x['defpoint3']
                if abs(abs((q[0]-p[0])*math.cos(an) + (q[1]-p[1])*math.sin(an)) - float(m.group(1))) > 0.06: scaled += 1
    for e in msp:
        if e.dxftype() in ('TEXT', 'MTEXT'):
            s = body(e)
            if '→' in s: continue                       # 변경 내용 표의 예전 값
            for n, d in re.findall(r'(\d+)\s*[x×\-]\s*Ø\s*' + NUM, s): call[round(float(d), 2)] += int(n)
            for d in re.findall(r'Ø\s*' + NUM, s): dia.add(round(float(d), 2))
    dia = {d for d in dia if d >= 1}                    # 흔들림·동심 공차(Ø0.05 등)는 구멍이 아님
    return call, dia, lin, unread, scaled

def near(v, vals): return any(abs(v - x) <= TOL for x in vals)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--step', required=True); ap.add_argument('--dwg', required=True)
    ap.add_argument('--code', default=r'[A-Z]{2,5}-\d{2,4}'); ap.add_argument('--csv'); a = ap.parse_args()
    code = lambda p: (re.findall(a.code, os.path.basename(p)) or [None])[-1]
    S, D = collections.defaultdict(list), collections.defaultdict(list)
    for p in files(a.step, ('.step', '.stp')): S[code(p)].append(p)
    for p in files(a.dwg, ('.dwg', '.dxf')): D[code(p)].append(p)
    rows = []; add = lambda c, k, w: rows.append((c, k, w))
    for g, name in ((S, 'STEP'), (D, '도면')):
        for p in g.pop(None, []): add('-', '확인', f'품번 없는 {name}: {os.path.basename(p)}')
    for c in sorted(set(S) - set(D)): add(c, '다름', 'STEP은 있고 도면이 없음')
    for c in sorted(set(D) - set(S)): add(c, '다름', '도면은 있고 STEP이 없음')
    nh = 0
    both = sorted(set(S) & set(D))
    with tempfile.TemporaryDirectory() as tmp:
        for c in both:
            call, dia, lin, unread = collections.Counter(), set(), set(), 0; scaled = 0
            try:
                ms = [read_step(p) for p in S[c]]
                for p in D[c]:
                    x = read_dwg(p, tmp); call += x[0]; dia |= x[1]; lin |= x[2]; unread += x[3]; scaled += x[4]
            except Exception as e:
                add(c, '다름', f'파일을 읽지 못함: {type(e).__name__} {e}'); continue
            if not dia and not lin: add(c, '다름', '도면에서 치수를 하나도 읽지 못함'); continue
            if scaled: add(c, '확인', f'확대·축소 보기 치수 {scaled}개: 보이는 글자와 실제 점 거리가 다름. CAD에서 열어 글자가 그대로인지 확인')
            if unread: add(c, '확인', f'읽지 못한 치수 {unread}개')
            if len(ms) > 1: add(c, '확인', f'같은 품번 STEP {len(ms)}개 (대칭품 등). 모두 비교함')
            for m in ms:
                for d, n in sorted(m['holes'].items()):
                    nh += n
                    if not near(d, dia): add(c, '다름', f'모델 구멍 Ø{d:g} {n}개가 도면에 없음')
                    else:
                        k = sum(v for q, v in call.items() if abs(q - d) <= TOL)
                        if k and k not in (n, m['walls'][d]): add(c, '확인', f'Ø{d:g} 개수: 모델 {n}, 도면 표기 합 {k}')
                for v in m['size']:
                    if not near(v, lin | dia): add(c, '확인', f'외형 {v:g}이 도면 치수에 없음')
            known = set().union(*(m['dias'] for m in ms))
            for d in sorted(dia):
                if not near(d, known): add(c, '다름', f'도면 Ø{d:g}가 모델에 없음')
    bad = sum(r[1] == '다름' for r in rows)
    print(f'대조한 품번 {len(both)}개, 모델 구멍 {nh}곳 / 다름 {bad}건, 확인 {len(rows) - bad}건')
    for r in sorted(rows, key=lambda r: (r[1] != '다름', r[0])): print('  [%s] %s: %s' % (r[1], r[0], r[2]))
    if a.csv:
        with open(a.csv, 'w', newline='', encoding='utf-8-sig') as f: csv.writer(f).writerows([('품번', '구분', '내용')] + rows)
    if not both: print('  짝이 맞는 품번이 없음 → 통과가 아님'); return 1
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main())
