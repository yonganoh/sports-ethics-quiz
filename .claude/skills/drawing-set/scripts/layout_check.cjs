#!/usr/bin/env node
// 이미지·슬라이드 HTML의 글자 넘침·겹침·바깥 나감을 자동으로 찾고 PNG를 뽑는다.
//
// 쓰는 법:
//   node layout_check.cjs 입력.html [--out 결과.png] [--width 1280] [--height 720]
//        [--scale 2] [--min-font 0] [--json] [--root 선택자]
//
// 하는 일:
//   1) 브라우저(Chromium)로 HTML을 그린다. 줄바꿈은 브라우저가 처리한다.
//   2) 글자가 들어 있는 모든 줄을 재서 아래 4가지를 찾는다.
//        넘침  : 글이 자기 칸(상자)보다 크게 삐져나옴
//        잘림  : 부모가 overflow:hidden 인데 글이 가려짐
//        바깥  : 글이 그림(캔버스) 밖으로 나감
//        겹침  : 서로 다른 요소의 글 줄이 겹침
//        작은글: --min-font 보다 작은 글자 (px)
//   3) 결과 PNG(입력과 같은 이름 .png)와, 문제가 있으면 빨간 테두리를 그린 *_문제.png 를 만든다.
//   4) 문제가 있으면 목록을 출력하고 종료 코드 1, 없으면 0.
//
// 주의: 서버 글꼴은 실제 PC와 다를 수 있다. 한글 글꼴이 없으면 경고를 낸다.

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

function parseArgs(argv) {
  const a = { file: null, out: null, width: 1280, height: 720, scale: 2, minFont: 0, json: false, root: null };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k === '--out') a.out = argv[++i];
    else if (k === '--width') a.width = +argv[++i];
    else if (k === '--height') a.height = +argv[++i];
    else if (k === '--scale') a.scale = +argv[++i];
    else if (k === '--min-font') a.minFont = +argv[++i];
    else if (k === '--root') a.root = argv[++i];
    else if (k === '--json') a.json = true;
    else if (!a.file) a.file = k;
  }
  return a;
}

// 브라우저 안에서 도는 검사 코드
function inPage(opts) {
  const EPS = 1.5;            // 1.5px 이하 오차는 무시
  const OVERLAP_MIN = 2;      // 겹친 폭·높이가 둘 다 2px 넘을 때만 겹침
  const root = opts.root ? document.querySelector(opts.root) : null;
  const canvas = root
    ? root.getBoundingClientRect()
    : { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };

  const label = (el) => {
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    else if (el.classList && el.classList.length) s += '.' + [...el.classList].join('.');
    return s;
  };
  const textOf = (el) => (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 24);

  // 글 줄 상자 모으기 (텍스트 노드마다 줄 단위 사각형)
  const lines = [];
  const scope = root || document.body;
  const walker = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    const el = n.parentElement;
    if (!el) continue;
    const st = getComputedStyle(el);
    if (st.visibility === 'hidden' || st.display === 'none' || +st.opacity === 0) continue;
    if (['SCRIPT', 'STYLE'].includes(el.tagName)) continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    for (const r of range.getClientRects()) {
      if (r.width < 1 || r.height < 1) continue;
      lines.push({ el, r: { left: r.left, top: r.top, right: r.right, bottom: r.bottom }, fs: parseFloat(st.fontSize) });
    }
  }

  const issues = [];
  const marks = [];
  const add = (type, el, msg, rect) => {
    issues.push({ type, where: label(el), text: textOf(el), msg });
    if (rect) marks.push({ type, rect });
  };

  // 1) 바깥: 글 줄이 캔버스 밖
  for (const l of lines) {
    const out = [];
    if (l.r.left < canvas.left - EPS) out.push('왼쪽 ' + Math.round(canvas.left - l.r.left) + 'px');
    if (l.r.right > canvas.right + EPS) out.push('오른쪽 ' + Math.round(l.r.right - canvas.right) + 'px');
    if (l.r.top < canvas.top - EPS) out.push('위 ' + Math.round(canvas.top - l.r.top) + 'px');
    if (l.r.bottom > canvas.bottom + EPS) out.push('아래 ' + Math.round(l.r.bottom - canvas.bottom) + 'px');
    if (out.length) add('바깥', l.el, '그림 밖으로 나감 (' + out.join(', ') + ')', l.r);
  }

  // 2) 넘침 / 잘림: 글 줄이 자기 상자(또는 overflow 숨김 조상) 밖
  const seenEl = new Set();
  for (const l of lines) {
    const el = l.el;
    // 넘침: 자기 상자의 안쪽 영역 기준
    const box = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const inline = cs.display === 'inline';
    if (!inline && !seenEl.has(el)) {
      seenEl.add(el);
      const dx = el.scrollWidth - el.clientWidth;
      const dy = el.scrollHeight - el.clientHeight;
      if (dx > EPS && el.clientWidth > 0) add('넘침', el, '가로로 ' + Math.round(dx) + 'px 넘침 (칸 폭 ' + Math.round(el.clientWidth) + 'px)', box);
      else if (dy > EPS && el.clientHeight > 0) add('넘침', el, '세로로 ' + Math.round(dy) + 'px 넘침 (칸 높이 ' + Math.round(el.clientHeight) + 'px)', box);
    }
    // 잘림: overflow 가 hidden/clip 인 조상 상자보다 글 줄이 큼
    for (let p = el; p && p !== document.documentElement; p = p.parentElement) {
      const ps = getComputedStyle(p);
      if (/(hidden|clip)/.test(ps.overflowX + ps.overflowY) && p !== document.body) {
        const pr = p.getBoundingClientRect();
        if (l.r.right > pr.right + EPS || l.r.bottom > pr.bottom + EPS || l.r.left < pr.left - EPS || l.r.top < pr.top - EPS) {
          add('잘림', el, '"' + label(p) + '" 칸에서 글이 가려짐', l.r);
          break;
        }
      }
    }
    // 작은 글
    if (opts.minFont && l.fs < opts.minFont - 0.01) add('작은글', el, '글자 ' + l.fs + 'px (기준 ' + opts.minFont + 'px 이상)', l.r);
  }

  // 3) 겹침: 서로 관계없는 요소의 글 줄끼리
  const related = (a, b) => a === b || a.contains(b) || b.contains(a);
  const reported = new Set();
  for (let i = 0; i < lines.length; i++) {
    for (let j = i + 1; j < lines.length; j++) {
      const A = lines[i], B = lines[j];
      if (related(A.el, B.el)) continue;
      const w = Math.min(A.r.right, B.r.right) - Math.max(A.r.left, B.r.left);
      const h = Math.min(A.r.bottom, B.r.bottom) - Math.max(A.r.top, B.r.top);
      if (w > OVERLAP_MIN && h > OVERLAP_MIN) {
        const key = label(A.el) + '|' + label(B.el) + '|' + textOf(A.el) + '|' + textOf(B.el);
        if (reported.has(key)) continue;
        reported.add(key);
        issues.push({ type: '겹침', where: label(A.el) + ' ↔ ' + label(B.el), text: '"' + textOf(A.el) + '" / "' + textOf(B.el) + '"', msg: '겹친 영역 ' + Math.round(w) + '×' + Math.round(h) + 'px' });
        marks.push({ type: '겹침', rect: { left: Math.max(A.r.left, B.r.left), top: Math.max(A.r.top, B.r.top), right: Math.min(A.r.right, B.r.right), bottom: Math.min(A.r.bottom, B.r.bottom) } });
      }
    }
  }
  return { issues, marks, lineCount: lines.length };
}

async function main() {
  const a = parseArgs(process.argv);
  if (!a.file) {
    console.error('사용법: node layout_check.cjs 입력.html [--out 결과.png] [--width 1280] [--height 720] [--scale 2] [--min-font 0] [--root 선택자] [--json]');
    process.exit(2);
  }
  const file = path.resolve(a.file);
  if (!fs.existsSync(file)) { console.error('파일이 없습니다: ' + file); process.exit(2); }
  const out = a.out ? path.resolve(a.out) : file.replace(/\.html?$/i, '') + '.png';

  let hasKo = true;
  try { hasKo = execSync('fc-list :lang=ko family', { encoding: 'utf8' }).trim().length > 0; } catch (e) { /* fc-list 없음: 건너뜀 */ }

  const { chromium } = require('playwright');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: a.width, height: a.height }, deviceScaleFactor: a.scale });
  await page.goto('file://' + file);
  await page.evaluate(() => document.fonts && document.fonts.ready);

  const res = await page.evaluate(inPage, { root: a.root, minFont: a.minFont });

  // 일반 PNG
  const shot = { path: out };
  if (a.root) { const el = await page.$(a.root); if (el) { await el.screenshot(shot); } else { await page.screenshot({ ...shot, fullPage: false }); } }
  else await page.screenshot({ ...shot, fullPage: false });

  // 문제 표시 PNG
  let marked = null;
  if (res.marks.length) {
    await page.evaluate((marks) => {
      for (const m of marks) {
        const d = document.createElement('div');
        d.style.cssText = 'position:fixed;pointer-events:none;z-index:2147483647;border:2px solid #e02020;background:rgba(224,32,32,.12);' +
          'left:' + m.rect.left + 'px;top:' + m.rect.top + 'px;width:' + (m.rect.right - m.rect.left) + 'px;height:' + (m.rect.bottom - m.rect.top) + 'px';
        document.body.appendChild(d);
      }
    }, res.marks);
    marked = out.replace(/\.png$/i, '') + '_문제.png';
    if (a.root) { const el = await page.$(a.root); await el.screenshot({ path: marked }); }
    else await page.screenshot({ path: marked, fullPage: false });
  }
  await browser.close();

  // 같은 문제 중복 줄이기
  const uniq = [];
  const seen = new Set();
  for (const i of res.issues) { const k = i.type + i.where + i.msg; if (!seen.has(k)) { seen.add(k); uniq.push(i); } }

  if (a.json) {
    console.log(JSON.stringify({ file, png: out, marked, fontsKorean: hasKo, checkedLines: res.lineCount, issues: uniq }, null, 2));
  } else {
    console.log('검사한 글 줄: ' + res.lineCount + '개 / 결과 PNG: ' + out);
    if (!hasKo) console.log('경고: 한글 글꼴이 없습니다. 대체 글꼴로 그려서 실제와 줄바꿈이 다를 수 있습니다.');
    if (!uniq.length) console.log('문제 없음');
    else {
      console.log('문제 ' + uniq.length + '건:');
      uniq.forEach((i, n) => console.log(' ' + (n + 1) + '. [' + i.type + '] ' + i.where + ' ' + (i.text ? '"' + i.text + '"' : '') + ' — ' + i.msg));
      console.log('표시한 그림: ' + marked);
    }
  }
  process.exit(uniq.length ? 1 : 0);
}

main().catch((e) => { console.error('검사 실패: ' + e.message); process.exit(2); });
