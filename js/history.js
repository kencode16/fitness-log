// 查看過往紀錄用的計算和折線圖（v1.6.0）。畫面切換在 app.js；這裡只讀紀錄、不寫資料。
// 紀錄一律是 db.listRecords() 的順序：最新的在最前面。

import { findByOldName } from './equipment.js';
import { isCardio, cardioKey } from './cardio.js';

export const LB_IN_KG = 0.45359237;

const pad = (n) => String(n).padStart(2, '0');

/** 重量換算（只給折線圖和比大小用；紀錄本身照當時記的單位，不改）。 */
export function convertWeight(w, from, to) {
  if (from === to) return w;
  return from === 'lb' ? w * LB_IN_KG : w / LB_IN_KG;
}

/** 同一台器材的代表名稱：改過名的內建器材，舊名稱算到新名稱。 */
export function machineKey(name) {
  return findByOldName(name)?.name || name;
}

/** 這筆紀錄屬於哪一組：重訓是器材名稱，有氧是項目代號（v1.7.0；「划船機」重訓、有氧都有，不能混在一起）。 */
export function recordKey(r) {
  return isCardio(r) ? cardioKey(r) : machineKey(r.equipment);
}

/** 依器材（有氧依項目）分組，最近做的排最前面；每組裡的紀錄也是最新的在前。 */
export function groupByMachine(records) {
  const groups = new Map();
  for (const r of records) {
    const key = recordKey(r);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(r);
  }
  return [...groups].map(([name, list]) => ({ name, records: list }));
}

/** 最重的那筆（kg、lb 換算後比）；一樣重時取最早做到的那次。 */
export function heaviest(records) {
  let best = null;
  let bestKg = 0;
  for (let i = records.length - 1; i >= 0; i -= 1) { // 從最早的開始
    const kg = convertWeight(records[i].weight, records[i].unit, 'kg');
    if (!best || kg > bestKg + 1e-9) {
      best = records[i];
      bestKg = kg;
    }
  }
  return best;
}

/** 折線圖用的單位：全部同單位就用那個；kg、lb 混用時用使用者的預設單位。 */
export function chartUnit(records, preferred) {
  const units = new Set(records.map((r) => r.unit));
  return { unit: units.size === 1 ? [...units][0] : preferred, mixed: units.size > 1 };
}

/** 每天取最重的一筆，日期由舊到新：[{ day:'YYYY-MM-DD', value（換算成 unit）, rec }]。 */
export function dailyMax(records, unit) {
  const days = new Map();
  for (const r of records) {
    const day = r.date.slice(0, 10);
    const value = convertWeight(r.weight, r.unit, unit);
    const old = days.get(day);
    if (!old || value > old.value) days.set(day, { day, value, rec: r });
  }
  return [...days.values()].sort((a, b) => a.day.localeCompare(b.day));
}

/** 直軸刻度：整齊的數字，最多 5 條線。 */
export function niceTicks(min, max) {
  let lo = min;
  let hi = max;
  if (hi - lo < 1e-9) { // 每次都一樣重：上下留一點空間，線畫在中間
    const room = Math.max(1, hi * 0.1);
    lo = Math.max(0, lo - room);
    hi += room;
  }
  for (let k = Math.floor(Math.log10((hi - lo) / 4)); ; k += 1) {
    for (const m of [1, 2, 2.5, 5]) {
      const step = m * 10 ** k;
      const a = Math.floor(lo / step + 1e-9);
      const b = Math.ceil(hi / step - 1e-9);
      if (b - a <= 4) {
        return Array.from({ length: b - a + 1 }, (_, i) => Math.round((a + i) * step * 1000) / 1000);
      }
    }
  }
}

// ---------- 月曆 ----------

export function shiftMonth(ym, n) {
  const [y, m] = ym.split('-').map(Number);
  const d = new Date(y, m - 1 + n, 1);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
}

/** 一個月的格子（週日開始）：前面空格是 null，其他是 'YYYY-MM-DD'。 */
export function monthCells(ym) {
  const [y, m] = ym.split('-').map(Number);
  const lead = new Date(y, m - 1, 1).getDay();
  const days = new Date(y, m, 0).getDate();
  return [...Array(lead).fill(null), ...Array.from({ length: days }, (_, i) => `${ym}-${pad(i + 1)}`)];
}

/** 哪幾天有練：Map（'YYYY-MM-DD' → 那天的紀錄）。 */
export function groupByDay(records) {
  const days = new Map();
  for (const r of records) {
    const day = r.date.slice(0, 10);
    if (!days.has(day)) days.set(day, []);
    days.get(day).push(r);
  }
  return days;
}

// ---------- 折線圖（SVG，顏色在 css/style.css 的 .hc-…） ----------

const SVG_NS = 'http://www.w3.org/2000/svg';
const MAX_DOTS = 24; // 點太多會黏成一條，只畫線和選到的點

function s(tag, attrs, text) {
  const e = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
  if (text != null) e.textContent = text;
  return e;
}

const dayTime = (ymd) => {
  const [y, m, d] = ymd.split('-').map(Number);
  return Date.UTC(y, m - 1, d);
};

const round1 = (n) => Math.round(n * 10) / 10;

/** 橫軸要標日期的點：頭、尾一定標，中間有空位才標。 */
function pickDateLabels(xs, minGap) {
  const last = xs.length - 1;
  const picked = [0];
  if (xs[last] - xs[0] >= minGap) picked.push(last);
  const want = Math.floor((xs[last] - xs[0]) / (minGap * 1.4));
  for (let k = 1; k < want; k += 1) {
    const target = xs[0] + ((xs[last] - xs[0]) * k) / want;
    let near = 0;
    for (let i = 1; i <= last; i += 1) if (Math.abs(xs[i] - target) < Math.abs(xs[near] - target)) near = i;
    if (picked.every((i) => Math.abs(xs[i] - xs[near]) >= minGap)) picked.push(near);
  }
  return picked;
}

/**
 * 折線圖。points 是 dailyMax() 的結果（至少 2 天）；點、拖曳或按左右鍵選一天，呼叫 onPick(那一天)。
 * 橫軸照真實日期間隔畫，隔很久沒練會看得出來。
 * 有氧用的選項（v1.7.0）：ticksOf 自己算直軸刻度、fmtTick 刻度的字、invert 數字小的畫在上面（配速越小越快）。
 */
export function lineChart(points, { width, height = 200, unit, label, onPick, ticksOf = niceTicks, fmtTick = String, invert = false }) {
  const M = { l: 44, r: 18, t: 24, b: 26 };
  const ticks = ticksOf(Math.min(...points.map((p) => p.value)), Math.max(...points.map((p) => p.value)));
  const [y0, y1] = invert ? [ticks[ticks.length - 1], ticks[0]] : [ticks[0], ticks[ticks.length - 1]];
  const [t0, t1] = [dayTime(points[0].day), dayTime(points[points.length - 1].day)];
  const X = (day) => round1(M.l + ((dayTime(day) - t0) / (t1 - t0)) * (width - M.l - M.r));
  const Y = (v) => round1(height - M.b - ((v - y0) / (y1 - y0)) * (height - M.t - M.b));
  const xs = points.map((p) => X(p.day));
  const ys = points.map((p) => Y(p.value));
  const last = points.length - 1;

  const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, width, height, class: 'hc', role: 'img', tabindex: '0', 'aria-label': label });
  for (const t of ticks) {
    svg.append(s('line', { class: 'hc-grid', x1: M.l, x2: width - M.r, y1: Y(t), y2: Y(t) }));
    svg.append(s('text', { class: 'hc-axis', x: M.l - 8, y: Y(t) + 4, 'text-anchor': 'end' }, fmtTick(t)));
  }
  // 單位字短的靠右對齊刻度；長的（例如「500 公尺」）從最左邊開始寫，才不會被切掉
  svg.append(s('text', { class: 'hc-axis', ...(unit.length > 2 ? { x: 2 } : { x: M.l - 8, 'text-anchor': 'end' }), y: 11 }, unit));

  const oneYear = points[0].day.slice(0, 4) === points[last].day.slice(0, 4);
  for (const i of pickDateLabels(xs, oneYear ? 52 : 84)) {
    const [y, m, d] = points[i].day.split('-').map(Number);
    const anchor = i === last ? 'end' : i === 0 ? 'start' : 'middle';
    svg.append(s('text', { class: 'hc-axis hc-date', x: i === last ? xs[i] + 8 : i === 0 ? xs[i] - 8 : xs[i], y: height - 7, 'text-anchor': anchor },
      `${oneYear ? '' : `${y}/`}${m}/${d}`));
  }

  const cross = s('line', { class: 'hc-cross', y1: M.t - 6, y2: height - M.b });
  svg.append(cross);
  svg.append(s('polyline', { class: 'hc-line', points: xs.map((x, i) => `${x},${ys[i]}`).join(' ') }));
  if (points.length <= MAX_DOTS) xs.forEach((x, i) => svg.append(s('circle', { class: 'hc-dot', cx: x, cy: ys[i], r: 5 })));
  const mark = s('circle', { class: 'hc-dot hc-on', r: 7 });
  svg.append(mark);

  let cur = -1;
  const pick = (i) => {
    if (i === cur) return;
    cur = i;
    cross.setAttribute('x1', xs[i]);
    cross.setAttribute('x2', xs[i]);
    mark.setAttribute('cx', xs[i]);
    mark.setAttribute('cy', ys[i]);
    onPick(points[i]);
  };
  const nearest = (ev) => {
    const box = svg.getBoundingClientRect();
    const x = ((ev.clientX - box.left) / box.width) * width;
    let near = 0;
    for (let i = 1; i <= last; i += 1) if (Math.abs(xs[i] - x) < Math.abs(xs[near] - x)) near = i;
    pick(near);
  };
  svg.addEventListener('pointerdown', nearest);
  svg.addEventListener('pointermove', nearest);
  svg.addEventListener('keydown', (ev) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[ev.key];
    if (!step) return;
    ev.preventDefault();
    pick(Math.min(last, Math.max(0, cur + step)));
  });
  pick(last);
  return svg;
}
