// 照片處理：縮小成 JPEG（省手機空間，也讓 AI 的費用固定），另做清單用的小縮圖。

export const FULL_MAX_SIDE = 1600;
export const THUMB_MAX_SIDE = 400;

function loadImage(blob) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.onload = () => resolve({ img, url });
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('這張照片的格式讀不了，請換一張或改用「拍照」'));
    };
    img.src = url;
  });
}

function draw(img, maxSide, quality) {
  const w0 = img.naturalWidth;
  const h0 = img.naturalHeight;
  if (!w0 || !h0) throw new Error('照片是空的');
  const scale = Math.min(1, maxSide / Math.max(w0, h0));
  const w = Math.max(1, Math.round(w0 * scale));
  const h = Math.max(1, Math.round(h0 * scale));
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  // 瀏覽器載入 <img> 時已經依照片的 EXIF 方向轉正，直接畫就好
  canvas.getContext('2d').drawImage(img, 0, 0, w, h);
  return new Promise((resolve, reject) => {
    canvas.toBlob(
      (b) => (b ? resolve({ blob: b, w, h }) : reject(new Error('照片轉換失敗（可能是手機記憶體不足）'))),
      'image/jpeg',
      quality,
    );
  });
}

/** 檔案 → { data:ArrayBuffer, thumb:ArrayBuffer, w, h } */
export async function preparePhoto(file) {
  if (!file || !(file.type || '').startsWith('image/')) {
    // iPhone 有時 type 是空字串；交給瀏覽器試著讀
    if (file && file.type) throw new Error('只能選照片');
  }
  const { img, url } = await loadImage(file);
  try {
    const full = await draw(img, FULL_MAX_SIDE, 0.85);
    const thumb = await draw(img, THUMB_MAX_SIDE, 0.75);
    return {
      data: await full.blob.arrayBuffer(),
      thumb: await thumb.blob.arrayBuffer(),
      w: full.w,
      h: full.h,
    };
  } finally {
    URL.revokeObjectURL(url);
  }
}

export function bufferToUrl(buf, type = 'image/jpeg') {
  return URL.createObjectURL(new Blob([buf], { type }));
}

/** ArrayBuffer → base64（分段轉，避免大照片撐爆堆疊） */
export function bufferToBase64(buf) {
  const bytes = new Uint8Array(buf);
  let bin = '';
  const step = 0x8000;
  for (let i = 0; i < bytes.length; i += step) {
    bin += String.fromCharCode.apply(null, bytes.subarray(i, i + step));
  }
  return btoa(bin);
}

export function base64ToBuffer(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}
