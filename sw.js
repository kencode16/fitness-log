// 離線用的 Service Worker：把 App 本身的檔案存起來，健身房沒網路也能打開、也能記錄。
// 改版時把 VERSION 改掉（要跟 js/app.js 的 APP_VERSION 一樣），手機打開 App 會出現「有新版本」。
// 只處理這個 App 自己的檔案；送到 api.anthropic.com 的 AI 請求不經過這裡的快取。

const VERSION = '1.4.0';
const CACHE = `fitness-log-${VERSION}`;
const ASSETS = [
  './',
  'index.html',
  'manifest.webmanifest',
  'css/style.css',
  'js/app.js',
  'js/db.js',
  'js/image.js',
  'js/ai.js',
  'js/backup.js',
  'js/equipment.js',
  'js/guides.js',
  // 器材示意圖（js/guides.js 的動作類型，一種一張）
  'illus/ab_crunch.svg',
  'illus/abductor.svg',
  'illus/adductor.svg',
  'illus/assist_pullup.svg',
  'illus/back_ext.svg',
  'illus/bench_press.svg',
  'illus/biceps_curl.svg',
  'illus/calf.svg',
  'illus/chest_press.svg',
  'illus/decline_press.svg',
  'illus/glute_kickback.svg',
  'illus/hip_thrust.svg',
  'illus/incline_press.svg',
  'illus/lat_pulldown.svg',
  'illus/lateral_raise.svg',
  'illus/leg_ext.svg',
  'illus/leg_press.svg',
  'illus/pec_fly.svg',
  'illus/prone_leg_curl.svg',
  'illus/pullover.svg',
  'illus/rear_delt.svg',
  'illus/rotary_torso.svg',
  'illus/seated_dip.svg',
  'illus/seated_leg_curl.svg',
  'illus/seated_row.svg',
  'illus/shoulder_press.svg',
  'illus/shrug.svg',
  'illus/squat_machine.svg',
  'illus/tbar_row.svg',
  'illus/triceps_ext.svg',
  // 動畫示意圖（tools/make_anim.py 產生；<動作>-1、-2 是常見錯誤的錯誤示範，找不到來源的那個沒有）
  'illus/anim/ab_crunch.svg',
  'illus/anim/ab_crunch-1.svg',
  'illus/anim/ab_crunch-2.svg',
  'illus/anim/abductor.svg',
  'illus/anim/abductor-2.svg',
  'illus/anim/adductor.svg',
  'illus/anim/adductor-2.svg',
  'illus/anim/assist_pullup.svg',
  'illus/anim/assist_pullup-1.svg',
  'illus/anim/assist_pullup-2.svg',
  'illus/anim/back_ext.svg',
  'illus/anim/back_ext-1.svg',
  'illus/anim/back_ext-2.svg',
  'illus/anim/bench_press.svg',
  'illus/anim/bench_press-1.svg',
  'illus/anim/bench_press-2.svg',
  'illus/anim/biceps_curl.svg',
  'illus/anim/biceps_curl-1.svg',
  'illus/anim/biceps_curl-2.svg',
  'illus/anim/calf.svg',
  'illus/anim/calf-2.svg',
  'illus/anim/chest_press.svg',
  'illus/anim/chest_press-1.svg',
  'illus/anim/chest_press-2.svg',
  'illus/anim/decline_press.svg',
  'illus/anim/decline_press-1.svg',
  'illus/anim/decline_press-2.svg',
  'illus/anim/glute_kickback.svg',
  'illus/anim/glute_kickback-1.svg',
  'illus/anim/glute_kickback-2.svg',
  'illus/anim/hip_thrust.svg',
  'illus/anim/hip_thrust-2.svg',
  'illus/anim/incline_press.svg',
  'illus/anim/incline_press-1.svg',
  'illus/anim/incline_press-2.svg',
  'illus/anim/lat_pulldown.svg',
  'illus/anim/lat_pulldown-1.svg',
  'illus/anim/lat_pulldown-2.svg',
  'illus/anim/lateral_raise.svg',
  'illus/anim/lateral_raise-1.svg',
  'illus/anim/lateral_raise-2.svg',
  'illus/anim/leg_ext.svg',
  'illus/anim/leg_ext-1.svg',
  'illus/anim/leg_ext-2.svg',
  'illus/anim/leg_press.svg',
  'illus/anim/leg_press-1.svg',
  'illus/anim/leg_press-2.svg',
  'illus/anim/pec_fly.svg',
  'illus/anim/pec_fly-1.svg',
  'illus/anim/pec_fly-2.svg',
  'illus/anim/prone_leg_curl.svg',
  'illus/anim/prone_leg_curl-1.svg',
  'illus/anim/prone_leg_curl-2.svg',
  'illus/anim/pullover.svg',
  'illus/anim/pullover-2.svg',
  'illus/anim/rear_delt.svg',
  'illus/anim/rear_delt-1.svg',
  'illus/anim/rear_delt-2.svg',
  'illus/anim/rotary_torso.svg',
  'illus/anim/rotary_torso-1.svg',
  'illus/anim/rotary_torso-2.svg',
  'illus/anim/seated_dip.svg',
  'illus/anim/seated_dip-1.svg',
  'illus/anim/seated_dip-2.svg',
  'illus/anim/seated_leg_curl.svg',
  'illus/anim/seated_leg_curl-1.svg',
  'illus/anim/seated_leg_curl-2.svg',
  'illus/anim/seated_row.svg',
  'illus/anim/seated_row-1.svg',
  'illus/anim/seated_row-2.svg',
  'illus/anim/shoulder_press.svg',
  'illus/anim/shoulder_press-1.svg',
  'illus/anim/shoulder_press-2.svg',
  'illus/anim/shrug.svg',
  'illus/anim/shrug-1.svg',
  'illus/anim/shrug-2.svg',
  'illus/anim/squat_machine.svg',
  'illus/anim/squat_machine-1.svg',
  'illus/anim/squat_machine-2.svg',
  'illus/anim/tbar_row.svg',
  'illus/anim/tbar_row-1.svg',
  'illus/anim/tbar_row-2.svg',
  'illus/anim/triceps_ext.svg',
  'illus/anim/triceps_ext-1.svg',
  'illus/anim/triceps_ext-2.svg',
  'vendor/anthropic-sdk.mjs',
  'icons/icon-180.png',
  'icons/icon-192.png',
  'icons/icon-512.png',
];

self.addEventListener('install', (event) => {
  // cache: 'reload' 確保拿到伺服器上的新檔，不是瀏覽器暫存的舊檔
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS.map((u) => new Request(u, { cache: 'reload' })))));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => k.startsWith('fitness-log-') && k !== CACHE).map((k) => caches.delete(k)),
    )),
  );
});

self.addEventListener('message', (event) => {
  if (event.data === 'skipWaiting') self.skipWaiting();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith(
    caches.open(CACHE)
      .then((c) => c.match(req, { ignoreSearch: true }))
      .then((hit) => hit || fetch(req)),
  );
});
