// 健身紀錄：畫面與操作流程。資料讀寫在 db.js、照片處理在 image.js、AI 在 ai.js、備份在 backup.js。
// 安全：所有使用者輸入和 AI 回傳的文字一律用 textContent 放進畫面，不用 innerHTML。

import * as db from './db.js';
import { BODY_PARTS, BRANDS, allEquipment, findEquipment, findByOldName, sameMachineNames, searchQuery, normalizeBodyPart } from './equipment.js';
import { motionGuide, VIDEOS, isVideoId, SOURCES, ORGS, GENERAL_RULES, CARDIO_GENERAL } from './guides.js';
import { preparePhoto, bufferToUrl, bufferToBase64 } from './image.js';
import { recognize, describeError, needsKeyFix, checkKey, AI_MODEL } from './ai.js';
import { buildBackupFile, importBackupFile } from './backup.js';
import { groupByMachine, heaviest, chartUnit, dailyMax, convertWeight, recordKey, groupByDay, monthCells, shiftMonth, lineChart } from './history.js';
import * as cardio from './cardio.js';

const { isCardio, cardioType } = cardio;

export const APP_VERSION = '1.7.0'; // 改版時 sw.js 的 VERSION 也要一起改
const MAX_PHOTOS = 4;
const NEW_EQUIP = '__new__';
const FORM_VIEWS = ['form', 'cardio']; // 有「怎麼操作」的兩個表單

const $ = (id) => document.getElementById(id);

const state = {
  view: 'home',
  unit: 'kg',
  apiKey: '',
  custom: [],
  records: [],
  histTab: 'equip', // 過往紀錄目前看哪一頁：equip 照項目／cal 月曆／date 照日期
  histKind: '', // 照項目只看哪一類：'' 全部／lift 重訓／cardio 有氧
  machine: '', // 正在看哪一台器材（或哪一種有氧）的過往紀錄：history.js 的 recordKey
  metric: '', // 有氧折線圖目前看什麼（cardio.js 的 metricsOf）
  gears: {}, // 有氧折線圖只看哪個檔位，例如 { level: 5 }；空的是全部
  calMonth: '', // 月曆目前的月份 'YYYY-MM'
  calDay: '', // 月曆選的那天 'YYYY-MM-DD'
  scroll: {}, // 過往紀錄、單台器材離開時捲到哪裡，返回時捲回去
  detailReturn: 'history', // 單筆內容按返回要回哪裡：history 或 machine
  detailId: null,
  edit: null,
  aiAbort: null,
  settingsReturn: 'home',
  urls: {},
};

// ---------- 小工具 ----------

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function track(scope, url) {
  (state.urls[scope] ||= []).push(url);
  return url;
}

function revokeScope(scope) {
  for (const u of state.urls[scope] || []) URL.revokeObjectURL(u);
  state.urls[scope] = [];
}

const pad = (n) => String(n).padStart(2, '0');

function localStamp(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function dayLabel(ymd) {
  const [y, m, d] = ymd.split('-').map(Number);
  const dt = new Date(y, m - 1, d);
  const now = new Date();
  const today = localStamp(now).slice(0, 10);
  const yest = localStamp(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1)).slice(0, 10);
  let s = `${m}月${d}日 週${'日一二三四五六'[dt.getDay()]}`;
  if (y !== now.getFullYear()) s = `${y}年${s}`;
  if (ymd === today) s += '（今天）';
  else if (ymd === yest) s += '（昨天）';
  return s;
}

/** 短的日期：今天／昨天／12月24日／2025年12月24日。 */
function shortDay(ymd) {
  const s = dayLabel(ymd);
  return /（(.+)）$/.exec(s)?.[1] || s.replace(/ 週.$/, '');
}

const trimNum = (n) => String(Math.round(Number(n) * 100) / 100);
const fmtWeight = (r) => `${trimNum(r.weight)} ${r.unit}`;
const mainValue = (r) => (isCardio(r) ? cardio.mainText(r) : fmtWeight(r)); // 清單右邊的大字
const setsText = (r) => (isCardio(r) ? cardio.subText(r) : r.sets ? `${r.sets} 組` : '');

let toastTimer = 0;
function toast(msg) {
  const t = $('toast');
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, 2800);
}

function confirmModal(text, okLabel = '確定') {
  return new Promise((resolve) => {
    $('modal-text').textContent = text;
    $('modal-ok').textContent = okLabel;
    $('modal').hidden = false;
    const finish = (v) => {
      $('modal').hidden = true;
      $('modal-ok').onclick = null;
      $('modal-cancel').onclick = null;
      resolve(v);
    };
    $('modal-ok').onclick = () => finish(true);
    $('modal-cancel').onclick = () => finish(false);
  });
}

function openViewer(buf) {
  revokeScope('viewer');
  $('viewer-img').src = track('viewer', bufferToUrl(buf));
  $('viewer').hidden = false;
}

function closeViewer() {
  $('viewer').hidden = true;
  $('viewer-img').removeAttribute('src');
  revokeScope('viewer');
}

function show(view, title) {
  if (state.view === 'history' || state.view === 'machine') state.scroll[state.view] = window.scrollY;
  for (const v of ['home', 'history', 'machine', 'form', 'cardio', 'detail', 'settings']) $(`view-${v}`).hidden = v !== view;
  if (!FORM_VIEWS.includes(view)) stopGuideVideo();
  holdGuideAnim(!FORM_VIEWS.includes(view)); // 離開表單時動畫先停，回來再照原本的狀態播
  state.view = view;
  $('title').textContent = title;
  $('btn-back').hidden = view === 'home';
  $('btn-settings').hidden = view !== 'home';
  window.scrollTo(0, 0);
}

function setSeg(groupId, unit) {
  for (const b of $(groupId).querySelectorAll('button')) {
    const on = b.dataset.unit === unit;
    b.classList.toggle('on', on);
    b.setAttribute('aria-checked', String(on));
  }
}

function getSeg(groupId) {
  return $(groupId).querySelector('button.on')?.dataset.unit === 'lb' ? 'lb' : 'kg';
}

function isIOS() {
  return /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
}

function isStandalone() {
  return navigator.standalone === true || window.matchMedia('(display-mode: standalone)').matches;
}

// ---------- 主畫面 ----------

async function goHome() {
  show('home', '健身紀錄');
  state.records = await db.listRecords();
  await updateBackupReminder();
}

// ---------- 過往紀錄（v1.6.0）：照項目／月曆／照日期（重訓、有氧都在這裡） ----------

/** back＝從單筆內容或單台器材返回：停在原本那一頁、捲回原本的位置。 */
async function goHistory(tab = 'equip', back = false) {
  state.records = await db.listRecords();
  if (!back) {
    state.scroll.history = 0;
    state.calMonth = '';
    state.calDay = '';
  }
  const y = state.scroll.history || 0;
  show('history', '過往紀錄');
  renderHistory(tab);
  window.scrollTo(0, y);
}

function renderHistory(tab) {
  state.histTab = tab;
  for (const b of $('hist-tabs').querySelectorAll('button')) {
    const on = b.dataset.tab === tab;
    b.classList.toggle('on', on);
    b.setAttribute('aria-checked', String(on));
  }
  const none = state.records.length === 0;
  $('list-empty').hidden = !none;
  for (const t of ['equip', 'cal', 'date']) $(`hist-${t}`).hidden = none || t !== tab;
  const both = state.records.some(isCardio) && state.records.some((r) => !isCardio(r));
  if (!both) state.histKind = '';
  $('hist-kind').hidden = tab !== 'equip' || !both; // 重訓、有氧都有記才需要篩選
  revokeScope('list');
  for (const id of ['hist-equip', 'cal-day', 'list']) $(id).replaceChildren();
  if (none) return;
  if (tab === 'equip') renderMachineList();
  else if (tab === 'cal') renderCalendar();
  else renderDateList();
}

/** 照項目：只列做過的器材和有氧項目，最近做的在最前面。 */
function renderMachineList() {
  for (const b of $('hist-kind').querySelectorAll('button')) {
    const on = b.dataset.kind === state.histKind;
    b.classList.toggle('on', on);
    b.setAttribute('aria-checked', String(on));
  }
  const list = state.records.filter((r) => !state.histKind || isCardio(r) === (state.histKind === 'cardio'));
  $('hist-equip').replaceChildren(...groupByMachine(list).map(({ name, records }) => {
    const b = el('button', 'item');
    b.type = 'button';
    b.dataset.name = name;
    const [main, sub] = groupTitle(records[0]);
    const info = el('div', 'info');
    info.append(el('div', 'eq-name', main));
    if (sub) info.append(el('div', 'eq-sub', sub));
    info.append(el('div', 'sub', `上次：${shortDay(records[0].date.slice(0, 10))}`));
    b.append(groupPic(records[0]), info, el('div', 'w', mainValue(records[0])));
    b.addEventListener('click', () => openMachine(name));
    return b;
  }));
}

/** 一組紀錄的標題（兩行）：重訓是器材名稱，有氧是項目名稱。 */
function groupTitle(r) {
  if (!isCardio(r)) return splitEquipName(recordKey(r));
  return [r.activity === 'other' ? r.equipment : cardioType(r.activity).name, '有氧'];
}

function groupPic(r) {
  if (!isCardio(r)) return equipPics(recordKey(r), r.bodyPart).pics[0];
  return motionGuide(r.activity) ? picImg('eq-thumb', `illus/thumb/${r.activity}.svg`, 104, 65) : el('span', 'eq-part', '有氧');
}

function renderCalendar() {
  const today = localStamp(new Date()).slice(0, 10);
  const days = groupByDay(state.records);
  const months = [...days.keys(), today].map((d) => d.slice(0, 7)).sort();
  state.calMonth ||= today.slice(0, 7);
  const ym = state.calMonth;
  const cells = monthCells(ym);
  const trained = cells.filter((d) => days.has(d));
  if (!trained.includes(state.calDay)) state.calDay = trained[trained.length - 1] || ''; // 沒指定就看那個月最近練的那天
  const [y, m] = ym.split('-').map(Number);
  $('cal-title').textContent = `${y}年${m}月`;
  $('cal-prev').disabled = ym <= months[0];
  $('cal-next').disabled = ym >= months[months.length - 1];
  $('cal-grid').replaceChildren(
    ...[...'日一二三四五六'].map((w) => el('span', 'cal-wd', w)),
    ...cells.map((d) => {
      if (!d) return el('span');
      const n = days.get(d)?.length || 0;
      const c = el(n ? 'button' : 'span', 'cal-d', String(Number(d.slice(8))));
      c.classList.toggle('today', d === today);
      if (n) {
        c.type = 'button';
        c.dataset.day = d;
        c.classList.toggle('on', d === state.calDay);
        c.setAttribute('aria-pressed', String(d === state.calDay));
        c.setAttribute('aria-label', `${dayLabel(d)}，${n} 筆紀錄`);
        c.addEventListener('click', () => {
          state.calDay = d;
          renderCalendar();
          $('cal-grid').querySelector('.on')?.focus({ preventScroll: true });
        });
      }
      return c;
    }),
  );
  $('cal-sum').textContent = trained.length ? `這個月練了 ${trained.length} 天，點黃色的日子看做了什麼` : '這個月沒有紀錄';
  revokeScope('list');
  $('cal-day').replaceChildren(...(state.calDay
    ? [el('div', 'day-head', dayLabel(state.calDay)), ...days.get(state.calDay).map(recordItem)] : []));
}

function moveMonth(n) {
  state.calMonth = shiftMonth(state.calMonth, n);
  state.calDay = '';
  renderCalendar();
}

/** 一筆紀錄的那一列（照日期、月曆共用）：照片、器材、部位、時間、組數、重量；點了看內容。 */
function recordItem(r) {
  const item = el('button', 'item');
  item.type = 'button';
  item.dataset.id = r.id;
  const pic = el('div', 'pic');
  if (r.photoIds?.length) loadThumb(r.photoIds[0], pic);
  const info = el('div', 'info');
  info.append(el('div', 'name', r.equipment));
  const sub = el('div', 'sub');
  sub.append(el('span', 'tag', r.bodyPart), document.createTextNode(` ${[r.date.slice(11, 16), setsText(r)].filter(Boolean).join(' · ')}`));
  info.append(sub);
  item.append(pic, info, el('div', 'w', mainValue(r)));
  item.addEventListener('click', () => openDetail(r.id));
  return item;
}

/** 照日期：全部紀錄依日期排（v1.5.0 以前的首頁清單）。 */
function renderDateList() {
  const list = $('list');
  let lastDay = '';
  for (const r of state.records) {
    const day = r.date.slice(0, 10);
    if (day !== lastDay) {
      lastDay = day;
      list.append(el('div', 'day-head', dayLabel(day)));
    }
    list.append(recordItem(r));
  }
}

async function loadThumb(photoId, box) {
  try {
    const p = await db.getPhoto(photoId);
    if (!p) return;
    const img = el('img');
    img.alt = '';
    img.src = track('list', bufferToUrl(p.thumb));
    box.append(img);
  } catch {
    /* 縮圖讀不到不影響清單 */
  }
}

// ---------- 單台器材的過往紀錄（v1.6.0）：最重、折線圖、每次 ----------

async function openMachine(name, back = false) {
  state.records = await db.listRecords();
  const recs = state.records.filter((r) => recordKey(r) === name);
  if (!recs.length) return goHistory(state.histTab, true); // 這台的紀錄都刪掉或改成別台了
  state.machine = name;
  const y = back ? state.scroll.machine || 0 : 0;
  const aerobic = isCardio(recs[0]);

  const [main, sub] = groupTitle(recs[0]);
  const t = el('div', 'eq-text');
  t.append(el('h2', null, main));
  if (sub) t.append(el('span', 'eq-sub', sub));
  $('m-head').replaceChildren(groupPic(recs[0]), t);

  $('m-best-box').hidden = aerobic;
  $('m-bests').hidden = !aerobic;
  $('m-cardio').hidden = !aerobic;
  $('m-chart-title').textContent = aerobic ? '進步' : '重量變化';
  const tops = new Map(); // 紀錄 id → 清單上的標籤（最重／最遠、最快）
  if (aerobic) {
    if (!back) {
      state.metric = '';
      state.gears = {};
    }
    const bests = cardio.bestList(cardioType(recs[0].activity), recs);
    for (const b of bests) tops.set(b.rec.id, [...(tops.get(b.rec.id) || []), b.title]);
    $('m-bests').replaceChildren(...bests.map((b) => {
      const box = el('div');
      box.append(el('span', 'label', b.title), el('p', 'big-weight', b.text),
        el('p', 'hint', `第一次做到：${shortDay(b.rec.date.slice(0, 10))}`));
      return box;
    }));
  } else {
    const best = heaviest(recs);
    tops.set(best.id, ['最重']);
    $('m-best').textContent = fmtWeight(best);
    $('m-best-when').textContent = `第一次做到：${dayLabel(best.date.slice(0, 10))}`;
  }
  $('m-count').textContent = `每次的紀錄（共 ${recs.length} 筆）`;
  $('m-list').replaceChildren(...recs.map((r) => {
    const b = el('button', 'item');
    b.type = 'button';
    b.dataset.id = r.id;
    const info = el('div', 'info');
    info.append(el('div', 'eq-name', dayLabel(r.date.slice(0, 10))),
      el('div', 'sub', [r.date.slice(11, 16), setsText(r)].filter(Boolean).join(' · ')));
    b.append(info);
    for (const s of tops.get(r.id) || []) b.append(el('span', 'tag best', s));
    b.append(el('div', 'w', mainValue(r)));
    b.addEventListener('click', () => openDetail(r.id));
    return b;
  }));
  show('machine', aerobic ? '有氧紀錄' : '器材紀錄'); // 先切過來，折線圖才量得到寬度
  renderMachineChart(recs);
  window.scrollTo(0, y);
}

function renderMachineChart(recs) {
  if (isCardio(recs[0])) return renderCardioChart(recs);
  const { unit, mixed } = chartUnit(recs, state.unit);
  const points = dailyMax(recs, unit);
  const enough = points.length >= 2;
  $('m-readout').hidden = !enough;
  if (!enough) {
    $('m-chart').replaceChildren();
    $('m-chart-note').textContent = '這台目前只有 1 天的紀錄，有 2 天以上才畫得出折線圖。';
    return;
  }
  const [a, b] = [points[0], points[points.length - 1]];
  $('m-chart').replaceChildren(lineChart(points, {
    width: Math.max(280, Math.round($('m-chart').clientWidth)),
    unit,
    label: `重量變化折線圖：${dayLabel(a.day)} ${trimNum(a.value)} ${unit}，到 ${dayLabel(b.day)} ${trimNum(b.value)} ${unit}，共 ${points.length} 天`,
    onPick: ({ day, rec }) => {
      const other = rec.unit === unit ? '' : `（約 ${trimNum(convertWeight(rec.weight, rec.unit, unit))} ${unit}）`;
      $('m-readout').replaceChildren(el('strong', null, `${fmtWeight(rec)}${other}`),
        el('span', null, `${dayLabel(day)}${rec.sets ? ` · ${rec.sets} 組` : ''}`));
    },
  }));
  $('m-chart-note').textContent = ['點圖上的點看那天的重量。',
    points.length < recs.length ? '同一天有好幾筆時，取最重的那筆。' : '',
    mixed ? `kg 和 lb 都有記，圖上換算成 ${unit}。` : ''].join('');
}

/**
 * 有氧的折線圖（使用者 12-31 選的，Q45）：可切換看配速、距離、時間、檔位、心率、熱量，也可以只看同檔位。
 * 只列有填過的數字；配速越小越快，所以圖上下顛倒，讓「往上＝進步」。
 */
function renderCardioChart(recs) {
  const type = cardioType(recs[0].activity);
  const choices = cardio.gearChoices(type, recs);
  for (const c of choices) if (!c.values.includes(state.gears[c.key])) delete state.gears[c.key];
  const metrics = cardio.metricsOf(type).filter((m) => recs.some((r) => cardio.metricValue(type, r, m.id) != null));
  const m = metrics.find((x) => x.id === state.metric) || metrics[0];
  state.metric = m.id;
  const redraw = () => renderCardioChart(recs);
  $('m-metrics').replaceChildren(...metrics.map((x) => radioChip(x.name, x === m, () => { state.metric = x.id; redraw(); }, x.id)));
  $('m-gears').replaceChildren(...choices.map((c) => {
    const lab = el('label', 'c-field');
    const sel = el('select');
    sel.dataset.gear = c.key;
    sel.append(new Option('全部', ''), ...c.values.map((v) => new Option(`只看${c.label} ${trimNum(v)}`, String(v))));
    sel.value = state.gears[c.key] == null ? '' : String(state.gears[c.key]);
    sel.addEventListener('change', () => {
      if (sel.value === '') delete state.gears[c.key];
      else state.gears[c.key] = Number(sel.value);
      redraw();
    });
    lab.append(el('span', 'label', c.label), sel);
    return lab;
  }));

  const filtered = Object.keys(state.gears).length > 0;
  const points = cardio.dailyBest(type, recs, m, state.gears);
  const enough = points.length >= 2;
  $('m-readout').hidden = !enough;
  if (!enough) {
    $('m-chart').replaceChildren();
    $('m-chart-note').textContent = `${filtered ? '這個檔位' : '這個項目'}目前${points.length ? '只有 1 天' : '沒有'}${m.name}的紀錄，有 2 天以上才畫得出折線圖。`;
    return;
  }
  const [a, b] = [points[0], points[points.length - 1]];
  $('m-chart').replaceChildren(lineChart(points, {
    width: Math.max(280, Math.round($('m-chart').clientWidth)),
    unit: m.unit,
    label: `${m.name}變化折線圖：${dayLabel(a.day)} ${m.fmt(a.value)}，到 ${dayLabel(b.day)} ${m.fmt(b.value)}，共 ${points.length} 天`,
    ...(m.clock ? { ticksOf: cardio.clockTicks, fmtTick: cardio.fmtClock, invert: true } : {}),
    onPick: ({ day, value, rec }) => {
      $('m-readout').replaceChildren(el('strong', null, m.fmt(value)),
        el('span', null, [...new Set([dayLabel(day), cardio.mainText(rec), cardio.fmtDuration(cardio.totals(type, rec.segs).sec)])].join(' · ')));
    },
  }));
  const perDay = { max: '最大', min: '最快', last: '最後一次' }[m.best];
  $('m-chart-note').textContent = ['點圖上的點看那天的紀錄。',
    m.clock ? '線越往上越快。' : '',
    points.length < recs.length && !filtered ? `同一天有好幾筆時，取${perDay}的那筆。` : '',
    m.gear ? '分好幾段時，取最高的檔位。' : '',
    filtered && (m.id === 'hr' || m.id === 'kcal') ? `${m.name}是整筆的，只算整筆都是這個檔位的紀錄。` : '',
    filtered && m.id !== 'hr' && m.id !== 'kcal' ? '只算這個檔位的那幾段。' : ''].join('');
}

/** 單選的小按鈕（折線圖切換、泳姿、有氧項目用過的名稱、一台機器的兩種動作）。 */
function radioChip(label, on, onClick, id) {
  const b = el('button', on ? 'on' : '', label);
  b.type = 'button';
  if (id != null) b.dataset.id = id;
  b.setAttribute('role', 'radio');
  b.setAttribute('aria-checked', String(on));
  b.addEventListener('click', onClick);
  return b;
}

/** 離開單筆內容（按返回、刪除後）：回到打開它的地方。 */
function leaveDetail() {
  revokeScope('detail');
  return state.detailReturn === 'machine' ? openMachine(state.machine, true) : goHistory(state.histTab, true);
}

async function updateBackupReminder() {
  const n = state.records.length;
  const last = await db.getSetting('lastBackupAt', null);
  let msg = '';
  if (n > 0) {
    if (!last) {
      if (n >= 3) msg = `已經有 ${n} 筆紀錄，還沒備份過。`;
    } else {
      const days = Math.floor((Date.now() - last) / 86400000);
      const changed = state.records.some((r) => (r.updatedAt || 0) > last);
      if (days >= 7 && changed) msg = `已經 ${days} 天沒備份了。`;
    }
  }
  $('backup-reminder-text').textContent = msg;
  $('backup-reminder').hidden = !msg;
}

// ---------- 新增／修改 ----------

function equipmentList() {
  return allEquipment(state.custom);
}

// 選單裡同一個部位再按品牌分組，順序照這個
const GROUP_ORDER = [...BRANDS, '通用', '我新增的', '這筆紀錄的器材'];

function groupOf(e) {
  return e.group || e.brand || (e.custom ? '我新增的' : '通用');
}

/**
 * 重畫器材選單。有選部位就只列那個部位的器材；選「全部」（部位＝''）列全部。同一個部位再按品牌分組。
 * 已選的器材就算不屬於這個部位（例如 AI 判斷的部位跟清單分類不同）也留在選單裡，不會被藏掉；
 * 清單裡沒有的名稱（例如舊紀錄用的舊名稱）放在「這筆紀錄的器材」。
 */
function fillEquipmentSelect(selected) {
  const sel = $('f-equipment');
  const filter = currentBodyPart();
  sel.replaceChildren(new Option(filter ? `請選擇器材（${filter}）…` : '請選擇器材…', ''));
  const list = equipmentList();
  if (selected && selected !== NEW_EQUIP && !findEquipment(list, selected)) {
    list.push({ name: selected, bodyPart: filter || findByOldName(selected)?.bodyPart || '其他', group: '這筆紀錄的器材' });
  }
  const shown = filter ? list.filter((e) => e.bodyPart === filter || e.name === selected) : list;
  for (const part of BODY_PARTS) {
    const items = shown.filter((e) => e.bodyPart === part);
    for (const group of GROUP_ORDER) {
      const inGroup = items.filter((e) => groupOf(e) === group);
      if (!inGroup.length) continue;
      const og = document.createElement('optgroup');
      og.label = `${part}・${group}`;
      for (const e of inGroup) og.append(new Option(e.name, e.name));
      sel.append(og);
    }
  }
  sel.append(new Option('＋ 新增器材…', NEW_EQUIP));
  sel.value = selected && selected !== NEW_EQUIP ? selected : '';
  $('new-equip-row').hidden = true;
  renderEquipPick();
}

// ---------- 器材清單（v1.5.0）：取代手機內建的下拉選單，每台有示意圖縮圖、人體小圖、練哪裡 ----------
// 存值還是用隱藏的 #f-equipment（原本的程式都照舊用它）；清單照那個選單目前的分組來畫（已經按部位篩過）。

/**
 * 器材名稱拆成兩行，從最後一組括號拆：「腿推機（HOIST Leg Press）」→ ['腿推機', 'HOIST Leg Press']、
 * 「大腿內側（內收）（HOIST Inner Thigh）」→ ['大腿內側（內收）', 'HOIST Inner Thigh']；沒有括號的整個當第一行。
 */
function splitEquipName(name) {
  const m = /^(.+)（([^（）]+)）$/.exec(name);
  return m ? [m[1], m[2]] : [name, ''];
}

/** 清單上的「練：…」（只寫白話位置；肌肉名稱和出處在「怎麼操作」裡）。 */
function muscleText(g) {
  return g?.muscles ? `練：${g.muscles.names.map((n) => n[0]).join('、')}` : '';
}

function picImg(cls, src, w, h) {
  const img = el('img', cls);
  img.src = src;
  img.alt = '';
  img.width = w;
  img.height = h;
  img.decoding = 'async';
  return img;
}

/** 一台器材的圖：示意圖縮圖＋人體小圖（還沒做的留空位，對齊用）；沒有示意圖的放部位方塊（清單裡找不到的器材用 part）。 */
function equipPics(name, part = '其他') {
  const e = findEquipment(equipmentList(), name) || findByOldName(name);
  const g = motionGuide(e?.motion);
  const pics = [g ? picImg('eq-thumb', `illus/thumb/${g.id}.svg`, 104, 65) : el('span', 'eq-part', e?.bodyPart || part),
    g?.muscles ? picImg('eq-body', `illus/body/${g.muscles.fig}.svg`, 54, 66) : el('span', 'eq-body')];
  return { pics, g };
}

function equipText(name, g) {
  const [main, sub] = splitEquipName(name);
  const t = el('span', 'eq-text');
  t.append(el('span', 'eq-name', main));
  if (sub) t.append(el('span', 'eq-sub', sub));
  const m = muscleText(g);
  if (m) t.append(el('span', 'eq-muscle', m));
  return t;
}

/** 表單上的「器材」按鈕：顯示目前選的器材（圖、名稱、練哪裡），沒選時顯示「請選擇器材…」。 */
function renderEquipPick() {
  const v = $('f-equipment').value;
  const box = $('ep-thumb');
  if (!v || v === NEW_EQUIP) {
    const part = currentBodyPart();
    $('ep-name').textContent = v === NEW_EQUIP ? '＋ 新增器材（在下面輸入名稱）' : `請選擇器材${part ? `（${part}）` : ''}…`;
    $('ep-name').classList.toggle('placeholder', !v);
    $('ep-sub').hidden = true;
    $('ep-muscle').hidden = true;
    box.replaceChildren();
    box.hidden = true;
    return;
  }
  const { pics, g } = equipPics(v);
  box.replaceChildren(...pics);
  box.hidden = false;
  const [main, sub] = splitEquipName(v);
  $('ep-name').textContent = main;
  $('ep-name').classList.remove('placeholder');
  $('ep-sub').textContent = sub;
  $('ep-sub').hidden = !sub;
  const m = muscleText(g);
  $('ep-muscle').textContent = m;
  $('ep-muscle').hidden = !m;
}

function equipRow(value, current) {
  const b = el('button', 'eq-row');
  b.type = 'button';
  b.dataset.value = value;
  const { pics, g } = equipPics(value);
  const box = el('span', 'eq-pics');
  box.append(...pics);
  b.append(box, equipText(value, g));
  if (value === current) {
    b.classList.add('on');
    b.setAttribute('aria-current', 'true');
  }
  return b;
}

function renderEquipSheet() {
  const sel = $('f-equipment');
  const part = currentBodyPart();
  $('equip-sheet-title').textContent = `選擇器材${part ? `（${part}）` : ''}`;
  for (const b of $('equip-parts').querySelectorAll('button')) {
    const on = b.dataset.part === part;
    b.classList.toggle('on', on);
    b.setAttribute('aria-checked', String(on));
  }
  const rows = [];
  for (const node of sel.children) {
    if (node.tagName === 'OPTGROUP') {
      rows.push(el('h3', 'eq-group', node.label));
      for (const o of node.children) rows.push(equipRow(o.value, sel.value));
    } else if (node.value === NEW_EQUIP) {
      const b = el('button', 'eq-row new');
      b.type = 'button';
      b.dataset.value = NEW_EQUIP;
      const t = el('span', 'eq-text');
      t.append(el('span', 'eq-name', '＋ 新增器材…'), el('span', 'eq-sub', '清單裡沒有的器材，自己輸入名稱'));
      b.append(t);
      rows.push(b);
    }
  }
  $('equip-list').replaceChildren(...rows);
}

function openEquipSheet() {
  renderEquipSheet();
  $('equip-sheet').hidden = false;
  document.body.classList.add('sheet-open');
  const on = $('equip-list').querySelector('.eq-row.on');
  if (on) on.scrollIntoView({ block: 'center' });
  else $('equip-list').scrollTop = 0;
  (on || $('btn-equip-close')).focus({ preventScroll: true });
}

function closeEquipSheet() {
  if ($('equip-sheet').hidden) return;
  $('equip-sheet').hidden = true;
  document.body.classList.remove('sheet-open');
  $('btn-equip-pick').focus({ preventScroll: true });
}

/** 在清單點一台：寫進隱藏的選單，觸發原本的 change（部位自動帶、上次重量、怎麼操作都照舊）。 */
function pickEquip(value) {
  const sel = $('f-equipment');
  closeEquipSheet();
  if (sel.value === value && value !== NEW_EQUIP) return;
  sel.value = value;
  sel.dispatchEvent(new Event('change'));
}

function setBodyPart(part) {
  for (const b of $('f-bodypart').querySelectorAll('button')) {
    const on = b.dataset.part === part;
    b.classList.toggle('on', on);
    b.setAttribute('aria-checked', String(on));
  }
}

/** 目前選的部位；選「全部」或都沒選時是 ''。 */
function currentBodyPart() {
  return $('f-bodypart').querySelector('button.on')?.dataset.part || '';
}

/** 這個器材算不算這個部位的（沒選器材、選「全部」、清單裡找不到的器材都算符合）。 */
function fitsPart(name, part) {
  if (!name || !part) return true;
  const e = findEquipment(equipmentList(), name);
  return !e || e.bodyPart === part;
}

/** 點部位按鈕：選單換成只列這個部位；已選的器材不是這個部位的就清掉重選。 */
function choosePart(part) {
  if (part === currentBodyPart()) return;
  setBodyPart(part);
  markDirty();
  const v = $('f-equipment').value;
  if (v === NEW_EQUIP) {
    // 正在輸入新器材名稱：只換選單內容，輸入框留著（新器材會歸到剛點的部位）
    fillEquipmentSelect('');
    $('f-equipment').value = NEW_EQUIP;
    $('new-equip-row').hidden = false;
    renderGuide();
    return;
  }
  fillEquipmentSelect(fitsPart(v, part) ? v : '');
  updateLastTime();
}

async function addCustomEquipment(rawName, bodyPart) {
  const name = String(rawName || '').trim().replace(/\s+/g, ' ');
  if (!name) throw new Error('請輸入器材名稱。');
  if (name.length > 30) throw new Error('器材名稱最多 30 個字。');
  if (name === NEW_EQUIP) throw new Error('這個名稱不能用。');
  if (!findEquipment(equipmentList(), name)) {
    state.custom = [...state.custom, { name, bodyPart: normalizeBodyPart(bodyPart) }];
    await db.setSetting('customEquipment', state.custom);
  }
  return name;
}

function markDirty() {
  if (state.edit) state.edit.dirty = true;
}

/** 開始新增或修改一筆（重訓、有氧共用）：準備 state.edit，修改時把照片讀進來。 */
async function startEdit(rec, kind) {
  cancelAI();
  revokeScope('form');
  state.edit = {
    kind, // 'lift' 或 'cardio'：決定照片放哪個表單
    id: rec?.id || db.newId(),
    isNew: !rec,
    createdAt: rec?.createdAt || Date.now(),
    photos: [],
    removed: [],
    ai: rec?.ai || null,
    dirty: false,
  };
  if (rec) {
    const stored = await db.getPhotosOf(rec.id);
    const order = new Map((rec.photoIds || []).map((id, i) => [id, i]));
    stored.sort((a, b) => (order.get(a.id) ?? 99) - (order.get(b.id) ?? 99));
    for (const p of stored) {
      state.edit.photos.push({ id: p.id, isNew: false, data: p.data, thumb: p.thumb, w: p.w, h: p.h, url: track('form', bufferToUrl(p.thumb)) });
    }
  }
}

async function openForm(recordId = null) {
  const rec = recordId ? await db.getRecord(recordId) : null;
  await startEdit(rec, 'lift');
  $('f-guide-slot').append($('guide'));
  setBodyPart(rec?.bodyPart || '');
  fillEquipmentSelect(rec?.equipment || '');
  $('f-weight').value = rec ? trimNum(rec.weight) : '';
  setSeg('f-unit', rec?.unit || state.unit);
  $('f-sets').value = rec?.sets ?? '';
  $('f-date').value = rec?.date || localStamp(new Date());
  $('f-note').value = rec?.note || '';
  $('form-error').hidden = true;
  hideAIStatus();
  renderPhotoStrip();
  updateLastTime();
  show('form', rec ? '修改重訓' : '新增重訓');
}

function backToForm() {
  const v = $('f-equipment').value;
  fillEquipmentSelect(v);
  show('form', state.edit.isNew ? '新增重訓' : '修改重訓');
  if (state.apiKey && $('btn-ai-settings').hidden === false) hideAIStatus();
  renderPhotoStrip();
}

async function cancelForm() {
  if (state.edit?.dirty && !(await confirmModal('還沒儲存，確定要離開嗎？', '離開'))) return;
  const edit = state.edit;
  cancelAI();
  state.edit = null;
  revokeScope('form');
  if (edit && !edit.isNew) await openDetail(edit.id);
  else await goHome();
}

function renderPhotoStrip() {
  const edit = state.edit;
  if (!edit) return;
  const pre = edit.kind === 'cardio' ? 'c-' : '';
  const strip = $(`${pre}photo-strip`);
  strip.replaceChildren();
  edit.photos.forEach((p, i) => {
    const box = el('div', 'thumb');
    const img = el('img');
    img.src = p.url;
    img.alt = `照片 ${i + 1}`;
    img.addEventListener('click', () => openViewer(p.data));
    const rm = el('button', 'remove', '✕');
    rm.type = 'button';
    rm.setAttribute('aria-label', `移除照片 ${i + 1}`);
    rm.addEventListener('click', () => removePhoto(i));
    box.append(img, rm);
    strip.append(box);
  });
  const full = edit.photos.length >= MAX_PHOTOS;
  for (const id of ['camera', 'album']) {
    $(`${pre}in-${id}`).disabled = full;
    $(`${pre}lbl-${id}`).classList.toggle('disabled', full);
  }
  $('btn-ai').disabled = edit.photos.length === 0 || !!state.aiAbort;
}

async function addFiles(fileList) {
  const edit = state.edit;
  if (!edit) return;
  const files = [...(fileList || [])];
  const room = MAX_PHOTOS - edit.photos.length;
  if (room <= 0) return toast(`最多 ${MAX_PHOTOS} 張照片`);
  if (files.length > room) toast(`最多 ${MAX_PHOTOS} 張，只加入前 ${room} 張`);
  for (const f of files.slice(0, room)) {
    try {
      const p = await preparePhoto(f);
      if (state.edit !== edit) return; // 已經離開這個畫面
      edit.photos.push({ id: db.newId(), isNew: true, ...p, url: track('form', bufferToUrl(p.thumb)) });
      edit.dirty = true;
      renderPhotoStrip();
    } catch (e) {
      toast(e?.message || '照片讀取失敗');
    }
  }
}

function removePhoto(i) {
  const edit = state.edit;
  const [p] = edit.photos.splice(i, 1);
  if (p && !p.isNew) edit.removed.push(p.id);
  edit.dirty = true;
  renderPhotoStrip();
}

function updateLastTime() {
  const name = $('f-equipment').value;
  const box = $('last-time');
  // 改過名的器材，舊名稱的紀錄也算同一台
  const names = name && name !== NEW_EQUIP ? sameMachineNames(name) : [];
  const prev = names.length
    ? state.records.find((r) => !isCardio(r) && names.includes(r.equipment) && r.id !== state.edit?.id)
    : null;
  renderGuide();
  showLastTime(box, prev, prev ? `${fmtWeight(prev)}${prev.sets ? ` × ${prev.sets} 組` : ''}` : '');
}

/** 黃框「上次…」（重訓、有氧共用）；沒有上次就收起來。 */
function showLastTime(box, prev, what) {
  if (!prev) {
    box.hidden = true;
    return;
  }
  // 換到別台（或第一次出現）才閃；同一台重畫（例如點同一個部位）不重閃
  const changed = box.hidden || box.dataset.prev !== String(prev.id);
  box.replaceChildren(el('span', 'lt-when', `上次（${dayLabel(prev.date.slice(0, 10))}）`), el('span', 'lt-what', what));
  box.dataset.prev = String(prev.id);
  box.hidden = false;
  if (changed) {
    box.classList.remove('flash');
    void box.offsetWidth; // 讓瀏覽器重新開始動畫
    box.classList.add('flash');
  }
}

/** 選到的器材的操作說明：示意圖、操作要點、挑好的影片（點了才載入）、YouTube 搜尋連結。 */
function renderGuide() {
  const name = $('f-equipment').value;
  renderEquipPick();
  if (!name || name === NEW_EQUIP) return hideGuide();
  const e = findEquipment(equipmentList(), name) || findByOldName(name);
  showGuide({ name: e?.name || name, motions: e?.motions || (e?.motion ? [e.motion] : []), query: searchQuery(e, name) });
}

function hideGuide() {
  $('guide').hidden = true;
  stopGuideVideo();
  clearGuideAnim();
}

/** 顯示「怎麼操作」。motions 有兩種以上時（例如臀腿／反向挺髖），上面多一排按鈕切換動作；id 是目前看的那種。 */
function showGuide(target, id = target.motions[0]) {
  const { name, motions, query } = target;
  const box = $('guide');
  stopGuideVideo();
  const g = motionGuide(id);
  $('guide-variants').hidden = motions.length < 2;
  $('guide-variants').replaceChildren(...(motions.length < 2 ? []
    : motions.map((m) => radioChip(motionGuide(m).title, m === id, () => showGuide(target, m), m))));
  $('guide-title').textContent = g ? g.title : name;
  renderMuscles(g);
  const img = $('guide-img');
  if (g) {
    img.src = `illus/${g.id}.svg`;
    img.alt = g.alt;
  } else {
    img.removeAttribute('src');
  }
  img.hidden = !g || !!g.anim;
  if (g?.anim) renderGuideAnim(g);
  else clearGuideAnim();
  $('guide-tips').replaceChildren(...(g ? g.tips.map((t) => el('li', null, t)) : []));
  $('guide-tips').hidden = !g;
  renderDose(g);
  $('guide-note').hidden = !g;
  $('guide-note').textContent = g?.machine === false ? '一般動作要點。' : '一般動作要點；座椅、靠墊怎麼調以機台上的說明為準。';
  const v = VIDEOS[name];
  $('guide-video').hidden = !(v && isVideoId(v.id));
  if (v && isVideoId(v.id)) {
    $('btn-guide-video').dataset.video = v.id;
    $('guide-video-info').textContent = `影片：${v.title}（${v.channel}）`;
  }
  $('guide-yt').href = `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}`;
  box.hidden = false;
}

// ---------- 動畫示意圖＋常見錯誤（v1.4.0 樣張） ----------
// 動畫 SVG 直接放進畫面（不用 <img>），才能暫停在當下那一格（SVG 的 pauseAnimations）。
// 檔案是自己的（illus/anim/），放進畫面前仍只留畫線條、文字、動畫的標籤，程式、連結、樣式一律拿掉。

const SVG_NS = 'http://www.w3.org/2000/svg';
const SVG_TAGS = new Set(['svg', 'g', 'polyline', 'polygon', 'line', 'path', 'circle', 'ellipse', 'rect', 'text', 'tspan', 'animate', 'set', 'title', 'desc']);
const SVG_ANIM_ATTRS = new Set(['points', 'cx', 'cy', 'r', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'opacity']);
const svgCache = new Map(); // 網址 → 檔案內容（同一張圖不重抓）
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const anim = { token: 0, paused: false };

async function loadSvg(url) {
  if (!svgCache.has(url)) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    svgCache.set(url, await r.text());
  }
  const doc = new DOMParser().parseFromString(svgCache.get(url), 'image/svg+xml');
  const root = doc.documentElement;
  if (root.namespaceURI !== SVG_NS || root.localName !== 'svg' || doc.getElementsByTagName('parsererror').length) {
    throw new Error('不是 SVG');
  }
  for (const n of [...root.querySelectorAll('*')]) {
    const bad = n.namespaceURI !== SVG_NS || !SVG_TAGS.has(n.localName)
      || ((n.localName === 'animate' || n.localName === 'set') && !SVG_ANIM_ATTRS.has(n.getAttribute('attributeName')));
    if (bad) n.remove();
  }
  for (const n of [root, ...root.querySelectorAll('*')]) {
    for (const a of [...n.attributes]) {
      if (/^on/i.test(a.name) || /href$/i.test(a.localName) || a.name === 'style' || a.name === 'class') n.removeAttribute(a.name);
    }
  }
  const svg = document.importNode(root, true);
  svg.removeAttribute('role');
  svg.setAttribute('aria-hidden', 'true'); // 說明文字放在外框（role="img"）上
  return svg;
}

function guideSvgs(scope = $('guide-anim')) {
  return [...scope.querySelectorAll('svg')];
}

/** 放進畫面（或換到這個畫面）的動畫：從頭播；暫停中（含手機開「減少動態效果」）就停在代表性的那一格。 */
function startSvg(svg) {
  if (anim.paused || !FORM_VIEWS.includes(state.view)) {
    svg.pauseAnimations();
    if (anim.paused) svg.setCurrentTime(parseFloat(svg.getAttribute('data-still')) || 0);
  } else {
    svg.setCurrentTime(0);
    svg.unpauseAnimations();
  }
}

function setAnimPaused(p) {
  anim.paused = p;
  for (const s of guideSvgs()) {
    if (p) s.pauseAnimations();
    else s.unpauseAnimations();
  }
  const b = $('btn-guide-pause');
  b.textContent = p ? '▶ 播放' : '⏸ 暫停';
  b.setAttribute('aria-pressed', String(p));
}

/** 離開表單時先停（不改按鈕狀態），回到表單再照原本的狀態播。 */
function holdGuideAnim(hold) {
  for (const s of guideSvgs()) {
    if (hold || anim.paused) s.pauseAnimations();
    else s.unpauseAnimations();
  }
}

function showMistakes(on) {
  $('guide-stage').hidden = on;
  $('guide-anim-hint').hidden = on;
  $('guide-mistakes').hidden = !on;
  const b = $('btn-guide-mistakes');
  b.textContent = on ? '↩ 看正確動作' : '⚠ 常見錯誤';
  b.setAttribute('aria-pressed', String(on));
  for (const s of guideSvgs(on ? $('guide-mistakes') : $('guide-stage'))) startSvg(s);
}

function clearGuideAnim() {
  anim.token += 1;
  $('guide-anim').hidden = true;
  $('guide-stage').replaceChildren();
  $('guide-mistakes').replaceChildren();
}

function sourceLink(id) {
  const s = SOURCES[id];
  const a = el('a', null, `${s.title} ↗`);
  a.href = s.url;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  return a;
}

/** 依機構分組列出處：「ACE（美國運動委員會） 文章↗、文章↗；NSCA（…） 文章↗」。 */
function appendByOrg(p, ids) {
  const orgs = [...new Set(ids.map((id) => SOURCES[id].org))];
  orgs.forEach((org, k) => {
    p.append(k ? '；' : '', `${org}（${ORGS[org]}）`);
    ids.filter((id) => SOURCES[id].org === org).forEach((id, j) => p.append(j ? '、' : ' ', sourceLink(id)));
  });
}

/** 出處那一行：有權威來源的寫機構和文章；推論的標「一般原則」，寫依哪條原則推論（使用者 12-21 定的）。 */
function sourceLine(m) {
  const p = el('p', 'mk-src');
  if (m.basis === 'general') {
    const rule = GENERAL_RULES[m.rule] || GENERAL_RULES.rom;
    p.append(el('span', 'tag-general', '一般原則'), ` 這台沒有權威來源直接寫這個錯誤；${rule.text}，依此推論。依據：`);
    rule.src.forEach((id, k) => p.append(k ? '、' : '', `${SOURCES[id].org} `, sourceLink(id)));
    if (m.ref?.length) {
      p.append('。正確做法參考：');
      appendByOrg(p, m.ref);
    }
    return p;
  }
  p.append('出處：');
  appendByOrg(p, m.src);
  return p;
}

/** 「怎麼操作」裡的練到哪裡：白話位置（肌肉名稱），加出處（v1.5.0）。 */
function renderMuscles(g) {
  const p = $('guide-muscles');
  if (!g?.muscles) {
    p.hidden = true;
    p.replaceChildren();
    return;
  }
  const mu = g.muscles;
  const src = el('span', 'mk-src');
  src.append('出處：');
  appendByOrg(src, mu.src);
  if (mu.note) src.append(`（${mu.note}）`);
  const text = el('span', 'gm-text');
  text.append(el('span', 'gm-what', `練到：${mu.names.map(([a, b]) => (b ? `${a}（${b}）` : a)).join('、')}`), src);
  // 重訓的人體小圖在上面的「器材」按鈕裡；有氧沒有那顆按鈕，放在這裡
  p.classList.toggle('with-body', !!g.cardio);
  p.replaceChildren(...(g.cardio ? [picImg('gm-body', `illus/body/${mu.fig}.svg`, 70, 85)] : []), text);
  p.hidden = false;
}

function doseList(lines) {
  const ul = el('ul', 'dose-lines');
  ul.append(...lines.map((t) => el('li', null, t)));
  return ul;
}

function doseSource(ids, note) {
  const p = el('p', 'mk-src', '出處：');
  appendByOrg(p, ids);
  if (note) p.append(`（${note}）`);
  return p;
}

/** 有氧的「練多久、阻力怎麼調」（v1.7.0）：每種運動自己的時間、檔位先設多少、怎麼調；暖身、心率、怎麼慢慢加收在下面可以點開。 */
function renderDose(g) {
  const box = $('guide-dose');
  const d = g?.dose;
  box.hidden = !d;
  if (!d) {
    box.replaceChildren();
    return;
  }
  const part = (label, lines) => [el('h4', 'dose-label', label), doseList(lines)];
  const more = el('details', 'dose-more');
  const lines = CARDIO_GENERAL.more.filter((x) => (!x.gear || d.gear) && !(x.land && d.water)).map((x) => x.text);
  const moreSrc = CARDIO_GENERAL.src.filter((id) => !(d.water && id === 'acsm-intensity')); // 游泳沒有放心率那條
  more.append(el('summary', null, d.water ? '暖身、怎麼慢慢加' : '暖身、心率、怎麼慢慢加'), doseList(lines), doseSource(moreSrc));
  box.replaceChildren(
    el('h3', 'dose-title', d.gear ? `練多久、${d.gear}怎麼調` : '練多久、強度怎麼抓'),
    ...part('一次多久、一週幾次', d.time),
    ...(d.set ? part(`${d.gear}先設多少`, d.set) : []),
    ...part(d.gear ? '怎麼調' : '強度怎麼抓', d.adjust),
    doseSource(d.src, d.note),
    more,
  );
}

function mistakeCard(g, m, i) {
  const sec = el('section', 'mistake');
  sec.append(el('h4', 'mk-head', i === 0 ? '① 最容易受傷' : '② 新手常犯、效果最差'));
  sec.append(el('p', m.basis === 'none' ? 'mk-what none' : 'mk-what', m.basis === 'none' ? m.what : `✗ ${m.what}`));
  if (m.anim) {
    const st = el('div', 'mk-stage');
    st.dataset.src = `illus/anim/${g.id}-${i + 1}.svg`;
    st.setAttribute('role', 'img');
    st.setAttribute('aria-label', `錯誤示範：${m.what}`);
    sec.append(st);
  }
  sec.append(el('p', 'mk-why', m.why));
  if (m.basis !== 'none') sec.append(sourceLine(m));
  return sec;
}

function renderGuideAnim(g) {
  const token = ++anim.token;
  $('guide-anim').hidden = false;
  $('guide-stage').setAttribute('aria-label', `${g.alt}（動畫：${g.pace || (g.cardio ? '連續動作，放慢播放' : '用力 2 秒、停 1 秒、慢慢放回 3 秒')}）`);
  $('guide-stage').replaceChildren();
  $('guide-mistakes').replaceChildren(...g.mistakes.map((m, i) => mistakeCard(g, m, i)));
  setAnimPaused(reduceMotion.matches); // 手機開「減少動態效果」時不自己動，按「▶ 播放」才播
  showMistakes(false);
  const jobs = [[$('guide-stage'), `illus/anim/${g.id}.svg`],
    ...[...$('guide-mistakes').querySelectorAll('.mk-stage')].map((b) => [b, b.dataset.src])];
  for (const [box, url] of jobs) {
    loadSvg(url).then((svg) => {
      if (token !== anim.token) return; // 已經換別台器材
      box.replaceChildren(svg);
      startSvg(svg);
    }).catch(() => {
      if (token !== anim.token) return;
      if (box === $('guide-stage')) {
        // 動畫讀不到：改放靜態圖
        const img = el('img', 'guide-img');
        img.src = `illus/${g.id}.svg`;
        img.alt = g.alt;
        box.replaceChildren(img);
      } else {
        box.replaceChildren(el('p', 'hint', '錯誤示範的動畫讀不到，請重新整理後再試。'));
      }
    });
  }
}

/** 收掉嵌入的影片（換器材、離開表單時），免得在背景繼續播。 */
function stopGuideVideo() {
  $('guide-video-box').replaceChildren();
  $('btn-guide-video').hidden = false;
}

function playGuideVideo() {
  const id = $('btn-guide-video').dataset.video;
  if (!isVideoId(id)) return;
  if (!navigator.onLine) {
    toast('沒有網路，影片播不了。');
    return;
  }
  const f = document.createElement('iframe');
  f.src = `https://www.youtube-nocookie.com/embed/${id}?rel=0&playsinline=1`;
  f.title = '教學影片';
  f.allow = 'encrypted-media; picture-in-picture; fullscreen';
  f.allowFullscreen = true;
  f.referrerPolicy = 'strict-origin-when-cross-origin';
  $('guide-video-box').replaceChildren(f);
  $('btn-guide-video').hidden = true;
}

async function save() {
  const edit = state.edit;
  if (!edit) return;
  const showErr = (m) => {
    $('form-error').textContent = m;
    $('form-error').hidden = false;
    $('form-error').scrollIntoView({ block: 'center' });
  };
  $('form-error').hidden = true;

  const equipment = $('f-equipment').value;
  if (!equipment || equipment === NEW_EQUIP) return showErr('請選擇器材（或先用 AI 辨識照片）。');
  const weightStr = $('f-weight').value.trim();
  const weight = Number(weightStr);
  if (!weightStr || !Number.isFinite(weight) || weight <= 0) return showErr('請填重量（大於 0 的數字）。');
  if (weight >= 1000) return showErr('重量超過 1000，請確認有沒有打錯。');
  const setsStr = $('f-sets').value.trim();
  let sets = null;
  if (setsStr) {
    sets = Number(setsStr);
    if (!Number.isInteger(sets) || sets < 1 || sets > 99) return showErr('組數要是 1～99 的整數。');
  }
  const date = $('f-date').value;
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(date)) return showErr('請填日期時間。');
  const bodyPart = currentBodyPart() || findEquipment(equipmentList(), equipment)?.bodyPart
    || findByOldName(equipment)?.bodyPart || '其他';

  const record = {
    id: edit.id,
    date: date.slice(0, 16),
    equipment,
    bodyPart,
    weight: Math.round(weight * 100) / 100,
    unit: getSeg('f-unit'),
    sets,
    note: $('f-note').value.trim().slice(0, 500),
    photoIds: edit.photos.map((p) => p.id),
    ai: edit.ai,
    createdAt: edit.createdAt,
    updatedAt: Date.now(),
  };
  await persist(record, $('btn-save'), showErr, async () => {
    // AI 或手動輸入的新器材，存檔成功後才加進「我的器材」（內建器材改名前的舊名稱不算新器材）
    if (!findEquipment(allEquipment(state.custom), equipment) && !findByOldName(equipment)) {
      try { await addCustomEquipment(equipment, bodyPart); } catch { /* 器材清單沒加到不影響紀錄 */ }
    }
  });
}

/** 把一筆紀錄和照片寫進資料庫（重訓、有氧共用）；沒存成功會留在表單上顯示原因。 */
async function persist(record, btn, showErr, afterSave) {
  const edit = state.edit;
  const now = record.updatedAt;
  const newPhotos = edit.photos
    .filter((p) => p.isNew)
    .map((p) => ({ id: p.id, recordId: edit.id, type: 'image/jpeg', data: p.data, thumb: p.thumb, w: p.w, h: p.h, createdAt: now }));

  btn.disabled = true;
  try {
    await db.saveRecord(record, newPhotos, edit.removed);
  } catch (e) {
    btn.disabled = false;
    return showErr(e?.name === 'QuotaExceededError'
      ? '手機空間不夠，這筆沒有存進去。請先匯出備份、清出空間再試。'
      : '這筆沒有存進去，請再試一次。');
  }
  btn.disabled = false;
  await afterSave?.();
  cancelAI();
  state.edit = null;
  revokeScope('form');
  toast('已儲存');
  if (edit.isNew) await goHome();
  else await openDetail(record.id);
}

// ---------- 新增／修改 有氧（v1.7.0） ----------
// 項目、欄位、檢查、總計的算法都在 cardio.js；這裡只管畫面。

const cardioForm = { type: null, stroke: '' };

async function openCardioForm(recordId = null) {
  const rec = recordId ? await db.getRecord(recordId) : null;
  await startEdit(rec, 'cardio');
  $('c-guide-slot').append($('guide'));
  $('c-hr').value = rec?.hr ?? '';
  $('c-kcal').value = rec?.kcal ?? '';
  $('c-date').value = rec?.date || localStamp(new Date());
  $('c-note').value = rec?.note || '';
  $('c-name').value = rec?.activity === 'other' ? rec.equipment : '';
  $('c-error').hidden = true;
  cardioForm.type = null;
  cardioForm.stroke = rec?.stroke || '';
  renderPhotoStrip();
  chooseCardio(rec ? cardioType(rec.activity) : null, rec?.segs);
  show('cardio', rec ? '修改有氧' : '新增有氧');
}

/** 選一個有氧項目：換成那個項目要填的格子。已經填的時間、距離這些共同欄位會留著。 */
function chooseCardio(type, segs = null) {
  const before = segs || (cardioForm.type ? readSegInputs() : [{}]);
  const same = cardioForm.type && type && cardioForm.type.unit === type.unit; // 單位不同（公里、公尺）時距離不能照搬
  cardioForm.type = type;
  // 一週總量是所有有氧加起來的，只在這裡放一次
  $('c-week').replaceChildren(el('summary', null, '所有有氧加起來，一週要多少？'), doseList(CARDIO_GENERAL.week), doseSource(CARDIO_GENERAL.weekSrc));
  $('c-types').replaceChildren(...cardio.CARDIO_TYPES.map((t) => {
    const b = radioChip('', t === type, () => {
      if (t === cardioForm.type) return;
      markDirty();
      chooseCardio(t);
    }, t.id);
    if (motionGuide(t.id)) b.append(picImg('', `illus/thumb/${t.id}.svg`, 104, 65));
    b.append(el('span', null, cardio.shortName(t)));
    return b;
  }));
  $('c-body').hidden = !type;
  $('c-name-row').hidden = type?.id !== 'other';
  if (!type) {
    $('c-last').hidden = true;
    hideGuide();
    return;
  }
  if (type.id === 'other') renderCardioNames();
  $('c-stroke-row').hidden = !type.strokes;
  if (type.strokes) renderStrokes();
  $('btn-add-seg').hidden = !type.gears.length;
  const keep = segs || before.slice(0, type.gears.length ? before.length : 1).map((g) => (same ? g : { ...g, dist: '' }));
  renderSegs(keep.length ? keep : [{}]);
  updateCardioLast();
  const g = motionGuide(type.id);
  if (type.id === 'other') hideGuide();
  else showGuide({ name: type.name, motions: g ? [g.id] : [], query: `${cardio.shortName(type)} 正確姿勢 教學` });
}

/** 「其他」用過的名稱：點了直接帶入，名稱一樣才會算成同一個項目。 */
function renderCardioNames() {
  const names = [...new Set(state.records.filter((r) => isCardio(r) && r.activity === 'other').map((r) => r.equipment))];
  $('c-names').replaceChildren(...names.slice(0, 8).map((n) => radioChip(n, n === $('c-name').value.trim(), () => {
    $('c-name').value = n;
    markDirty();
    renderCardioNames();
    updateCardioLast();
  })));
}

function renderStrokes() {
  $('c-stroke').replaceChildren(...cardio.STROKES.map((n) => radioChip(n, n === cardioForm.stroke, () => {
    cardioForm.stroke = n === cardioForm.stroke ? '' : n; // 再點一次取消
    markDirty();
    renderStrokes();
  })));
}

function numInput(key, value, label) {
  const i = el('input');
  i.type = 'number';
  i.inputMode = cardio.FIELDS[key]?.int || key === 'min' || key === 'sec' ? 'numeric' : 'decimal';
  i.step = 'any';
  i.dataset.key = key;
  i.value = value ?? '';
  if (key === 'sec') i.placeholder = '0';
  if (label) i.setAttribute('aria-label', label);
  return i;
}

/** 畫出每一段要填的格子。segs 可以是存好的紀錄（sec 秒數），也可以是還沒存的輸入（min、sec 兩格文字）。 */
function renderSegs(segs) {
  const { type } = cardioForm;
  $('c-segs').replaceChildren(...segs.map((g, i) => {
    const box = el('div', 'c-seg');
    if (segs.length > 1) {
      const head = el('div', 'c-seg-head');
      const rm = el('button', 'btn small', '刪掉這段');
      rm.type = 'button';
      rm.addEventListener('click', () => {
        const left = readSegInputs();
        left.splice(i, 1);
        markDirty();
        renderSegs(left);
      });
      head.append(el('strong', null, `第 ${i + 1} 段`), rm);
      box.append(head);
    }
    const saved = typeof g.sec === 'number';
    const grid = el('div', 'c-grid');
    const time = el('div', 'c-field wide');
    const row = el('div', 'c-time');
    const n = segs.length > 1 ? `第 ${i + 1} 段` : '';
    row.append(numInput('min', saved ? Math.floor(g.sec / 60) : g.min, `${n}運動時間（分）`), el('span', null, '分'),
      numInput('sec', saved ? (g.sec % 60 || '') : g.sec, `${n}運動時間（秒）`), el('span', null, '秒'));
    time.append(el('span', 'label', '運動時間（必填）'), row);
    grid.append(time);
    for (const key of type.fields) {
      const lab = el('label', 'c-field');
      const unit = cardio.fieldUnit(type, key);
      const name = cardio.fieldLabel(type, key);
      lab.append(el('span', 'label', unit && !name.includes('（') ? `${name}（${unit}）` : name), numInput(key, g[key]));
      grid.append(lab);
    }
    box.append(grid);
    return box;
  }));
  $('btn-add-seg').disabled = segs.length >= cardio.MAX_SEGS;
  updateCardioTotal();
}

/** 目前每一段填了什麼（還是文字，沒檢查）。 */
function readSegInputs() {
  return [...$('c-segs').children].map((box) => Object.fromEntries([...box.querySelectorAll('input')].map((i) => [i.dataset.key, i.value])));
}

/** 檢查並轉成要存的格式；有問題就丟錯（訊息直接給使用者看）。 */
function parseSegs() {
  const { type } = cardioForm;
  const raw = readSegInputs();
  return raw.map((g, i) => {
    const where = raw.length > 1 ? `第 ${i + 1} 段的` : '';
    const seg = { sec: cardio.parseTime(g.min, g.sec, where) };
    for (const key of type.fields) {
      const v = cardio.parseField(type, key, g[key], where);
      if (v != null) seg[key] = v;
    }
    return seg;
  });
}

/** 邊填邊算總計；還沒填好（或填錯）就先不顯示，錯誤等按儲存再講。 */
function updateCardioTotal() {
  const { type } = cardioForm;
  let line = '';
  try {
    const segs = parseSegs();
    const t = cardio.totals(type, segs);
    line = [segs.length > 1 || t.amount != null ? cardio.fmtDuration(t.sec) : '', t.amount == null ? '' : cardio.fmtAmount(type, t.amount),
      t.rate == null ? '' : `平均 ${cardio.fmtRate(type, t.rate)}`].filter(Boolean).join('、');
  } catch {
    /* 還在填 */
  }
  $('c-total').textContent = line ? `總計：${line}` : '';
  $('c-total').hidden = !line;
}

function updateCardioLast() {
  const { type } = cardioForm;
  const name = $('c-name').value.trim();
  const prev = state.records.find((r) => isCardio(r) && cardioType(r.activity) === type && r.id !== state.edit?.id
    && (type.id !== 'other' || r.equipment === name));
  showLastTime($('c-last'), prev, prev ? [cardio.mainText(prev), cardio.subText(prev)].filter(Boolean).join(' · ') : '');
}

async function saveCardio() {
  const edit = state.edit;
  if (!edit) return;
  const showErr = (m) => {
    $('c-error').textContent = m;
    $('c-error').hidden = false;
    $('c-error').scrollIntoView({ block: 'center' });
  };
  $('c-error').hidden = true;
  const { type } = cardioForm;
  if (!type) return showErr('請先選項目。');
  const name = type.id === 'other' ? $('c-name').value.trim().replace(/\s+/g, ' ') : type.name;
  if (!name) return showErr('請填這個運動的名稱。');
  let segs;
  let hr;
  let kcal;
  try {
    segs = parseSegs();
    hr = cardio.parseInRange($('c-hr').value, cardio.HR_RANGE, '平均心率');
    kcal = cardio.parseInRange($('c-kcal').value, cardio.KCAL_RANGE, '消耗熱量');
  } catch (e) {
    return showErr(e.message);
  }
  const date = $('c-date').value;
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(date)) return showErr('請填日期時間。');
  await persist({
    id: edit.id,
    kind: 'cardio',
    activity: type.id,
    date: date.slice(0, 16),
    equipment: name.slice(0, 30),
    bodyPart: '有氧',
    segs,
    stroke: type.strokes && cardioForm.stroke ? cardioForm.stroke : null,
    hr,
    kcal,
    note: $('c-note').value.trim().slice(0, 500),
    photoIds: edit.photos.map((p) => p.id),
    ai: null,
    createdAt: edit.createdAt,
    updatedAt: Date.now(),
  }, $('btn-c-save'), showErr);
}

/** 單筆內容的有氧細節：一行一項，沒填的不列。 */
function cardioRows(r) {
  const type = cardioType(r.activity);
  const t = cardio.totals(type, r.segs);
  const seg = r.segs[0];
  const one = r.segs.length === 1;
  const rows = [['時間', cardio.fmtDuration(t.sec)]];
  if (t.rate != null) rows.push([type.rate === 'kmh' ? '平均時速' : type.rate === 'min' ? '平均速度' : '平均配速', cardio.fmtRate(type, t.rate)]);
  if (one && cardio.gearText(type, seg)) rows.push(['檔位', cardio.gearText(type, seg)]);
  if (r.stroke) rows.push(['泳姿', r.stroke]);
  if (type.id === 'swim' && seg.pool != null && seg.laps != null) rows.push(['池長、趟數', `${trimNum(seg.pool)} 公尺 × ${seg.laps} 趟`]);
  if (seg.climb != null) rows.push(['爬升高度', `${trimNum(seg.climb)} 公尺`]);
  if (!one) r.segs.forEach((g, i) => rows.push([`第 ${i + 1} 段`, cardio.segText(type, g)]));
  if (r.hr) rows.push(['平均心率', `${r.hr} 下／分`]);
  if (r.kcal) rows.push(['消耗熱量', `${r.kcal} 大卡`]);
  return rows.flatMap(([k, v]) => [el('dt', null, k), el('dd', null, v)]);
}

// ---------- AI 辨識 ----------

function showAIStatus(kind, text, { cancel = false, settings = false } = {}) {
  const box = $('ai-status');
  box.className = `ai-status ${kind}`;
  $('ai-status-text').textContent = text;
  $('btn-ai-cancel').hidden = !cancel;
  $('btn-ai-settings').hidden = !settings;
  box.hidden = false;
}

function hideAIStatus() {
  $('ai-status').hidden = true;
  $('btn-ai-settings').hidden = true;
  $('btn-ai-cancel').hidden = true;
}

function cancelAI() {
  if (state.aiAbort) {
    state.aiAbort.abort();
    state.aiAbort = null;
  }
}

async function runAI() {
  const edit = state.edit;
  if (!edit || !edit.photos.length || state.aiAbort) return;
  if (!state.apiKey) {
    showAIStatus('err', '還沒設定 Claude API 金鑰，設定好才能用 AI 辨識。也可以直接在下面手動填。', { settings: true });
    return;
  }
  const abort = new AbortController();
  state.aiAbort = abort;
  renderPhotoStrip();
  showAIStatus('loading', `AI 正在看 ${edit.photos.length} 張照片…（通常 10～40 秒）`, { cancel: true });
  try {
    const res = await recognize({
      apiKey: state.apiKey,
      imagesBase64: edit.photos.map((p) => bufferToBase64(p.data)),
      equipmentNames: equipmentList().map((e) => e.name),
      preferredUnit: state.unit,
      signal: abort.signal,
    });
    if (state.edit !== edit) return;
    applyAI(res);
  } catch (e) {
    if (state.edit !== edit) return;
    showAIStatus('err', describeError(e), { settings: needsKeyFix(e) });
  } finally {
    if (state.aiAbort === abort) state.aiAbort = null;
    if (state.edit === edit) renderPhotoStrip();
  }
}

function applyAI(res) {
  const edit = state.edit;
  if (res.bodyPart) setBodyPart(res.bodyPart);
  if (res.equipment) {
    fillEquipmentSelect(res.equipment);
  } else if (res.bodyPart) {
    // 只認出部位：選單換成那個部位，原本選的器材不符合就清掉
    const v = $('f-equipment').value;
    fillEquipmentSelect(fitsPart(v, res.bodyPart) ? v : '');
  }
  if (res.weightFound) {
    $('f-weight').value = trimNum(res.weight);
    setSeg('f-unit', res.unit);
  }
  edit.ai = {
    model: res.model,
    equipment: res.equipment,
    bodyPart: res.bodyPart,
    weightFound: res.weightFound,
    weight: res.weight,
    unit: res.unit,
    howRead: res.howRead,
    confidence: res.confidence,
    usage: res.usage,
    costUSD: res.costUSD,
    at: Date.now(),
  };
  edit.dirty = true;
  updateLastTime();
  const lines = [
    `AI 判斷：${res.equipment || '（沒認出器材）'} · ${res.weightFound ? `${trimNum(res.weight)} ${res.unit}` : '（沒看清楚重量）'}`,
    `把握程度：${res.confidence}`,
    res.howRead ? `判斷方式：${res.howRead}` : '',
    res.equipment && !res.equipmentInList ? `「${res.equipment}」不在器材清單裡，儲存後會加進「我新增的器材」。` : '',
    '已幫你填進下面的欄位，請確認後再儲存。',
    `這次大約 US$${res.costUSD.toFixed(3)}（估算）`,
  ];
  showAIStatus('ok', lines.filter(Boolean).join('\n'));
}

// ---------- 單筆內容 ----------

async function openDetail(id) {
  revokeScope('detail');
  const r = await db.getRecord(id);
  if (!r) {
    toast('找不到這筆紀錄');
    return goHome();
  }
  if (state.view === 'history' || state.view === 'machine') state.detailReturn = state.view;
  state.detailId = id;
  const photos = await db.getPhotosOf(id);
  const order = new Map((r.photoIds || []).map((pid, i) => [pid, i]));
  photos.sort((a, b) => (order.get(a.id) ?? 99) - (order.get(b.id) ?? 99));
  const g = $('d-photos');
  g.replaceChildren();
  for (const p of photos) {
    const img = el('img');
    img.alt = '照片';
    img.src = track('detail', bufferToUrl(p.data));
    img.addEventListener('click', () => openViewer(p.data));
    g.append(img);
  }
  $('d-equipment').textContent = r.equipment;
  $('d-meta').textContent = `${r.bodyPart} · ${dayLabel(r.date.slice(0, 10))} ${r.date.slice(11, 16)}`;
  $('d-weight').textContent = mainValue(r);
  $('d-sets').textContent = !isCardio(r) && r.sets ? `${r.sets} 組` : '';
  $('d-sets').hidden = isCardio(r) || !r.sets;
  $('d-cardio').hidden = !isCardio(r);
  $('d-cardio').replaceChildren(...(isCardio(r) ? cardioRows(r) : []));
  $('d-note').textContent = r.note || '';
  $('d-note').hidden = !r.note;
  const ai = r.ai;
  $('d-ai').textContent = ai
    ? `AI 當時判斷：${ai.equipment || '—'}、${ai.weightFound ? `${trimNum(ai.weight)} ${ai.unit}` : '沒看清楚重量'}（把握：${ai.confidence}）${ai.howRead ? `\n${ai.howRead}` : ''}`
    : '';
  $('d-ai').hidden = !ai;
  show('detail', '紀錄內容');
}

async function deleteCurrent() {
  const r = await db.getRecord(state.detailId);
  if (!r) return;
  const n = r.photoIds?.length || 0;
  const ok = await confirmModal(`確定刪除這筆紀錄嗎？\n${r.equipment}　${mainValue(r)}${n ? `（含 ${n} 張照片）` : ''}\n刪除後無法復原。`, '刪除');
  if (!ok) return;
  try {
    await db.deleteRecord(r.id);
    toast('已刪除');
    await leaveDetail();
  } catch {
    toast('刪除失敗，請再試一次');
  }
}

// ---------- 設定 ----------

function maskKey(k) {
  return k.length > 12 ? `${k.slice(0, 7)}…${k.slice(-4)}` : '已設定';
}

function renderKeyStatus() {
  $('key-status').textContent = state.apiKey
    ? `目前金鑰：${maskKey(state.apiKey)}`
    : '還沒設定。到 Claude Console（platform.claude.com）建立 API 金鑰，貼到下面再按「儲存金鑰」。';
}

function setNote(id, text) {
  $(id).textContent = text;
  $(id).hidden = !text;
}

async function openSettings(from) {
  state.settingsReturn = from;
  renderKeyStatus();
  $('s-key').value = '';
  setNote('key-check-result', '');
  setNote('backup-result', '');
  setSeg('s-unit', state.unit);
  renderCustomEquip();
  await renderBackupLast();
  renderStorage();
  $('app-version').textContent = `版本 ${APP_VERSION}　AI 模型 ${AI_MODEL}`;
  show('settings', '設定');
}

function renderCustomEquip() {
  const ul = $('s-custom-equip');
  ul.replaceChildren();
  for (const e of state.custom) {
    const li = el('li');
    const name = el('span', null, `${e.name} `);
    name.append(el('span', 'tag', e.bodyPart));
    const del = el('button', 'btn small danger', '刪除');
    del.type = 'button';
    del.addEventListener('click', async () => {
      if (!(await confirmModal(`從清單刪除「${e.name}」？\n已經存的紀錄不受影響。`, '刪除'))) return;
      state.custom = state.custom.filter((x) => x.name !== e.name);
      await db.setSetting('customEquipment', state.custom);
      renderCustomEquip();
    });
    li.append(name, del);
    ul.append(li);
  }
  $('s-custom-empty').hidden = state.custom.length > 0;
}

async function renderBackupLast() {
  const last = await db.getSetting('lastBackupAt', null);
  $('backup-last').textContent = last ? `上次匯出：${localStamp(new Date(last)).replace('T', ' ')}` : '還沒匯出過備份。';
}

async function renderStorage() {
  const box = $('storage-info');
  try {
    const parts = [];
    if (navigator.storage?.estimate) {
      const { usage = 0 } = await navigator.storage.estimate();
      parts.push(`目前大約用了 ${(usage / 1048576).toFixed(1)} MB。`);
    }
    if (navigator.storage?.persisted) {
      parts.push((await navigator.storage.persisted()) ? '已設為持久保存（系統空間不足時比較不會被清掉）。' : '尚未取得持久保存，請定期匯出備份。');
    }
    box.textContent = parts.join('') || '這個瀏覽器不提供空間資訊。';
  } catch {
    box.textContent = '讀不到空間資訊。';
  }
}

async function saveKey() {
  const v = $('s-key').value.trim();
  if (!v) return setNote('key-check-result', '請先貼上金鑰。');
  if (!v.startsWith('sk-ant-')) return setNote('key-check-result', '看起來不是 Claude API 金鑰（應該以 sk-ant- 開頭），沒有儲存。');
  await db.setSetting('apiKey', v);
  state.apiKey = v;
  $('s-key').value = '';
  renderKeyStatus();
  setNote('key-check-result', '金鑰已儲存。可以按「檢查金鑰」確認能不能用（不收費）。');
}

async function testKey() {
  const k = $('s-key').value.trim() || state.apiKey;
  if (!k) return setNote('key-check-result', '還沒有金鑰可以檢查。');
  setNote('key-check-result', '檢查中…');
  try {
    await checkKey(k);
    setNote('key-check-result', '金鑰可以用 ✓');
  } catch (e) {
    setNote('key-check-result', describeError(e));
  }
}

async function clearKey() {
  if (!state.apiKey) return setNote('key-check-result', '目前沒有金鑰。');
  if (!(await confirmModal('清除這支手機上的 API 金鑰？', '清除'))) return;
  await db.deleteSetting('apiKey');
  state.apiKey = '';
  renderKeyStatus();
  setNote('key-check-result', '已清除。');
}

async function exportBackup() {
  const btn = $('btn-export');
  btn.disabled = true;
  setNote('backup-result', '產生備份檔中…');
  try {
    const { name, blob, count, photoCount } = await buildBackupFile();
    const file = new File([blob], name, { type: 'application/json' });
    let shared = false;
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try {
        await navigator.share({ files: [file], title: name });
        shared = true;
      } catch (e) {
        if (e?.name === 'AbortError') {
          setNote('backup-result', '已取消匯出。');
          return;
        }
      }
    }
    if (!shared) {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      document.body.append(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    }
    await db.setSetting('lastBackupAt', Date.now());
    await renderBackupLast();
    setNote('backup-result', `已匯出 ${count} 筆紀錄、${photoCount} 張照片（${(blob.size / 1048576).toFixed(1)} MB）。請確認檔案有存到「檔案」或雲端硬碟。`);
  } catch {
    setNote('backup-result', '匯出失敗，請再試一次。');
  } finally {
    btn.disabled = false;
  }
}

async function importBackup(file) {
  if (!file) return;
  const ok = await confirmModal(`要匯入「${file.name}」嗎？\n備份檔裡的紀錄會加進來；同一筆紀錄以備份檔為準，其他現有紀錄保留。`, '匯入');
  if (!ok) return;
  setNote('backup-result', '匯入中…');
  try {
    const { count, photoCount } = await importBackupFile(file);
    state.unit = await db.getSetting('unit', state.unit);
    state.custom = await db.getSetting('customEquipment', state.custom);
    setSeg('s-unit', state.unit);
    renderCustomEquip();
    renderStorage();
    setNote('backup-result', `匯入完成：${count} 筆紀錄、${photoCount} 張照片。`);
  } catch (e) {
    setNote('backup-result', e?.name === 'QuotaExceededError' ? '手機空間不夠，沒有匯入（現有資料沒變）。' : (e?.message || '匯入失敗（現有資料沒變）。'));
  }
}

// ---------- 啟動 ----------

function bindEvents() {
  $('btn-new').addEventListener('click', () => openForm());
  $('btn-new-cardio').addEventListener('click', () => openCardioForm());
  $('btn-history').addEventListener('click', () => goHistory());
  $('btn-settings').addEventListener('click', () => openSettings('home'));
  $('btn-go-backup').addEventListener('click', () => openSettings('home'));
  $('btn-back').addEventListener('click', () => {
    if (FORM_VIEWS.includes(state.view)) return cancelForm();
    if (state.view === 'settings' && state.settingsReturn === 'form' && state.edit) return backToForm();
    if (state.view === 'detail') return leaveDetail();
    if (state.view === 'machine') return goHistory(state.histTab, true);
    return goHome();
  });

  // 過往紀錄
  for (const b of $('hist-tabs').querySelectorAll('button')) {
    b.addEventListener('click', () => { renderHistory(b.dataset.tab); window.scrollTo(0, 0); });
  }
  for (const b of $('hist-kind').querySelectorAll('button')) {
    b.addEventListener('click', () => { state.histKind = b.dataset.kind; renderMachineList(); });
  }
  $('cal-prev').addEventListener('click', () => moveMonth(-1));
  $('cal-next').addEventListener('click', () => moveMonth(1));
  window.addEventListener('resize', () => { // 手機轉方向：折線圖照新的寬度重畫
    if (state.view === 'machine') renderMachineChart(state.records.filter((r) => recordKey(r) === state.machine));
  });

  // 表單
  $('view-form').addEventListener('input', markDirty);
  $('in-camera').addEventListener('change', (e) => { addFiles(e.target.files); e.target.value = ''; });
  $('in-album').addEventListener('change', (e) => { addFiles(e.target.files); e.target.value = ''; });
  $('btn-ai').addEventListener('click', runAI);
  $('btn-ai-cancel').addEventListener('click', cancelAI);
  $('btn-ai-settings').addEventListener('click', () => openSettings('form'));
  $('btn-guide-video').addEventListener('click', playGuideVideo);
  $('btn-guide-pause').addEventListener('click', () => setAnimPaused(!anim.paused));
  $('btn-guide-mistakes').addEventListener('click', () => showMistakes($('guide-mistakes').hidden));
  reduceMotion.addEventListener('change', () => { if (!$('guide-anim').hidden) setAnimPaused(reduceMotion.matches); });
  $('btn-equip-pick').addEventListener('click', openEquipSheet);
  $('btn-equip-close').addEventListener('click', closeEquipSheet);
  $('equip-list').addEventListener('click', (ev) => {
    const b = ev.target.closest('.eq-row');
    if (b) pickEquip(b.dataset.value);
  });
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && !$('equip-sheet').hidden) closeEquipSheet();
  });
  $('f-equipment').addEventListener('change', () => {
    markDirty();
    const v = $('f-equipment').value;
    if (v === NEW_EQUIP) {
      $('new-equip-row').hidden = false;
      $('f-new-equipment').value = '';
      $('f-new-equipment').focus();
      $('last-time').hidden = true;
      renderGuide();
      return;
    }
    $('new-equip-row').hidden = true;
    const e = findEquipment(equipmentList(), v);
    if (e && e.bodyPart !== currentBodyPart()) {
      // 在「全部」直接挑器材：部位自動帶好，選單也跟著只列這個部位
      setBodyPart(e.bodyPart);
      fillEquipmentSelect(v);
    }
    updateLastTime();
  });
  $('btn-add-equip').addEventListener('click', async () => {
    try {
      const name = await addCustomEquipment($('f-new-equipment').value, currentBodyPart() || '其他');
      const e = findEquipment(equipmentList(), name);
      if (e) setBodyPart(e.bodyPart);
      fillEquipmentSelect(name);
      updateLastTime();
    } catch (e) {
      toast(e.message);
    }
  });
  // 最前面的「全部」＝不篩選（部位存 ''，存檔時用器材本身的部位）
  for (const part of ['', ...BODY_PARTS]) {
    const b = el('button', null, part || '全部');
    b.type = 'button';
    b.dataset.part = part;
    b.setAttribute('role', 'radio');
    b.addEventListener('click', () => choosePart(part));
    $('f-bodypart').append(b);
    // 器材清單上方也放一排同樣的部位按鈕（點了跟表單上的一樣，清單跟著換）
    const c = el('button', null, part || '全部');
    c.type = 'button';
    c.dataset.part = part;
    c.setAttribute('role', 'radio');
    c.addEventListener('click', () => { choosePart(part); renderEquipSheet(); });
    $('equip-parts').append(c);
  }
  for (const b of $('f-unit').querySelectorAll('button')) {
    b.addEventListener('click', () => { setSeg('f-unit', b.dataset.unit); markDirty(); });
  }
  $('sets-minus').addEventListener('click', () => {
    const v = parseInt($('f-sets').value, 10) || 1;
    $('f-sets').value = Math.max(1, v - 1);
    markDirty();
  });
  $('sets-plus').addEventListener('click', () => {
    const v = parseInt($('f-sets').value, 10) || 0;
    $('f-sets').value = Math.min(99, v + 1);
    markDirty();
  });
  $('btn-cancel').addEventListener('click', cancelForm);
  $('btn-save').addEventListener('click', save);

  // 有氧表單
  $('view-cardio').addEventListener('input', markDirty);
  $('c-segs').addEventListener('input', updateCardioTotal);
  $('c-name').addEventListener('input', () => { renderCardioNames(); updateCardioLast(); });
  $('btn-add-seg').addEventListener('click', () => {
    markDirty();
    renderSegs([...readSegInputs(), {}]);
    $('c-segs').lastElementChild.querySelector('input').focus();
  });
  $('c-in-camera').addEventListener('change', (e) => { addFiles(e.target.files); e.target.value = ''; });
  $('c-in-album').addEventListener('change', (e) => { addFiles(e.target.files); e.target.value = ''; });
  $('btn-c-cancel').addEventListener('click', cancelForm);
  $('btn-c-save').addEventListener('click', saveCardio);

  // 單筆
  $('btn-edit').addEventListener('click', async () => {
    const r = await db.getRecord(state.detailId);
    return isCardio(r) ? openCardioForm(r.id) : openForm(state.detailId);
  });
  $('btn-delete').addEventListener('click', deleteCurrent);

  // 設定
  $('btn-key-save').addEventListener('click', saveKey);
  $('btn-key-check').addEventListener('click', testKey);
  $('btn-key-clear').addEventListener('click', clearKey);
  for (const b of $('s-unit').querySelectorAll('button')) {
    b.addEventListener('click', async () => {
      state.unit = b.dataset.unit === 'lb' ? 'lb' : 'kg';
      setSeg('s-unit', state.unit);
      await db.setSetting('unit', state.unit);
    });
  }
  $('btn-export').addEventListener('click', exportBackup);
  $('in-import').addEventListener('change', (e) => { const f = e.target.files?.[0]; e.target.value = ''; importBackup(f); });

  // 看大圖
  $('viewer-close').addEventListener('click', closeViewer);
  $('viewer').addEventListener('click', (e) => { if (e.target === $('viewer')) closeViewer(); });
}

let userWantsUpdate = false;

async function registerSW() {
  if (!('serviceWorker' in navigator)) return;
  try {
    const reg = await navigator.serviceWorker.register('sw.js');
    const offer = () => {
      if (!navigator.serviceWorker.controller) return;
      $('update-banner').hidden = false;
    };
    if (reg.waiting) offer();
    reg.addEventListener('updatefound', () => {
      const w = reg.installing;
      w?.addEventListener('statechange', () => { if (w.state === 'installed') offer(); });
    });
    $('btn-update').addEventListener('click', () => {
      if (state.edit?.dirty) return toast('請先儲存或取消目前的紀錄，再更新');
      userWantsUpdate = true;
      reg.waiting?.postMessage('skipWaiting');
    });
    navigator.serviceWorker.addEventListener('controllerchange', () => {
      if (userWantsUpdate) location.reload();
    });
  } catch {
    /* 沒有離線功能也能用 */
  }
}

async function requestPersist() {
  try {
    if (navigator.storage?.persist && !(await navigator.storage.persisted())) await navigator.storage.persist();
  } catch {
    /* 不支援就算了 */
  }
}

async function init() {
  try {
    await db.openDB();
    state.unit = (await db.getSetting('unit', 'kg')) === 'lb' ? 'lb' : 'kg';
    state.apiKey = await db.getSetting('apiKey', '');
    const custom = await db.getSetting('customEquipment', []);
    state.custom = Array.isArray(custom) ? custom : [];
  } catch (e) {
    $('boot-msg').textContent = `資料庫打不開（${e?.message || '未知原因'}）。如果是在「私密瀏覽」模式，請改用一般模式。`;
    return;
  }
  bindEvents();
  $('install-hint').hidden = !(isIOS() && !isStandalone());
  $('boot-msg').hidden = true;
  await goHome();
  requestPersist();
  registerSW();
  window.__fitnessReady = true; // 自動測試用的「啟動完成」記號
}

init();
