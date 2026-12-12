"""整合測試共用的 headless Chrome（CDP）小工具。
（取自「浣熊大鬧城」專案 tests/cdp_util.py，2026-12-12 複製過來；這裡另外加了：選檔、下載、開頁前注入程式、清資料。）

    from cdp_util import Page
    pg = Page(390, 844, mobile=True, dpr=3)   # iPhone 尺寸
    pg.open("http://127.0.0.1:9431/index.html")
    pg.wait_for("window.__fitnessReady === true", 30)
    pg.set_files("#in-album", ["/路徑/照片.jpg"])
    pg.shot("輸出.png")
    pg.close()
    pg.errors（console.error、例外、載入失敗）、pg.warnings（console.warn／log.warning）、pg.logs（全部）

需要 websocket-client（Anaconda base 環境的 python3 已內建）和 Google Chrome。
"""
import base64, json, os, shutil, socket, subprocess, tempfile, time, urllib.request

import websocket

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


class Page:
    def __init__(self, w=844, h=390, mobile=False, dpr=None, gpu_flags=None):
        self.w, self.h, self.mobile = w, h, mobile
        self.port = free_port()
        self.prof = tempfile.mkdtemp(prefix="integ_chrome_")
        flags = gpu_flags or ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
        self.proc = subprocess.Popen([CHROME, "--headless=new", "--mute-audio", *flags, f"--remote-debugging-port={self.port}",
                                      f"--user-data-dir={self.prof}", "--autoplay-policy=no-user-gesture-required",
                                      f"--window-size={w},{h}", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.errors, self.warnings, self.logs = [], [], []
        self.mid = 0
        try:
            page = None
            for _ in range(600):
                try:
                    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json").read())
                    page = next(t for t in tabs if t.get("type") == "page"); break
                except Exception:
                    time.sleep(0.1)
            if page is None:
                raise RuntimeError("headless Chrome 沒有在時限內啟動")
            self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=300)
            self.cmd("Page.enable"); self.cmd("Runtime.enable"); self.cmd("Log.enable")
            self.cmd("Emulation.setDeviceMetricsOverride", width=w, height=h,
                     deviceScaleFactor=dpr or (2 if mobile else 1), mobile=mobile)
            if mobile:
                self.cmd("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        except Exception:
            # 初始化失敗時把 Chrome 關掉，不留孤兒程序
            try:
                self.proc.kill(); self.proc.wait(timeout=5)
            except Exception:
                pass
            raise

    # ---------- CDP ----------
    def _handle(self, m):
        meth = m.get("method", "")
        if meth == "Runtime.exceptionThrown":
            d = m["params"]["exceptionDetails"]
            t = "EXCEPTION: " + d.get("exception", {}).get("description", d.get("text", ""))
            self.logs.append(t); self.errors.append(t)
        elif meth == "Runtime.consoleAPICalled":
            typ = m["params"]["type"]
            t = f"console.{typ}: " + " ".join(str(x.get("value", x.get("description", ""))) for x in m["params"]["args"])
            self.logs.append(t)
            if typ == "error": self.errors.append(t)
            elif typ in ("warn", "warning"): self.warnings.append(t)
        elif meth == "Log.entryAdded":
            e = m["params"]["entry"]
            t = f"log.{e['level']}: {e['text']} {e.get('url', '')}".strip()
            self.logs.append(t)
            if e["level"] == "error": self.errors.append(t)
            elif e["level"] == "warning": self.warnings.append(t)

    def cmd(self, method, **params):
        self.mid += 1
        self.ws.send(json.dumps({"id": self.mid, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == self.mid:
                if "error" in m: raise RuntimeError(f"{method}: {m['error']}")
                return m.get("result", {})
            self._handle(m)

    def js(self, expr, await_promise=True):
        """執行 JS 運算式（可以是 async IIFE），回傳值（JSON 化）。JS 例外會丟 RuntimeError。"""
        r = self.cmd("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_promise)
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            raise RuntimeError("JS 錯誤：" + d.get("exception", {}).get("description", d.get("text", expr[:200])))
        return r.get("result", {}).get("value")

    def pump(self, sec):
        """讓頁面跑 sec 秒（期間持續收事件）。"""
        end = time.time() + sec
        while time.time() < end:
            self.cmd("Runtime.evaluate", expression="1"); time.sleep(0.05)

    def wait_for(self, expr, sec=60, every=0.3):
        end = time.time() + sec
        while time.time() < end:
            try:
                v = self.js(expr)
            except RuntimeError:
                v = None
            if v: return v
            self.pump(every)
        return None

    def open(self, url):
        self.cmd("Page.navigate", url=url)

    # ---------- 觸控 ----------
    def touch(self, kind, pts):
        """kind：touchStart／touchMove／touchEnd；pts：[(x, y, id), …]（目前所有按著的手指）"""
        self.cmd("Input.dispatchTouchEvent", type=kind,
                 touchPoints=[{"x": x, "y": y, "id": i, "radiusX": 4, "radiusY": 4} for (x, y, i) in pts])

    def tap(self, x, y, tid=9, hold=0.05):
        self.touch("touchStart", [(x, y, tid)])
        if hold: time.sleep(hold)
        self.touch("touchEnd", [])

    def center(self, sel):
        return self.js(f"""(()=>{{const e=document.querySelector({json.dumps(sel)}); if(!e) return null; const r=e.getBoundingClientRect();
          if(!r.width) return null; return [r.x+r.width/2, r.y+r.height/2];}})()""")

    # ---------- 健身工具另外加的 ----------
    def add_init_script(self, source):
        """之後每次開頁，在頁面自己的程式之前先跑這段 JS。"""
        self.cmd("Page.addScriptToEvaluateOnNewDocument", source=source)

    def set_files(self, selector, paths):
        """把檔案放進 <input type=file>（會觸發 change 事件）。"""
        root = self.cmd("DOM.getDocument", depth=-1)["root"]["nodeId"]
        node = self.cmd("DOM.querySelector", nodeId=root, selector=selector)["nodeId"]
        if not node:
            raise RuntimeError(f"找不到 {selector}")
        self.cmd("DOM.setFileInputFiles", files=[os.path.abspath(p) for p in paths], nodeId=node)

    def allow_downloads(self, folder):
        os.makedirs(folder, exist_ok=True)
        try:
            self.cmd("Browser.setDownloadBehavior", behavior="allow", downloadPath=os.path.abspath(folder))
        except RuntimeError:
            self.cmd("Page.setDownloadBehavior", behavior="allow", downloadPath=os.path.abspath(folder))

    def clear_indexeddb(self, origin):
        self.cmd("Storage.clearDataForOrigin", origin=origin, storageTypes="indexeddb")

    # ---------- 截圖 ----------
    def shot(self, path, render=False):
        if render:
            try: self.js("(G.render.render(), 1)")
            except RuntimeError: pass
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "wb") as f:
            f.write(base64.b64decode(self.cmd("Page.captureScreenshot", format="png")["data"]))
        return path

    def close(self):
        try: self.ws.close()
        except Exception: pass
        self.proc.terminate()
        try: self.proc.wait(5)
        except Exception: self.proc.kill()
        shutil.rmtree(self.prof, ignore_errors=True)   # 內建碟空間少，不留 Chrome 暫存設定檔
