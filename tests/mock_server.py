#!/usr/bin/env python3
"""測試用伺服器：提供專案檔案，外加一個「假的 Claude API」（不連 Anthropic、不花錢）。

用法（在專案根目錄）：python3 -I tests/mock_server.py 9431
    網頁：http://127.0.0.1:9431/index.html?devapi=/mock-api
    App 只在 127.0.0.1／localhost 才接受 ?devapi=，正式網址不受影響。

假 API：
    POST /mock-api/v1/messages      記下收到的請求，依模式回覆
    GET  /mock-api/v1/models        回一個假的模型清單（給「檢查金鑰」用）
    POST /mock-api/control          {"mode": "ok"|"401"|"refusal"|"slow", "reply": {...AI 回答的 JSON...}}
    GET  /mock-api/last             看最後一次收到的請求（headers＋body）
只聽 127.0.0.1；連線排隊 128（python3 -m http.server 只有 5，Chrome 同時抓檔會被重設連線）。
"""
import argparse
import functools
import http.server
import json
import os
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK = threading.Lock()
STATE = {"mode": "ok", "reply": {}, "last": None, "count": 0}


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript",
                      ".json": "application/json", ".webmanifest": "application/manifest+json"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("request-id", "req_mock")
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        if self.path.startswith("/mock-api/v1/models"):
            return self._json(200, {"data": [{"type": "model", "id": "claude-opus-5-5", "display_name": "Claude Opus 5.5",
                                              "created_at": "2026-01-01T00:00:00Z"}],
                                    "has_more": False, "first_id": "claude-opus-5-5", "last_id": "claude-opus-5-5"})
        if self.path.startswith("/mock-api/last"):
            with LOCK:
                return self._json(200, {"last": STATE["last"], "count": STATE["count"]})
        return super().do_GET()

    def do_POST(self):
        if self.path.startswith("/mock-api/control"):
            cfg = json.loads(self._body() or b"{}")
            with LOCK:
                if "mode" in cfg:
                    STATE["mode"] = cfg["mode"]
                if "reply" in cfg:
                    STATE["reply"] = cfg["reply"]
            return self._json(200, {"ok": True})
        if self.path.startswith("/mock-api/v1/messages"):
            body = json.loads(self._body() or b"{}")
            with LOCK:
                STATE["last"] = {"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body}
                STATE["count"] += 1
                mode, reply = STATE["mode"], STATE["reply"]
            if mode == "401":
                return self._json(401, {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}})
            if mode == "slow":
                time.sleep(6)
            msg = {
                "id": "msg_mock", "type": "message", "role": "assistant", "model": body.get("model", "claude-opus-5-5"),
                "content": [] if mode == "refusal" else [{"type": "text", "text": json.dumps(reply, ensure_ascii=False)}],
                "stop_reason": "refusal" if mode == "refusal" else "end_turn", "stop_sequence": None,
                "usage": {"input_tokens": 5200, "output_tokens": 420},
            }
            return self._json(200, msg)
        self.send_error(404)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port", type=int)
    a = ap.parse_args()
    if a.port in (8000, 8001, 8080):
        raise SystemExit("8000／8001／8080 不是測試用的埠，請換一個")
    httpd = Server(("127.0.0.1", a.port), functools.partial(Handler, directory=ROOT))
    print(f"測試伺服器：http://127.0.0.1:{a.port}/index.html?devapi=/mock-api", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
