#!/usr/bin/env python3
"""把動畫示意圖（illus/anim/*.svg）在幾個時間點的畫面排成一張對照圖，用來檢查動作對不對。

用法（在專案根目錄）：
    python3 -I tests/anim_frames.py --port 9472 --out tests/output/anim_frames.png seated_row seated_row-1
    python3 -I tests/anim_frames.py --port 9472 --out tests/output/anim_frames.png      # 不給名稱＝全部
    （--times 0,1,2,2.5,4,5.5 可以改時間點，單位秒）

每一格是同一張 SVG 暫停在不同秒數（SVG 的 pauseAnimations／setCurrentTime）。
會自己開只聽 127.0.0.1 的小伺服器、用 headless Chrome 截圖、截完自己關。
好幾個人（子代理）同時跑時，整台電腦同時最多開 2 個 Chrome（環境變數 CHROME_SLOTS 可改），
其他的會排隊等，因為筆電只有 8 GB 記憶體。
"""
import argparse
import fcntl
import functools
import html
import http.server
import json
import os
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from cdp_util import Page  # noqa: E402


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128  # 預設 5 個太少，Chrome 同時抓很多檔會被拒


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--times", default="0,1,2,2.5,4,5.5")
ap.add_argument("--col", type=int, default=200, help="每格寬度（px）")
ap.add_argument("names", nargs="*")
a = ap.parse_args()

anim_dir = os.path.join(ROOT, "illus", "anim")
names = a.names or sorted(f[:-4] for f in os.listdir(anim_dir) if f.endswith(".svg"))
missing = [n for n in names if not os.path.exists(os.path.join(anim_dir, f"{n}.svg"))]
if missing:
    raise SystemExit(f"找不到：{missing}")
times = [float(x) for x in a.times.split(",")]

rows = "\n".join(
    f'<div class="r"><div class="n">{html.escape(n)}</div><div class="g">'
    + "".join(f'<div class="c" data-src="/illus/anim/{html.escape(n)}.svg" data-t="{t}"><div class="t">{t:g} 秒</div></div>'
              for t in times)
    + "</div></div>" for n in names)
script = """
(async () => {
  const cache = {};
  for (const c of document.querySelectorAll('.c')) {
    const src = c.dataset.src;
    cache[src] = cache[src] || await (await fetch(src)).text();
    const doc = new DOMParser().parseFromString(cache[src], 'image/svg+xml');
    const svg = document.importNode(doc.documentElement, true);
    c.appendChild(svg);
    svg.pauseAnimations();
    svg.setCurrentTime(parseFloat(c.dataset.t));
  }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  window.__ready = true;
})();
"""
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="icon" href="data:,">
<style>html{{background:#14161a}} body{{margin:0;background:#14161a;color:#9aa3ae;font:12px -apple-system,sans-serif;padding:6px}}
.r{{margin:0 0 6px}} .n{{margin:2px 4px;font-size:13px}} .g{{display:flex;gap:4px}}
.c{{background:#181b20;border-radius:8px;width:{a.col}px;padding:2px}} .t{{margin:0 4px}} svg{{display:block;width:100%;height:auto}}</style>
</head><body>{rows}<script>{script}</script></body></html>"""
os.makedirs(os.path.join(ROOT, "tests", "output"), exist_ok=True)
sheet = os.path.join(ROOT, "tests", "output", f"_frames_{a.port}.html")
with open(sheet, "w", encoding="utf-8") as f:
    f.write(page)

srv = Server(("127.0.0.1", a.port), functools.partial(QuietHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
width = 12 + len(times) * (a.col + 8)
height = 12 + len(names) * int(a.col * 0.625 + 44)


def take_slot():
    """排隊拿 Chrome 名額（用檔案鎖，程式結束時自動放掉）。"""
    n = max(1, int(os.environ.get("CHROME_SLOTS", "2")))
    while True:
        for i in range(n):
            f = open(os.path.join(tempfile.gettempdir(), f"fitness-anim-chrome-slot-{i}.lock"), "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except OSError:
                f.close()
        time.sleep(1.5)


slot = take_slot()
pg = Page(width, height, mobile=False, dpr=1.5)
try:
    pg.open(f"http://127.0.0.1:{a.port}/tests/output/_frames_{a.port}.html")
    pg.wait_for("window.__ready === true", 20)
    # 先量實際頁面高度再截（用估的高度，列一多最底下會被切掉）
    real_h = int(pg.js("Math.ceil(document.documentElement.scrollHeight)"))
    pg.cmd("Emulation.setDeviceMetricsOverride", width=width, height=real_h, deviceScaleFactor=1.5, mobile=False)
    pg.js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))")
    pg.shot(a.out)
    if pg.errors:
        print("錯誤：", json.dumps(pg.errors[:5], ensure_ascii=False))
    print("已存：", a.out)
finally:
    pg.close()
    srv.shutdown()
    os.remove(sheet)
    slot.close()
