// 手機本機資料庫（IndexedDB）。所有寫入都在單一交易裡完成：全部成功或全部取消，不會留下寫一半的資料。
//
// 資料表：
//   records  紀錄  { id, date('YYYY-MM-DDTHH:mm'), equipment, bodyPart, weight, unit('kg'|'lb'), sets|null, note, photoIds[], ai|null, createdAt, updatedAt }
//            有氧紀錄（v1.7.0）也放這裡：kind:'cardio'，沒有 weight／unit／sets，改放 activity、segs…（格式見 js/cardio.js）；重訓紀錄沒有 kind
//   photos   照片  { id, recordId, type:'image/jpeg', data:ArrayBuffer(長邊約 1600px), thumb:ArrayBuffer(長邊約 400px), w, h, createdAt }
//   settings 設定  { key, value }   ← API 金鑰也在這裡，但匯出備份時一定排除

const DB_NAME = 'fitness-log'; // 同一個網域（kencode16.github.io）底下其他網頁不會用到這個名字
const DB_VERSION = 1;
const SECRET_KEYS = new Set(['apiKey']);

let dbPromise = null;

export function openDB() {
  if (!dbPromise) {
    dbPromise = new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains('records')) {
          db.createObjectStore('records', { keyPath: 'id' }).createIndex('date', 'date');
        }
        if (!db.objectStoreNames.contains('photos')) {
          db.createObjectStore('photos', { keyPath: 'id' }).createIndex('recordId', 'recordId');
        }
        if (!db.objectStoreNames.contains('settings')) {
          db.createObjectStore('settings', { keyPath: 'key' });
        }
      };
      req.onsuccess = () => {
        const db = req.result;
        db.onversionchange = () => db.close();
        resolve(db);
      };
      req.onerror = () => reject(req.error);
      req.onblocked = () => reject(new Error('資料庫被其他分頁占用，請關掉其他分頁再試一次'));
    });
    dbPromise.catch(() => { dbPromise = null; });
  }
  return dbPromise;
}

function done(tx) {
  return new Promise((resolve, reject) => {
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
    tx.onabort = () => reject(tx.error || new Error('寫入已取消'));
  });
}

function result(req) {
  return new Promise((resolve, reject) => {
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export function newId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const b = crypto.getRandomValues(new Uint8Array(16));
  return [...b].map((x) => x.toString(16).padStart(2, '0')).join('');
}

// ---------- 紀錄 ----------

export async function listRecords() {
  const db = await openDB();
  const all = await result(db.transaction('records').objectStore('records').getAll());
  return all.sort((a, b) => (b.date || '').localeCompare(a.date || '') || (b.createdAt || 0) - (a.createdAt || 0));
}

export async function getRecord(id) {
  const db = await openDB();
  return (await result(db.transaction('records').objectStore('records').get(id))) || null;
}

/** 存一筆紀錄，同時新增照片、刪掉移除的照片（同一個交易）。 */
export async function saveRecord(record, newPhotos = [], removedPhotoIds = []) {
  const db = await openDB();
  const tx = db.transaction(['records', 'photos'], 'readwrite');
  const photos = tx.objectStore('photos');
  for (const id of removedPhotoIds) photos.delete(id);
  for (const p of newPhotos) photos.put(p);
  tx.objectStore('records').put(record);
  await done(tx);
}

/** 刪一筆紀錄和它的所有照片（同一個交易）。 */
export async function deleteRecord(id) {
  const db = await openDB();
  const tx = db.transaction(['records', 'photos'], 'readwrite');
  const photos = tx.objectStore('photos');
  const keysReq = photos.index('recordId').getAllKeys(id);
  keysReq.onsuccess = () => {
    for (const key of keysReq.result) photos.delete(key);
    tx.objectStore('records').delete(id);
  };
  await done(tx);
}

// ---------- 照片 ----------

export async function getPhoto(id) {
  const db = await openDB();
  return (await result(db.transaction('photos').objectStore('photos').get(id))) || null;
}

export async function getPhotosOf(recordId) {
  const db = await openDB();
  return result(db.transaction('photos').objectStore('photos').index('recordId').getAll(recordId));
}

// ---------- 設定 ----------

export async function getSetting(key, fallback = null) {
  const db = await openDB();
  const row = await result(db.transaction('settings').objectStore('settings').get(key));
  return row ? row.value : fallback;
}

export async function setSetting(key, value) {
  const db = await openDB();
  const tx = db.transaction('settings', 'readwrite');
  tx.objectStore('settings').put({ key, value });
  await done(tx);
}

export async function deleteSetting(key) {
  const db = await openDB();
  const tx = db.transaction('settings', 'readwrite');
  tx.objectStore('settings').delete(key);
  await done(tx);
}

// ---------- 備份 ----------

/** 讀出全部資料（設定會排除 API 金鑰）。 */
export async function readAllForBackup() {
  const db = await openDB();
  const tx = db.transaction(['records', 'photos', 'settings']);
  const [records, photos, settings] = await Promise.all([
    result(tx.objectStore('records').getAll()),
    result(tx.objectStore('photos').getAll()),
    result(tx.objectStore('settings').getAll()),
  ]);
  return { records, photos, settings: settings.filter((s) => !SECRET_KEYS.has(s.key)) };
}

/** 把備份資料寫回（同 id 以備份檔為準）。全部在一個交易裡，失敗就整批取消。 */
export async function writeAllFromBackup({ records, photos, settings }) {
  const db = await openDB();
  const tx = db.transaction(['records', 'photos', 'settings'], 'readwrite');
  const rs = tx.objectStore('records');
  const ps = tx.objectStore('photos');
  const ss = tx.objectStore('settings');
  for (const p of photos) ps.put(p);
  for (const r of records) rs.put(r);
  for (const s of settings) {
    if (!SECRET_KEYS.has(s.key)) ss.put(s);
  }
  await done(tx);
}
