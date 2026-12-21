#!/usr/bin/env python3
"""檢查動畫示意圖的排版：每張動畫在 0～6 秒每 0.25 秒，字有沒有超出畫面、兩段字有沒有疊在一起。

用法（在專案根目錄）：
    python3 -I tests/anim_layout.py --port 9473                 # 全部 illus/anim/*.svg
    python3 -I tests/anim_layout.py --port 9473 chest_press chest_press-1

有問題時一行一個列出來、結束碼 1。字壓到線條這種要用 tests/anim_frames.py 截對照圖看。
檢查的程式在 tests/anim_layout.js（tests/e2e_check.py 也用同一支）。
會自己開只聽 127.0.0.1 的小伺服器和 headless Chrome（跟 anim_frames.py 共用排隊，整台電腦最多 2 個 Chrome）。
"""
import argparse
import fcntl
import functools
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
    request_queue_size = 128


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def take_slot():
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    anim_dir = os.path.join(ROOT, "illus", "anim")
    files = [f"{n}.svg" for n in a.names] or sorted(f for f in os.listdir(anim_dir) if f.endswith(".svg"))
    missing = [f for f in files if not os.path.exists(os.path.join(anim_dir, f))]
    if missing:
        raise SystemExit(f"找不到：{missing}")
    code = open(os.path.join(HERE, "anim_layout.js"), encoding="utf-8").read()
    srv = Server(("127.0.0.1", a.port), functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    slot = take_slot()
    pg = Page(400, 300, mobile=False, dpr=1)
    try:
        pg.open(f"http://127.0.0.1:{a.port}/tests/anim_layout.js")  # 同網域的任一頁就好（要能 fetch illus/anim/）
        probs = pg.js(f"({code.strip().rstrip(';')})({json.dumps(files)}, '/illus/anim/')")
    finally:
        pg.close()
        srv.shutdown()
        slot.close()
    for p in probs:
        print(json.dumps(p, ensure_ascii=False))
    print(f"檢查 {len(files)} 張，問題 {len(probs)} 個")
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
