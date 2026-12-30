// 動畫示意圖的排版檢查（給 tests/e2e_check.py 和 tests/anim_layout.py 用，在瀏覽器裡跑）。
// 把每張動畫 SVG 暫停在 0～6 秒每 0.25 秒，找出：字超出畫面、兩段字疊在一起。
// （字壓到線條這種要靠眼睛看對照圖：tests/anim_frames.py）
// 用法：(這個函式)(['seated_row.svg', ...], 'illus/anim/') → [[檔名, 問題, 字…, 發生的秒數範圍], ...]（同一個問題只列一次）
// 同時看 5 張（各有各的框，互不影響），比一張一張看快。
// 底部放寬 3 px：字框含字型下緣留白，中文字本身不會碰到。
(async (files, base) => {
  const W = 320, H = 200, EDGE = 1, BOTTOM = 3;
  const found = new Map(); // 問題 → [檔名, 問題, 字…, [最早秒數, 最晚秒數]]
  const add = (f, t, ...rest) => {
    const k = JSON.stringify([f, ...rest.slice(0, 3)]);
    if (found.has(k)) found.get(k).at(-1)[1] = t;
    else found.set(k, [f, ...rest, [t, t]]);
  };
  const visible = (el, root) => {
    for (let n = el; n && n !== root; n = n.parentNode) {
      if (getComputedStyle(n).opacity === '0') return false;
    }
    return true;
  };
  const overlap = (a, b) => a.x < b.x + b.width - 1 && b.x < a.x + a.width - 1 && a.y < b.y + b.height - 1 && b.y < a.y + a.height - 1;
  const queue = [...files];
  const worker = async () => {
    const box = document.createElement('div');
    box.style.cssText = 'position:fixed;left:0;top:0;width:320px;height:200px;opacity:0;pointer-events:none';
    document.body.append(box);
    try {
      for (let f = queue.shift(); f; f = queue.shift()) {
        const src = await (await fetch(base + f)).text();
        const doc = new DOMParser().parseFromString(src, 'image/svg+xml');
        const svg = document.importNode(doc.documentElement, true);
        box.replaceChildren(svg);
        svg.pauseAnimations();
        for (let t = 0; t < 6; t += 0.25) {
          svg.setCurrentTime(t);
          await new Promise((r) => requestAnimationFrame(() => r()));
          const texts = [...svg.querySelectorAll('text')].filter((el) => visible(el, svg))
            .map((el) => ({ s: el.textContent, b: el.getBBox() }));
          for (const { s, b } of texts) {
            if (b.x < EDGE || b.y < EDGE || b.x + b.width > W - EDGE || b.y + b.height > H + BOTTOM) {
              add(f, t, '字超出畫面', s, [b.x, b.y, b.width, b.height].map((v) => Math.round(v)));
            }
          }
          for (let i = 0; i < texts.length; i++) {
            for (let j = i + 1; j < texts.length; j++) {
              if (overlap(texts[i].b, texts[j].b)) add(f, t, '兩段字疊在一起', texts[i].s, texts[j].s);
            }
          }
        }
      }
    } finally {
      box.remove();
    }
  };
  await Promise.all(Array.from({ length: 5 }, worker));
  return [...found.values()].sort((a, b) => files.indexOf(a[0]) - files.indexOf(b[0]));
})
