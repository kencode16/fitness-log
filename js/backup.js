// 備份檔：一個 JSON 檔，裡面有全部紀錄和照片（照片轉成 base64 文字）。API 金鑰不會放進去。

import { readAllForBackup, writeAllFromBackup } from './db.js';
import { bufferToBase64, base64ToBuffer } from './image.js';
import { BODY_PARTS } from './equipment.js';
import { isCardio, cleanCardio } from './cardio.js';

const FORMAT = 'fitness-log-backup';
// 1＝只有重訓；2＝裡面有有氧紀錄（v1.7.0）。只有重訓時照舊寫 1，舊版 App 還能匯入；
// 有有氧時寫 2，舊版 App 會提示「請更新 App」，不會匯入到一半才出錯。
const FORMAT_VERSIONS = [1, 2];

export async function buildBackupFile() {
  const { records, photos, settings } = await readAllForBackup();
  const payload = {
    format: FORMAT,
    version: records.some(isCardio) ? 2 : 1,
    exportedAt: new Date().toISOString(),
    records,
    photos: photos.map((p) => ({ ...p, data: bufferToBase64(p.data), thumb: bufferToBase64(p.thumb) })),
    settings,
  };
  const stamp = new Date().toISOString().slice(0, 10);
  const name = `健身紀錄備份_${stamp}.json`;
  const blob = new Blob([JSON.stringify(payload)], { type: 'application/json' });
  return { name, blob, count: records.length, photoCount: photos.length };
}

/** 先完整檢查，全部沒問題才寫入（一個交易）；有任何一筆不對就整批不匯入。 */
export async function importBackupFile(file) {
  let data;
  try {
    data = JSON.parse(await file.text());
  } catch {
    throw new Error('這不是備份檔（讀不出內容）。');
  }
  if (!data || data.format !== FORMAT) throw new Error('這不是健身紀錄的備份檔。');
  if (!FORMAT_VERSIONS.includes(data.version)) throw new Error(`備份檔版本（${data.version}）跟 App 不合，請更新 App 後再試。`);
  if (!Array.isArray(data.records) || !Array.isArray(data.photos) || !Array.isArray(data.settings)) {
    throw new Error('備份檔內容不完整。');
  }

  const records = data.records.map((r, i) => checkRecord(r, i));
  const photos = data.photos.map((p, i) => checkPhoto(p, i));
  const settings = data.settings
    .filter((s) => s && typeof s.key === 'string' && s.key !== 'apiKey')
    .map((s) => ({ key: s.key, value: s.value }));

  await writeAllFromBackup({ records, photos, settings });
  return { count: records.length, photoCount: photos.length };
}

function bad(what, i) {
  throw new Error(`備份檔第 ${i + 1} 筆${what}格式不對，整批沒有匯入。`);
}

function checkRecord(r, i) {
  if (isCardio(r)) return cleanCardio(r) || bad('紀錄', i);
  if (!r || typeof r.id !== 'string' || typeof r.equipment !== 'string' || typeof r.date !== 'string') bad('紀錄', i);
  const weight = Number(r.weight);
  if (!Number.isFinite(weight) || weight <= 0) bad('紀錄', i);
  return {
    id: r.id,
    date: r.date,
    equipment: r.equipment.slice(0, 30),
    bodyPart: BODY_PARTS.includes(r.bodyPart) ? r.bodyPart : '其他',
    weight,
    unit: r.unit === 'lb' ? 'lb' : 'kg',
    sets: Number.isInteger(r.sets) ? r.sets : null,
    note: typeof r.note === 'string' ? r.note.slice(0, 500) : '',
    photoIds: Array.isArray(r.photoIds) ? r.photoIds.filter((x) => typeof x === 'string') : [],
    ai: r.ai && typeof r.ai === 'object' ? r.ai : null,
    createdAt: Number(r.createdAt) || Date.now(),
    updatedAt: Number(r.updatedAt) || Date.now(),
  };
}

function checkPhoto(p, i) {
  if (!p || typeof p.id !== 'string' || typeof p.recordId !== 'string' || typeof p.data !== 'string' || typeof p.thumb !== 'string') {
    bad('照片', i);
  }
  let data;
  let thumb;
  try {
    data = base64ToBuffer(p.data);
    thumb = base64ToBuffer(p.thumb);
  } catch {
    bad('照片', i);
  }
  return {
    id: p.id,
    recordId: p.recordId,
    type: 'image/jpeg',
    data,
    thumb,
    w: Number(p.w) || 0,
    h: Number(p.h) || 0,
    createdAt: Number(p.createdAt) || Date.now(),
  };
}
