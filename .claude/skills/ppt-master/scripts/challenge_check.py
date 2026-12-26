"""발표 PPT 모의 질문 검사: 근거 없는 숫자, 숨은 단점, 설명 없는 값 변경, 답 없는 질문을 찾는다.
쓰는 법: python3 challenge_check.py 새.pptx --claims 근거표.csv --qa 질문표.csv [--prev 이전.pptx]
        python3 challenge_check.py 새.pptx --list [--prev 이전.pptx]   (근거표를 쓰기 전 숫자 목록 뽑기)
근거표 열: 주장,값,상태,출처,쪽,단점,단점쪽,이전값,바뀐이유   (상태: 확정/가정/미확인. 값이 여러 개면 ; 로 나눔)
질문표 열: 질문,질문자,한줄답,근거쪽,출처,상태               (상태: 답있음/답없음)
종료 코드 0 = 통과. 표와 그림 속 글도 읽지만, 사진으로 넣은 글자는 못 읽는다(건수를 알려 줌).
필요: python-pptx (.claude/scripts/setup_tools.sh)"""
import argparse, csv, re, sys

UNIT = r'(?:mm|m/s²|km/h|kg|kN|N/mm|N|MPa|GPa|Hz|kHz|°|℃|%|G|g|V|A|W|kW|년|개월|일|원|만원|배|곳|개|초|dB|lx|μm)'
VAL = re.compile(r'(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(' + UNIT + r')(?![A-Za-z])')
ROLES = ('대표', '임원', '시스템', '전기', '조립', '구매')
TONE = re.compile(r'부록|APPENDIX', re.I)

def shapes(sh):
    for s in sh:
        if s.shape_type == 6: yield from shapes(s.shapes)
        else: yield s

def read(path):
    from pptx import Presentation
    out = []
    for i, sl in enumerate(Presentation(path).slides, 1):
        lines, pics = [], 0
        for s in shapes(sl.shapes):
            if getattr(s, 'has_table', False) and s.has_table:
                for r in s.table.rows: lines.append(' | '.join(c.text.replace('\n', ' ') for c in r.cells))
            elif s.has_text_frame:
                lines += [p for p in (''.join(r.text for r in q.runs) for q in s.text_frame.paragraphs) if p.strip()]
            elif s.shape_type == 13: pics += 1
        out.append({'n': i, 'lines': lines, 'text': '\n'.join(lines), 'pics': pics, 'app': bool(TONE.search('\n'.join(lines[:4])))})
    return out

norm = lambda v: re.sub(r'[\s,]', '', v)
def vals(t): return [norm(a + b) for a, b in VAL.findall(t)]
def rows(p, need):
    with open(p, encoding='utf-8-sig', newline='') as f: r = list(csv.DictReader(f))
    miss = [c for c in need if not r or c not in r[0]]
    if miss: sys.exit(f'{p}: 내용이 없거나 열이 없음 → {", ".join(miss)}')
    return [{k: (v or '').strip() for k, v in x.items() if k} for x in r]
def pages(s): return [int(x) for x in re.findall(r'\d+', s)]

def changed(new, old):
    """숫자만 다르고 나머지 글이 같은 줄 = 이전 발표와 달라진 값"""
    key = lambda l: re.sub(r'\s+', '', re.sub(r'\d[\d,.]*', '#', l))
    o = {}
    for s in old:
        for l in s['lines']:
            if '#' in key(l) and len(key(l)) > 5: o.setdefault(key(l), set()).add(l.strip())
    seen, out = set(), []
    for s in new:
        for l in s['lines']:
            k = key(l)
            if k in o and l.strip() not in o[k] and (k, l) not in seen and VAL.search(l):
                seen.add((k, l)); out.append((s['n'], sorted(o[k])[0], l.strip()))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('deck'); ap.add_argument('--claims'); ap.add_argument('--qa')
    ap.add_argument('--prev'); ap.add_argument('--list', action='store_true'); a = ap.parse_args()
    D = read(a.deck); last = len(D); ch = changed(D, read(a.prev)) if a.prev else []
    if a.list:
        if a.prev:
            now = {v for s in D for v in vals(s['text'])}
            gone = dict.fromkeys(v for s in read(a.prev) if not s['app'] for v in vals(s['text']) if v not in now)
            print('이전 발표 본문에 있었는데 지금 없는 값 (바뀌었으면 근거표 이전값·바뀐이유에 적기):', ', '.join(gone) or '-')
        for s in D: print(f"{s['n']}쪽{' (부록)' if s['app'] else ''}: {', '.join(dict.fromkeys(vals(s['text']))) or '-'}")
        for n, o, w in ch: print(f'이전과 다름 {n}쪽: {o}  →  {w}')
        return 0
    if not (a.claims and a.qa): sys.exit('--claims 와 --qa 가 필요함 (목록만 보려면 --list)')
    C = rows(a.claims, ['주장', '값', '상태', '출처', '쪽', '단점', '단점쪽', '이전값', '바뀐이유'])
    Q = rows(a.qa, ['질문', '질문자', '한줄답', '근거쪽', '출처', '상태'])
    bad = []; add = lambda k, w: bad.append((k, w))
    known = {v for c in C for v in vals(c['주장'] + ' ' + c['값'].replace(';', ' ; '))}
    for s in D:
        if s['app']: continue
        m = [v for v in dict.fromkeys(vals(s['text'])) if v not in known]
        if m: add('근거 없는 숫자', f"{s['n']}쪽: {', '.join(m)}")
    for c in C:
        nm = c['주장'][:40]
        if not c['출처']: add('출처 없음', nm)
        if c['상태'] not in ('확정', '가정', '미확인'): add('상태 없음', nm)
        ps = pages(c['쪽'])
        if not ps or any(p < 1 or p > last for p in ps): add('쪽 번호 틀림', f"{nm} → {c['쪽'] or '빈칸'}"); continue
        t = '\n'.join(D[p - 1]['text'] for p in ps)
        for v in vals(c['값'].replace(';', ' ; ')):
            if v not in vals(t): add('쪽에 그 값이 없음', f"{nm}: {v} ({c['쪽']}쪽)")
        if c['상태'] in ('가정', '미확인') and '[' + c['상태'] not in t: add('표시 빠짐', f"{nm}: {c['쪽']}쪽에 [{c['상태']}] 없음")
        if c['단점']:
            dp = [p for p in pages(c['단점쪽']) if 1 <= p <= last]
            if not dp: add('숨은 단점', f"{nm}: '{c['단점'][:30]}'이 어느 쪽에도 없음")
            elif all(D[p - 1]['app'] for p in dp): add('숨은 단점', f"{nm}: '{c['단점'][:30]}'이 부록에만 있음")
        if c['이전값'] and not c['바뀐이유']: add('이유 없는 변경', f"{nm}: {c['이전값']} → {c['값']}")
    prev = {v for c in C if c['바뀐이유'] for v in vals(c['이전값'].replace(';', ' ; '))}
    for n, o, w in ch:
        if not set(vals(o)) - set(vals(w)) <= prev: add('이유 없는 변경', f'{n}쪽: {o} → {w}')
    if len(Q) < 20: add('질문 부족', f'{len(Q)}개 (20개 이상)')
    for r in ROLES:
        if not any(r in q['질문자'] for q in Q): add('질문자 빠짐', r)
    for q in Q:
        nm = q['질문'][:40]
        if q['상태'] == '답없음': add('답 없는 질문', nm); continue
        if not q['한줄답'] or not q['출처']: add('답·출처 빈칸', nm)
        ps = pages(q['근거쪽'])
        if not ps or any(p < 1 or p > last for p in ps): add('근거쪽 틀림', f"{nm} → {q['근거쪽'] or '빈칸'}")
    print(f"{last}쪽, 주장 {len(C)}개, 질문 {len(Q)}개 / 걸린 것 {len(bad)}건")
    for k, w in bad: print(f'  [{k}] {w}')
    n = [s['n'] for s in D if s['pics']]
    if n: print(f"  참고: 그림 있는 쪽 {n} — 그림 속 글자는 눈으로 확인")
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main())
