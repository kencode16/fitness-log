// 有氧運動（v1.7.0）：12 種項目、每種要填什麼、配速和總計怎麼算、看進步用的數字。畫面在 app.js；這裡只計算、不寫資料。
//
// 有氧紀錄跟重訓放在同一個資料表（records），用 kind: 'cardio' 區分；重訓紀錄沒有 kind（v1.6.0 以前的紀錄不用改）：
//   { id, kind:'cardio', activity（下面的 id）, equipment（顯示的名稱，「其他」是使用者取的）, bodyPart:'有氧', date,
//     segs:[{ sec, dist, incline, speed, level, floors, jumps, pool, laps, climb }], stroke, hr, kcal, note, photoIds[], ai:null, createdAt, updatedAt }
//   segs 一段一筆：平常只有一段，換檔位才加段（使用者 12-31 選的，Q44）；sec 必填，其他沒填就不放。
//   dist 的單位看項目（跑步、騎車是公里，划船機、游泳是公尺）；游泳的 dist 不存，用 池長 × 趟數 算。

/** 每一格怎麼填：label 標題、unit 單位、min／max 合理範圍、int 只能整數。 */
export const FIELDS = {
  dist: { label: '距離', unit: '', min: 0.01, max: 500000 },
  incline: { label: '坡度', unit: '', min: -15, max: 60 },
  speed: { label: '速度', unit: '公里／時', min: 0.1, max: 80 },
  level: { label: '阻力', unit: '', min: 0, max: 200 },
  floors: { label: '樓層數', unit: '層', min: 1, max: 5000 },
  jumps: { label: '下數', unit: '下', min: 1, max: 100000, int: true },
  pool: { label: '池長', unit: '公尺', min: 5, max: 200 },
  laps: { label: '趟數（單程算 1 趟）', unit: '趟', min: 1, max: 2000, int: true },
  climb: { label: '爬升高度', unit: '公尺', min: 0, max: 9000 },
};

/**
 * amount＝「做了多少」（最遠、最多用這個比）；unit 是它的單位；rate＝配速或速度怎麼算（RATES 的代號，null＝不算）；
 * gears＝檔位欄位（有檔位的項目才能加段，看過往紀錄時可以只看同檔位）；fields＝每段要填的格子（時間以外）。
 */
export const CARDIO_TYPES = [
  { id: 'treadmill', name: '室內跑步機', amount: 'dist', unit: '公里', rate: 'km', gears: ['incline', 'speed'], fields: ['dist', 'incline', 'speed'] },
  { id: 'outdoor_run', name: '室外跑步', amount: 'dist', unit: '公里', rate: 'km', gears: [], fields: ['dist'] },
  { id: 'walk_hike', name: '健走／爬山', amount: 'dist', unit: '公里', rate: 'km', gears: [], fields: ['dist', 'climb'] },
  { id: 'spin', name: '飛輪', amount: 'dist', unit: '公里', rate: 'kmh', gears: ['level'], fields: ['dist', 'level'] },
  { id: 'bike', name: '健身車', amount: 'dist', unit: '公里', rate: 'kmh', gears: ['level'], fields: ['dist', 'level'] },
  { id: 'outdoor_cycle', name: '室外騎車', amount: 'dist', unit: '公里', rate: 'kmh', gears: [], fields: ['dist'] },
  { id: 'rower', name: '划船機（有氧）', amount: 'dist', unit: '公尺', rate: 'm500', gears: ['level'], fields: ['dist', 'level'] },
  { id: 'elliptical', name: '橢圓機', amount: 'dist', unit: '公里', rate: 'kmh', gears: ['level', 'incline'], fields: ['dist', 'level', 'incline'] },
  { id: 'stair', name: '登階機', amount: 'floors', unit: '層', rate: 'min', gears: ['level'], fields: ['floors', 'level'], labels: { level: '速度檔位' } },
  { id: 'swim', name: '游泳', amount: 'dist', unit: '公尺', rate: 'm100', gears: [], fields: ['pool', 'laps'], strokes: true },
  { id: 'jump_rope', name: '跳繩', amount: 'jumps', unit: '下', rate: 'min', gears: [], fields: ['jumps'] },
  { id: 'other', name: '其他（自己取名）', amount: 'dist', unit: '公里', rate: null, gears: ['level'], fields: ['dist', 'level'], labels: { level: '檔位' } },
];

export const STROKES = ['自由式', '蛙式', '仰式', '蝶式', '混合'];
export const MAX_SEGS = 12;
export const HR_RANGE = [30, 250];
export const KCAL_RANGE = [1, 9999];

/** pace＝每多少距離花幾秒（越小越快）；其他＝每小時或每分鐘多少（越大越快）。 */
const RATES = {
  km: { pace: 1, name: '配速', tail: '／公里' },
  m500: { pace: 500, name: '配速', tail: '／500 公尺' },
  m100: { pace: 100, name: '配速', tail: '／100 公尺' },
  kmh: { per: 3600, name: '時速', tail: ' 公里／時' },
  min: { per: 60, name: '速度', tail: '' },
};

const round2 = (n) => Math.round(n * 100) / 100;
const num = (n) => String(round2(n));
const has = (v) => typeof v === 'number' && Number.isFinite(v);

export const isCardio = (r) => r?.kind === 'cardio';
export const cardioType = (id) => CARDIO_TYPES.find((t) => t.id === id) || CARDIO_TYPES[CARDIO_TYPES.length - 1];
/** 有氧畫面上的短名稱：「划船機（有氧）」→「划船機」、「其他（自己取名）」→「其他」。 */
export const shortName = (type) => type.name.replace(/（.+）$/, '');
export const fieldLabel = (type, key) => type.labels?.[key] || FIELDS[key].label;
export const fieldUnit = (type, key) => (key === 'dist' ? type.unit : FIELDS[key].unit);

/** 一段做了多少（距離、樓層、下數）；沒填是 null。游泳＝池長 × 趟數。 */
export function segAmount(type, seg) {
  if (type.id === 'swim') return has(seg.pool) && has(seg.laps) ? seg.pool * seg.laps : null;
  return has(seg[type.amount]) ? seg[type.amount] : null;
}

/** 幾段加起來：sec 總時間、amount 總量（都沒填是 null）、rate 配速或速度（只用有填距離的那幾段算，不然會算錯）。 */
export function totals(type, segs) {
  let sec = 0;
  let amount = null;
  let amountSec = 0;
  for (const g of segs) {
    if (has(g.sec)) sec += g.sec;
    const a = segAmount(type, g);
    if (a != null) {
      amount = (amount || 0) + a;
      if (has(g.sec)) amountSec += g.sec;
    }
  }
  const R = RATES[type.rate];
  let rate = null;
  if (R && amount > 0 && amountSec > 0) rate = R.pace ? amountSec / (amount / R.pace) : amount / (amountSec / R.per);
  return { sec, amount: amount == null ? null : round2(amount), rate };
}

// ---------- 文字 ----------

/** 90 → 「1 分 30 秒」、3600 → 「1 小時」。 */
export function fmtDuration(sec) {
  const t = Math.round(sec);
  const [h, m, s] = [Math.floor(t / 3600), Math.floor((t % 3600) / 60), t % 60];
  return [h && `${h} 小時`, m && `${m} 分`, s && `${s} 秒`].filter(Boolean).join(' ') || '0 秒';
}

/** 330 → 「5:30」；一小時以上 「1:02:05」。 */
export function fmtClock(sec) {
  const t = Math.round(sec);
  const [h, m, s] = [Math.floor(t / 3600), Math.floor((t % 3600) / 60), t % 60];
  const two = (n) => String(n).padStart(2, '0');
  return h ? `${h}:${two(m)}:${two(s)}` : `${m}:${two(s)}`;
}

export const fmtAmount = (type, v) => `${num(v)} ${type.unit}`;

export function fmtRate(type, v) {
  const R = RATES[type.rate];
  if (R.pace) return `${fmtClock(v)}${R.tail}`;
  return type.rate === 'min' ? `${num(Math.round(v * 10) / 10)} ${type.unit}／分` : `${num(Math.round(v * 10) / 10)}${R.tail}`;
}

/** 檔位那幾格：「坡度 1、速度 8」；都沒填是 ''。 */
export function gearText(type, seg) {
  return type.gears.filter((k) => has(seg[k])).map((k) => `${fieldLabel(type, k)} ${num(seg[k])}`).join('、');
}

/** 清單右邊的大字：有距離（樓層、下數）寫那個，沒有就寫時間。 */
export function mainText(r) {
  const type = cardioType(r.activity);
  const t = totals(type, r.segs);
  return t.amount == null ? fmtDuration(t.sec) : fmtAmount(type, t.amount);
}

/** 一行摘要：「30 分 · 6:00／公里 · 坡度 1、速度 10」（好幾段寫「分 3 段」）。 */
export function subText(r) {
  const type = cardioType(r.activity);
  const t = totals(type, r.segs);
  return [t.amount == null ? '' : fmtDuration(t.sec), t.rate == null ? '' : fmtRate(type, t.rate),
    r.segs.length > 1 ? `分 ${r.segs.length} 段` : gearText(type, r.segs[0]), r.stroke || ''].filter(Boolean).join(' · ');
}

/** 一段的說明：「10 分 · 1.5 公里 · 坡度 1、速度 9」。 */
export function segText(type, seg) {
  const a = segAmount(type, seg);
  return [fmtDuration(seg.sec), a == null ? '' : fmtAmount(type, a), gearText(type, seg)].filter(Boolean).join(' · ');
}

// ---------- 看進步 ----------

/** 同一個項目的代表代號（「其他」看使用者取的名稱）。 */
export const cardioKey = (r) => `cardio:${cardioType(r.activity).id}:${cardioType(r.activity).id === 'other' ? r.equipment : ''}`;

/** 折線圖可以切換的數字（使用者 12-31 選的，Q45）。best：同一天好幾筆時取哪筆（max 最大／min 最小／last 最後一筆）。 */
export function metricsOf(type) {
  const R = RATES[type.rate];
  const out = [];
  if (R) out.push({ id: 'rate', name: R.name, unit: R.pace ? `每${/^\d/.test(R.tail.slice(1)) ? ' ' : ''}${R.tail.slice(1)}` : type.rate === 'min' ? `${type.unit}／分` : '公里／時', best: R.pace ? 'min' : 'max', clock: !!R.pace, fmt: (v) => fmtRate(type, v) });
  out.push({ id: 'amount', name: { dist: '距離', floors: '樓層', jumps: '下數' }[type.amount], unit: type.unit, best: 'max', fmt: (v) => fmtAmount(type, v) });
  out.push({ id: 'time', name: '時間', unit: '分', best: 'max', fmt: (v) => fmtDuration(v * 60) });
  for (const k of type.gears) out.push({ id: k, name: fieldLabel(type, k), unit: fieldUnit(type, k), best: 'max', gear: true, fmt: (v) => `${fieldLabel(type, k)} ${num(v)}` });
  out.push({ id: 'hr', name: '心率', unit: '下／分', best: 'last', fmt: (v) => `平均心率 ${num(v)}` });
  out.push({ id: 'kcal', name: '熱量', unit: '大卡', best: 'max', fmt: (v) => `${num(v)} 大卡` });
  return out;
}

/** 這個項目用過哪些檔位：[{ key, label, values:[由小到大] }]，只列真的有填過的。 */
export function gearChoices(type, records) {
  return type.gears.map((key) => ({
    key,
    label: fieldLabel(type, key),
    values: [...new Set(records.flatMap((r) => r.segs.map((g) => g[key]).filter(has)))].sort((a, b) => a - b),
  })).filter((c) => c.values.length);
}

/**
 * 一筆紀錄的某個數字；filter（例如 { level: 5 }）是只看同檔位：只算符合的那幾段。
 * 心率、熱量是整筆的，所以要整筆都是那個檔位才算。沒有這個數字回傳 null。
 */
export function metricValue(type, r, id, filter = {}) {
  const keys = Object.keys(filter).filter((k) => has(filter[k]));
  const segs = r.segs.filter((g) => keys.every((k) => g[k] === filter[k]));
  if (!segs.length) return null;
  if (id === 'hr' || id === 'kcal') return segs.length === r.segs.length && has(r[id]) ? r[id] : null;
  const t = totals(type, segs);
  if (id === 'time') return t.sec / 60;
  if (id === 'amount' || id === 'rate') return t[id];
  const v = segs.map((g) => g[id]).filter(has);
  return v.length ? Math.max(...v) : null;
}

const better = (best, a, b) => (best === 'min' ? a < b - 1e-9 : a > b + 1e-9);

/** 每天一個點（日期由舊到新）：[{ day, value, rec }]。records 是最新的在前。 */
export function dailyBest(type, records, metric, filter) {
  const days = new Map();
  for (const rec of records) {
    const value = metricValue(type, rec, metric.id, filter);
    if (value == null) continue;
    const day = rec.date.slice(0, 10);
    const old = days.get(day);
    if (!old || (metric.best !== 'last' && better(metric.best, value, old.value))) days.set(day, { day, value, rec });
  }
  return [...days.values()].sort((a, b) => a.day.localeCompare(b.day));
}

/** 最好的那筆（一樣好時取最早做到的）；沒有資料回傳 null。 */
export function bestRecord(type, records, metric) {
  let top = null;
  for (let i = records.length - 1; i >= 0; i -= 1) { // 從最早的開始
    const value = metricValue(type, records[i], metric.id);
    if (value != null && (!top || better(metric.best, value, top.value))) top = { value, rec: records[i] };
  }
  return top;
}

/** 上面列的紀錄：最遠（最多）、最快；沒填過距離的列最久。 */
export function bestList(type, records) {
  const M = Object.fromEntries(metricsOf(type).map((m) => [m.id, m]));
  const far = bestRecord(type, records, M.amount);
  const fast = M.rate && bestRecord(type, records, M.rate);
  const out = [];
  if (far) out.push({ title: type.amount === 'dist' ? '最遠' : '最多', text: M.amount.fmt(far.value), rec: far.rec });
  if (fast) out.push({ title: '最快', text: M.rate.fmt(fast.value), rec: fast.rec });
  if (!out.length) {
    const long = bestRecord(type, records, M.time);
    out.push({ title: '最久', text: M.time.fmt(long.value), rec: long.rec });
  }
  return out;
}

/** 配速的直軸刻度（秒）：整齊的時間間隔，最多 5 條線。 */
export function clockTicks(min, max) {
  let [lo, hi] = [min, max];
  if (hi - lo < 1) [lo, hi] = [Math.max(0, lo - 10), hi + 10];
  for (const step of [5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 18000, 36000]) {
    const a = Math.floor(lo / step + 1e-9);
    const b = Math.ceil(hi / step - 1e-9);
    if (b - a <= 4) return Array.from({ length: b - a + 1 }, (_, i) => (a + i) * step);
  }
  return [0, hi];
}

// ---------- 檢查 ----------

/** 一格的數字：'' → null；不是數字或超出範圍 → 丟錯（訊息直接給使用者看）。 */
export function parseField(type, key, raw, where = '') {
  const str = String(raw ?? '').trim();
  if (!str) return null;
  const f = FIELDS[key];
  const v = Number(str);
  const name = `${where}${fieldLabel(type, key).replace(/（.+）$/, '')}`;
  if (!Number.isFinite(v)) throw new Error(`${name}要填數字。`);
  if (f.int && !Number.isInteger(v)) throw new Error(`${name}要填整數。`);
  const max = key === 'dist' && type.unit === '公里' ? 1000 : f.max;
  if (v < f.min || v > max) throw new Error(`${name}要在 ${f.min}～${max} 之間，請確認有沒有打錯。`);
  return round2(v);
}

/** 分、秒兩格 → 秒數；沒填或 0 → 丟錯（運動時間是唯一必填的）。 */
export function parseTime(minRaw, secRaw, where = '') {
  const [a, b] = [String(minRaw ?? '').trim(), String(secRaw ?? '').trim()];
  const [m, s] = [Number(a || 0), Number(b || 0)];
  if ((!a && !b) || (m === 0 && s === 0)) throw new Error(`請填${where}運動時間。`);
  if (!Number.isInteger(m) || m < 0 || m > 1440) throw new Error(`${where}時間的「分」要是 0～1440 的整數。`);
  if (!Number.isInteger(s) || s < 0 || s > 59) throw new Error(`${where}時間的「秒」要是 0～59 的整數。`);
  return m * 60 + s;
}

export function parseInRange(raw, [lo, hi], name) {
  const str = String(raw ?? '').trim();
  if (!str) return null;
  const v = Number(str);
  if (!Number.isInteger(v) || v < lo || v > hi) throw new Error(`${name}要是 ${lo}～${hi} 的整數。`);
  return v;
}

/** 匯入備份用：把一筆有氧紀錄整理成正確格式；不對就回傳 null（整批不匯入）。只留認得的欄位。 */
export function cleanCardio(r) {
  if (!r || typeof r.id !== 'string' || typeof r.equipment !== 'string' || typeof r.date !== 'string') return null;
  if (!Array.isArray(r.segs) || !r.segs.length || r.segs.length > MAX_SEGS) return null;
  const segs = [];
  for (const g of r.segs) {
    if (!g || !has(g.sec) || g.sec <= 0) return null;
    const seg = { sec: g.sec };
    for (const k of Object.keys(FIELDS)) if (has(g[k])) seg[k] = g[k];
    segs.push(seg);
  }
  return {
    id: r.id,
    kind: 'cardio',
    activity: CARDIO_TYPES.some((t) => t.id === r.activity) ? r.activity : 'other',
    date: r.date,
    equipment: r.equipment.slice(0, 30),
    bodyPart: '有氧',
    segs,
    stroke: STROKES.includes(r.stroke) ? r.stroke : null,
    hr: has(r.hr) && r.hr > 0 ? r.hr : null,
    kcal: has(r.kcal) && r.kcal > 0 ? r.kcal : null,
    note: typeof r.note === 'string' ? r.note.slice(0, 500) : '',
    photoIds: Array.isArray(r.photoIds) ? r.photoIds.filter((x) => typeof x === 'string') : [],
    ai: null,
    createdAt: Number(r.createdAt) || Date.now(),
    updatedAt: Number(r.updatedAt) || Date.now(),
  };
}
