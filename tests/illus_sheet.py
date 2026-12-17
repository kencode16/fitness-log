#!/usr/bin/env python3
"""把 illus/ 底下的示意圖排成一張預覽圖（深色背景、iPhone 寬度），用來檢查畫得對不對。

用法（在專案根目錄）：
    python3 -I tests/illus_sheet.py --port 9471 --out tests/output/illus_a.png leg_press glute_kickback
    python3 -I tests/illus_sheet.py --port 9471 --out tests/output/illus_all.png      # 不給名稱＝全部

會自己開只聽 127.0.0.1 的小伺服器、用 headless Chrome 截圖、截完自己關。一次只開一個 Chrome。
"""
import argparse
import functools
import html
import http.server
import os
import sys
import threading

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
ap.add_argument("names", nargs="*")
a = ap.parse_args()

names = a.names or sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, "illus")) if f.endswith(".svg"))
missing = [n for n in names if not os.path.exists(os.path.join(ROOT, "illus", f"{n}.svg"))]
if missing:
    raise SystemExit(f"找不到：{missing}")

cards = "\n".join(
    f'<div class="c"><div class="n">{html.escape(n)}</div><img src="/illus/{html.escape(n)}.svg" alt=""></div>' for n in names)
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<style>body{{margin:0;background:#14161a;color:#9aa3ae;font:13px -apple-system,sans-serif;padding:8px}}
.c{{background:#181b20;border-radius:10px;margin:0 0 8px;padding:4px 6px 6px}} .n{{margin:2px 4px}} img{{display:block;width:100%}}</style>
</head><body>{cards}</body></html>"""
os.makedirs(os.path.join(ROOT, "tests", "output"), exist_ok=True)
sheet = os.path.join(ROOT, "tests", "output", f"_sheet_{a.port}.html")
with open(sheet, "w", encoding="utf-8") as f:
    f.write(page)

srv = Server(("127.0.0.1", a.port), functools.partial(QuietHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
height = 20 + len(names) * 272
pg = Page(390, height, mobile=True, dpr=1.5)
try:
    pg.open(f"http://127.0.0.1:{a.port}/tests/output/_sheet_{a.port}.html")
    pg.wait_for("document.readyState === 'complete' && [...document.images].every(i => i.complete && i.naturalWidth > 0)", 20)
    bad = pg.js("[...document.images].filter(i => !i.naturalWidth).map(i => i.src)")
    if bad:
        print("載入失敗的圖：", bad)
    pg.shot(a.out)
    print("已存：", a.out)
finally:
    pg.close()
    srv.shutdown()
    os.remove(sheet)
