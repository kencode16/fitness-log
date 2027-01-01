#!/usr/bin/env python3
"""健身紀錄 端到端自動測試（headless Chrome、iPhone 尺寸、假的 Claude API，不花錢）。

用法（在專案根目錄）：
    python3 -I tests/make_fixtures.py     # 第一次先產生假照片
    python3 -I tests/e2e_check.py [--port 9431]
    分四段跑比較快（四段互不相干，各開各的埠和 Chrome；四段都過才算全過）。同時最多開 3 個 Chrome，
    所以 main、anim 各一條，history 跑完接著跑 cardio；指令寫在 README「本機測試」。

會自己開測試伺服器、跑完自己關。每項印 ✓／✗，有失敗時結束碼 1。截圖放 tests/output/（不進 git）。
測的是：啟動、加照片、AI 辨識（請求內容、填表、錯誤處理、取消）、驗證、儲存、重開還在、
修改、刪除、主畫面、過往紀錄（照項目、折線圖、月曆、照日期）、有氧（12 種項目、加段、配速、同檔位、備份）、部位篩選器材、新器材、上次重量提示、備份匯出（不含金鑰）、匯入還原、壞檔不匯入、XSS、離線開啟、版本號一致。
沒測的：真正的 Claude API（要金鑰、會花錢）、iPhone Safari 實機（加入主畫面、相機、分享選單）。
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from cdp_util import Page  # noqa: E402

OUT = os.path.join(HERE, "output")
FIX = os.path.join(HERE, "fixtures")
KEY = "sk-ant-test-" + "0" * 24

fails, total = [], 0


def check(name, ok, info=None):
    global total
    total += 1
    if not ok:
        fails.append(name)
    extra = "" if info is None else "  " + json.dumps(info, ensure_ascii=False)[:600]
    print(("✓ " if ok else "✗ ") + name + extra, flush=True)
    return ok


ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=9431)
ap.add_argument("--part", choices=["all", "main", "anim", "history", "cardio"], default="all",
                help="只跑一段：anim＝重訓動畫逐台點過和排版、history＝過往紀錄、cardio＝有氧、main＝其他")
a = ap.parse_args()
PORT, PART = a.port, a.part
if PART != "all":
    OUT = os.path.join(OUT, PART)  # 分段同時跑時，截圖各放各的資料夾
BASE = f"http://127.0.0.1:{PORT}"
URL = f"{BASE}/index.html?devapi=/mock-api"


def http(method, path, obj=None):
    data = json.dumps(obj).encode() if obj is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read() or b"{}")


def start_server():
    # 埠上已經有別的伺服器（例如手動開的預覽）時，測試會默默連到它、計數對不上，先擋下來
    try:
        urllib.request.urlopen(BASE + "/index.html", timeout=1).read()
        raise SystemExit(f"埠 {PORT} 已經有別的伺服器在跑，換 --port 試試")
    except urllib.error.URLError:
        pass
    p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "mock_server.py"), str(PORT)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            urllib.request.urlopen(BASE + "/index.html", timeout=1).read()
            return p
        except Exception:
            time.sleep(0.1)
    p.kill()
    raise SystemExit("測試伺服器沒有啟動（埠被占用？換 --port 試試）")


def control(mode, reply=None):
    http("POST", "/mock-api/control", {"mode": mode, **({"reply": reply} if reply is not None else {})})


LEG = "腿推機（HOIST Leg Press）"  # 內建的 HOIST 腿推機（v1.2.0 前叫「腿推機」）
AI_OK = {"equipment": LEG, "equipment_in_list": True, "body_part": "腿", "weight_found": True, "weight": 64,
         "unit": "kg", "how_read": "插銷插在標示 140 LBS / 64 KGS 的那片", "confidence": "中"}
# AI 說是「臀」，但這台器材在清單裡歸「腿」：選單要只列臀、卻不能把它藏掉
AI_MISMATCH = {"equipment": "髖外展訓練機", "equipment_in_list": True, "body_part": "臀", "weight_found": True, "weight": 40,
               "unit": "kg", "how_read": "插銷在 40 KGS 那片", "confidence": "中"}
# 內建器材清單（從 js/equipment.js 讀，清單改了測試不用跟著改數字）
_eq = json.loads(subprocess.run(
    ["node", "--no-warnings", "--input-type=module", "-e",
     "import * as m from './js/equipment.js'; console.log(JSON.stringify(m.PRESET_EQUIPMENT))"],
    cwd=ROOT, capture_output=True, text=True, check=True).stdout)
PRESET = [(e["name"], e["bodyPart"]) for e in _eq]
# 器材操作說明（js/guides.js）：動作類型→示意圖＋要點；常用器材挑好的影片
_gd = json.loads(subprocess.run(
    ["node", "--no-warnings", "--input-type=module", "-e",
     "import * as g from './js/guides.js'; console.log(JSON.stringify({motions: g.MOTIONS, videos: g.VIDEOS,"
     " sources: g.SOURCES, general: g.GENERAL_SOURCES, rules: g.GENERAL_RULES, orgs: g.ORGS, cardio: g.CARDIO_GENERAL}))"],
    cwd=ROOT, capture_output=True, text=True, check=True).stdout)
MOTIONS, VIDEOS = _gd["motions"], _gd["videos"]
SOURCES, GENERAL_SOURCES, GENERAL_RULES, ORGS = _gd["sources"], _gd["general"], _gd["rules"], _gd["orgs"]
CARDIO_GENERAL = _gd["cardio"]  # 有氧「一天練多久」每種都一樣的部分
ANIM = sorted(m for m, v in MOTIONS.items() if v.get("anim"))  # 有動畫＋常見錯誤的動作
BY_MOTION = {}  # 動作 → 用這個動作的第一台內建器材
MULTI = {_e["name"]: _e["motions"] for _e in _eq if _e.get("motions")}  # 一台可以做兩種動作的（v1.7.0）
for _e in _eq:
    for _m in _e.get("motions") or ([_e["motion"]] if _e.get("motion") else []):
        BY_MOTION.setdefault(_m, _e["name"])
CARDIO = [m for m, v in MOTIONS.items() if v.get("cardio")]  # 有氧的動作（v1.7.0；不在器材清單，用項目 id 對）
# AI 回傳改名前的舊名稱（例如舊紀錄、或 AI 照舊習慣回答）
AI_OLD = {**AI_OK, "equipment": "腿推機", "weight": 50, "how_read": "插銷在 50 KGS 那片"}


def part_of(p):
    return [n for n, b in PRESET if b == p]


AI_NEW = {"equipment": "臀部外展機", "equipment_in_list": False, "body_part": "臀", "weight_found": True, "weight": 88,
          "unit": "lb", "how_read": "插銷在 88 LBS 那片", "confidence": "低"}

# ---------- 前置 ----------
for f in ("stack.jpg", "label.jpg", "not-backup.json"):
    if not os.path.exists(os.path.join(FIX, f)):
        raise SystemExit("缺測試照片，請先跑 python3 -I tests/make_fixtures.py")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)
DL = tempfile.mkdtemp(prefix="fitness_dl_")

# 靜態檢查：版本號一致、sw.js 快取清單的檔案都存在、js/ 底下每個檔都有進快取清單
app_ver = re.search(r"APP_VERSION = '([^']+)'", open(os.path.join(ROOT, "js/app.js"), encoding="utf-8").read()).group(1)
sw_src = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
sw_ver = re.search(r"const VERSION = '([^']+)'", sw_src).group(1)
check("版本號一致（app.js 與 sw.js）", app_ver == sw_ver, [app_ver, sw_ver])
assets = re.findall(r"^\s+'([^']+)',$", sw_src, re.M)
missing = [x for x in assets if x != "./" and not os.path.exists(os.path.join(ROOT, x))]
check("sw.js 快取清單的檔案都存在", not missing, missing)
not_cached = [f"js/{f}" for f in os.listdir(os.path.join(ROOT, "js")) if f.endswith(".js") and f"js/{f}" not in assets]
check("js/ 每個檔都在離線快取清單裡", not not_cached, not_cached)
# 示意圖：每種動作都有圖、有 4 點要點、有進離線快取；沒有用不到的圖
used = set(BY_MOTION) | set(CARDIO)
_types = json.loads(subprocess.run(
    ["node", "--no-warnings", "--input-type=module", "-e",
     "import * as c from './js/cardio.js'; console.log(JSON.stringify(c.CARDIO_TYPES.map(t => t.id)))"],
    cwd=ROOT, capture_output=True, text=True, check=True).stdout)
check("有氧：「其他」以外的 11 種都有動作說明，跟重訓的動作不重複", set(CARDIO) == set(_types) - {"other"} and len(CARDIO) == 11
      and not set(CARDIO) & set(BY_MOTION), sorted(set(_types) ^ set(CARDIO)))
svgs = {f[:-4] for f in os.listdir(os.path.join(ROOT, "illus")) if f.endswith(".svg")}
check("每種動作都有示意圖、沒有多餘的圖", used == svgs, [sorted(used - svgs), sorted(svgs - used)])
bad_tips = [m for m in used if m not in MOTIONS or len(MOTIONS[m].get("tips", [])) != 4
            or not MOTIONS[m].get("title") or not MOTIONS[m].get("alt")]
check("每種動作都有標題、圖說、4 點操作要點", not bad_tips and set(MOTIONS) == used, [bad_tips, sorted(set(MOTIONS) - used)])
not_cached_svg = sorted(f"illus/{m}.svg" for m in svgs if f"illus/{m}.svg" not in assets)
check("示意圖都在離線快取清單裡", not not_cached_svg, not_cached_svg)
unsafe = []
for m in sorted(svgs):
    src = open(os.path.join(ROOT, "illus", f"{m}.svg"), encoding="utf-8").read()
    if (re.search(r"<script|href\s*=|\son\w+\s*=|url\(|<foreignObject|<image|@import", src, re.I)
            or 'viewBox="0 0 320 200"' not in src or "<svg xmlns=\"http://www.w3.org/2000/svg\"" not in src):
        unsafe.append(m)
check("示意圖都是純線條（沒有程式、外部連結）、尺寸一致", not unsafe, unsafe)
# 動畫示意圖＋常見錯誤（v1.4.0）：每種有動畫的動作都有正確動畫和錯誤示範（找不到來源的那個沒有），都進離線快取、都是純線條
anim_dir = os.path.join(ROOT, "illus", "anim")
want_anim = sorted([f"{m}.svg" for m in ANIM] + [f"{m}-{i + 1}.svg" for m in ANIM
                    for i, x in enumerate(MOTIONS[m]["mistakes"]) if x.get("anim")])
have_anim = sorted(f for f in os.listdir(anim_dir) if f.endswith(".svg")) if os.path.isdir(anim_dir) else []
check("動畫示意圖：正確動畫和錯誤示範的檔案剛好齊全", bool(ANIM) and want_anim == have_anim,
      [sorted(set(want_anim) - set(have_anim)), sorted(set(have_anim) - set(want_anim))])
not_cached_anim = [f"illus/anim/{f}" for f in have_anim if f"illus/anim/{f}" not in assets]
check("動畫示意圖都在離線快取清單裡", not not_cached_anim, not_cached_anim)
bad_anim = []
for f in have_anim:
    src = open(os.path.join(anim_dir, f), encoding="utf-8").read()
    names_ = set(re.findall(r'attributeName="([^"]+)"', src))
    if (re.search(r"<script|href\s*=|\son\w+\s*=|url\(|<foreignObject|<image|@import|<style|\sstyle\s*=|\sclass\s*=", src, re.I)
            or 'viewBox="0 0 320 200"' not in src or "<svg xmlns=\"http://www.w3.org/2000/svg\"" not in src
            or "<animate " not in src or not re.search(r'data-still="[\d.]+"', src)
            or not names_ <= {"points", "cx", "cy", "r", "x", "y", "opacity"}):
        bad_anim.append(f)
check("動畫示意圖都是純線條＋動畫（沒有程式、連結、內嵌樣式），有暫停時要停的那一格", not bad_anim, bad_anim)
bad_mk = []
for m in ANIM:
    mk = MOTIONS[m].get("mistakes", [])
    if len(mk) != 2:
        bad_mk.append([m, "不是 2 個"])
    for x in mk:
        b = x.get("basis")
        if not x.get("what") or not x.get("why") or b not in ("source", "general", "none"):
            bad_mk.append([m, x.get("what"), "缺欄位"])
        if b == "source" and (not x.get("src") or any(i not in SOURCES for i in x["src"])):
            bad_mk.append([m, x.get("what"), "出處代號查不到"])
        if b == "none" and x.get("anim"):
            bad_mk.append([m, x.get("what"), "找不到來源卻有錯誤動畫"])
        if b == "general" and (x.get("rule", "rom") not in GENERAL_RULES or any(i not in SOURCES for i in x.get("ref", []))):
            bad_mk.append([m, x.get("what"), "一般原則的依據查不到"])
check("常見錯誤：每種 2 個（受傷、效果），出處查得到、找不到來源的不畫動畫", not bad_mk, bad_mk)
check("每種動作都有動畫和常見錯誤（重訓 50 種、有氧 11 種）", set(ANIM) == used and len(ANIM) == 61, sorted(used - set(ANIM)))
check("內建的重訓器材每一台都有示意圖（v1.7.0 補完 17 台）", all(e.get("motion") for e in _eq), [e["name"] for e in _eq if not e.get("motion")])
n_kind = {k: sum(x["basis"] == k for m in ANIM for x in MOTIONS[m]["mistakes"]) for k in ("source", "general", "none")}
check("常見錯誤 122 格：有出處 95、一般原則 17、找不到來源 10（重訓 100 格＋有氧 22 格）",
      n_kind == {"source": 95, "general": 17, "none": 10}, n_kind)
odd = [f for f in have_anim if re.search("[\u26a0\ufe0f]", open(os.path.join(anim_dir, f), encoding="utf-8").read())]
check("動畫裡沒有手機字型可能缺的符號（⚠）", not odd, odd)
bad_src = [k for k, v in SOURCES.items() if v.get("org") not in ORGS or not v.get("title")
           or not re.match(r"https://(www\.acefitness\.org|www\.nsca\.com|acsm\.org|doi\.org|digitalcommons\.sacredheart\.edu|www\.concept2\.com|www\.usms\.org|www\.nhs\.uk|health\.clevelandclinic\.org|news\.hss\.edu|www\.cyclinguk\.org|spinning\.com)/", v.get("url", ""))]
check("出處：機構查得到中文名稱、網址是這幾個機構自己的網站", not bad_src and all(g in SOURCES for g in GENERAL_SOURCES), bad_src)
# 有氧「一天練多久、阻力怎麼調」（v1.7.0，使用者 12-31 要的）
DOSE = {m: MOTIONS[m].get("dose") or {} for m in CARDIO}
bad_dose = [m for m, d in DOSE.items() if not d.get("time") or not d.get("adjust") or not d.get("src") or any(i not in SOURCES for i in d["src"]) or bool(d.get("gear")) != bool(d.get("set"))]
check("有氧「練多久、阻力怎麼調」：11 種都有、出處查得到、有檔位的都寫了先設多少", len(DOSE) == 11 and not bad_dose, bad_dose)
_t = [tuple(d.get("time", [])) for d in DOSE.values()]
check("每種有氧的時間都是自己的，沒有兩種整組一樣（使用者 12-31 指出的）", len(set(_t)) == 11, [t for t in _t if _t.count(t) > 1])
check("游泳沒有叫人邊游邊聊天，也沒有用 220 減年齡", DOSE["swim"].get("water") is True and "看呼吸" in "".join(DOSE["swim"]["adjust"])
      and all(x.get("land") for x in CARDIO_GENERAL["more"] if "220" in x["text"]))
check("「練多久」只有有氧有；有檔位的 6 種機器跟表單的檔位欄位一樣", all(not v.get("dose") for m, v in MOTIONS.items() if m not in CARDIO)
      and {m for m, d in DOSE.items() if d.get("gear")} == {"treadmill", "spin", "bike", "rower", "elliptical", "stair"}, [m for m, d in DOSE.items() if d.get("gear")])
DUAL = {e["name"]: e["motions"] for e in _eq if e.get("motions")}
check("一機兩用的 6 台都有兩種動作可以切換", sorted(DUAL.values()) == sorted([["assist_pullup", "assist_dip"], ["assist_pullup", "assist_dip"], ["pec_fly", "rear_delt"],
      ["chest_press", "seated_row"], ["glute_ham", "reverse_hyper"], ["ab_crunch", "oblique_crunch"]]), DUAL)
names = {n for n, _ in PRESET}
bad_vid = [k for k, v in VIDEOS.items() if k not in names or not re.fullmatch(r"[\w-]{11}", v.get("id", ""))
           or not v.get("title") or not v.get("channel")]
check("挑好的影片：器材名稱對得上、影片 ID 格式正確", bool(VIDEOS) and not bad_vid, bad_vid or f"{len(VIDEOS)} 支")
csp = re.search(r'Content-Security-Policy" content="([^"]+)"', open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()).group(1)
check("CSP：只開放 youtube-nocookie 的影片框", "frame-src https://www.youtube-nocookie.com;" in csp
      and csp.count("youtube") == 1, csp)
# 器材清單（v1.5.0）：每種動作有縮圖、有寫「練哪裡」的動作有人體小圖，都進離線快取、都是純線條
SAFE_RE = r"<script|href\s*=|\son\w+\s*=|url\(|<foreignObject|<image|@import|<style|\sstyle\s*=|\sclass\s*="
thumbs = sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, "illus", "thumb")) if f.endswith(".svg"))
check("器材清單縮圖：每種動作一張、沒有多餘的", thumbs == sorted(used), [sorted(set(used) - set(thumbs)), sorted(set(thumbs) - set(used))])
MUSC = {m: v["muscles"] for m, v in MOTIONS.items() if v.get("muscles")}
figs = {v["fig"] for v in MUSC.values()}
bodies = sorted(f[:-4] for f in os.listdir(os.path.join(ROOT, "illus", "body")) if f.endswith(".svg"))
check("人體小圖：寫了「練哪裡」的動作都有圖、沒有多餘的", sorted(figs) == bodies, [sorted(figs - set(bodies)), sorted(set(bodies) - figs)])
bad_mu = [m for m, v in MUSC.items() if not v.get("names") or not all(len(n) == 2 and n[0] and (n[1] or "沒寫肌肉名稱" in v.get("note", "")) for n in v["names"])
          or not v.get("src") or not all(x in SOURCES for x in v["src"])]
check("「練哪裡」：每項有白話位置和肌肉名稱（來源沒寫肌肉名稱的要註明）、出處查得到", bool(MUSC) and not bad_mu, bad_mu)
check("「練哪裡」：61 種動作都寫了", set(MOTIONS) == set(MUSC) and len(MUSC) == 61, sorted(set(MOTIONS) - set(MUSC)))
check("來源說法不同的兩種（髖外展、仰臥拉舉）有註明", all("說法不同" in MUSC[m].get("note", "") for m in ("abductor", "pullover")))
_mb = open(os.path.join(ROOT, "tools", "make_body.py"), encoding="utf-8").read()
_mbns = {"__name__": "make_body", "__file__": os.path.join(ROOT, "tools", "make_body.py")}
exec(compile(_mb, "make_body.py", "exec"), _mbns)
stale = [b for b in bodies if b not in _mbns["FIGURES"] or _mbns["render"](b) != open(os.path.join(ROOT, "illus", "body", b + ".svg"), encoding="utf-8").read()]
check("人體小圖跟 tools/make_body.py 產生的一字不差（沒有手改、沒有忘記重產）", not stale, stale)
pic_files = [f"illus/thumb/{m}.svg" for m in thumbs] + [f"illus/body/{b}.svg" for b in bodies]
check("縮圖、人體小圖都在離線快取清單裡", not [f for f in pic_files if f not in assets], [f for f in pic_files if f not in assets])
bad_pic = [f for f in pic_files if re.search(SAFE_RE, open(os.path.join(ROOT, f), encoding="utf-8").read(), re.I)
           or "#ff5a5a" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
check("縮圖、人體小圖都是純線條（沒有程式、外部連結、紅色警示點）", not bad_pic, bad_pic)

# 過往紀錄的計算（js/history.js，v1.6.0）：同一台新舊名稱合併、kg 和 lb 換算後比最重、每天取最重、刻度、月曆
_hs = json.loads(subprocess.run(["node", "--no-warnings", "--input-type=module", "-e", r'''
import * as h from './js/history.js';
const r = (id, date, equipment, weight, unit) => ({ id, date: date + 'T10:00', equipment, weight, unit });
const recs = [r('e', '2026-03-05', '壺鈴', 16, 'kg'), r('d', '2026-03-02', '腿推機（HOIST Leg Press）', 200, 'lb'), r('c', '2026-03-02', '腿推機（HOIST Leg Press）', 80, 'kg'),
  r('b', '2026-02-10', '腿推機', 90, 'kg'), r('a', '2026-02-01', '腿推機', 90, 'kg')];
const g = h.groupByMachine(recs), leg = g[1].records;
console.log(JSON.stringify({
  groups: g.map((x) => [x.name, x.records.length]), best: h.heaviest(leg).id, tie: h.heaviest(leg.slice(2)).id,
  units: [h.chartUnit(leg, 'kg'), h.chartUnit(leg, 'lb'), h.chartUnit(recs.slice(0, 1), 'lb')],
  days: h.dailyMax(leg, 'kg').map((p) => [p.day, Math.round(p.value * 10) / 10, p.rec.id]),
  ticks: [h.niceTicks(50, 77), h.niceTicks(35, 35), h.niceTicks(2.5, 5), h.niceTicks(1, 999)],
  cells: [h.monthCells('2026-02').length, h.monthCells('2026-12').slice(0, 4), h.monthCells('2028-02').length],
  shift: [h.shiftMonth('2026-12', 1), h.shiftMonth('2026-01', -1)],
}));
'''], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
check("過往紀錄計算：新舊名稱算同一台、最近做的排前面", _hs["groups"] == [["壺鈴", 1], [LEG, 4]], _hs["groups"])
check("過往紀錄計算：最重用換算後比（200 lb 比 90 kg 重）、一樣重取最早那次", _hs["best"] == "d" and _hs["tie"] == "a", [_hs["best"], _hs["tie"]])
check("過往紀錄計算：折線圖單位（混用時照預設單位）", _hs["units"] == [{"unit": "kg", "mixed": True}, {"unit": "lb", "mixed": True}, {"unit": "kg", "mixed": False}], _hs["units"])
check("過往紀錄計算：每天取最重的一筆、由舊到新", _hs["days"] == [["2026-02-01", 90, "a"], ["2026-02-10", 90, "b"], ["2026-03-02", 90.7, "d"]], _hs["days"])
check("過往紀錄計算：直軸刻度涵蓋全部數值、間隔一樣、最多 5 條", all(
    2 <= len(t) <= 5 and t[0] <= lo and t[-1] >= hi and len({round(b - x, 6) for x, b in zip(t, t[1:])}) == 1
    for t, (lo, hi) in zip(_hs["ticks"], [(50, 77), (35, 35), (2.5, 5), (1, 999)])), _hs["ticks"])
check("過往紀錄計算：月曆從週日開始排、閏年和跨年正確", _hs["cells"] == [28, [None, None, "2026-12-01", "2026-12-02"], 31]
      and _hs["shift"] == ["2027-01", "2025-12"], [_hs["cells"], _hs["shift"]])



class PartDone(Exception):
    """只跑一段時，那段跑完就跳到最後收尾。"""


server = start_server()
pg = Page(390, 844, mobile=True, dpr=3)
try:
    # 測試環境沒有 iPhone 的分享選單，拿掉讓匯出走「下載」路線
    pg.add_init_script("try{delete Navigator.prototype.share;delete Navigator.prototype.canShare;}catch(e){}")
    # 記下「減少動態效果」改變的通知（失敗時印出來查原因）
    pg.add_init_script("window.__mq=[]; matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', e => window.__mq.push([e.matches, Math.round(performance.now())]));")
    pg.allow_downloads(DL)

    def js(expr):
        return pg.js(expr)

    def q(sel):
        return json.dumps(sel)

    def click(sel):
        js(f"(()=>{{const e=document.querySelector({q(sel)}); if(!e) throw new Error('找不到 '+{q(sel)}); e.click(); return 1;}})()")

    def set_val(sel, v):
        js(f"(()=>{{const e=document.querySelector({q(sel)}); e.value={json.dumps(v)};"
           f"e.dispatchEvent(new Event('input',{{bubbles:true}})); e.dispatchEvent(new Event('change',{{bubbles:true}})); return 1;}})()")

    def val(sel):
        return js(f"document.querySelector({q(sel)}).value")

    def text(sel):
        return js(f"(document.querySelector({q(sel)})||{{}}).textContent||''")

    def shown(sel):
        return js(f"(()=>{{const e=document.querySelector({q(sel)}); return !!e && !e.closest('[hidden]') && e.getClientRects().length>0;}})()")

    def wait(expr, sec=15):
        return pg.wait_for(expr, sec)

    def view():
        return js("[...document.querySelectorAll('.view')].find(v=>!v.hidden)?.id||''")

    def items():
        return js("document.querySelectorAll('#list .item').length")

    def wait_view(v, sec=5):
        return wait(f"[...document.querySelectorAll('.view')].find(v=>!v.hidden)?.id === 'view-{v}'", sec)

    def go_home():
        """一直按「返回」直到主畫面（沒有未儲存的內容時用）。"""
        for _ in range(5):
            v = view()
            if v == "view-home":
                return True
            click("#btn-back")
            wait(f"[...document.querySelectorAll('.view')].find(v=>!v.hidden)?.id !== {q(v)}", 5)
        return view() == "view-home"

    def open_tab(tab):
        """從主畫面進「查看過往紀錄」，切到某一頁：equip 照項目／cal 月曆／date 照日期。"""
        go_home()
        click("#btn-history")
        wait_view("history")
        click(f"#hist-tabs button[data-tab={tab}]")

    def confirm_ok():
        wait("!document.getElementById('modal').hidden", 5)
        click("#modal-ok")

    def opts():
        """器材選單目前列出的器材（不含「請選擇」和「新增器材」）。"""
        return js("[...document.querySelectorAll('#f-equipment option')].map(o=>o.value).filter(v=>v && v!=='__new__')")

    def check_errors():
        # 8b 測試故意擋掉 YouTube（ERR_BLOCKED_BY_CLIENT）、模擬斷網（ERR_INTERNET_DISCONNECTED），這兩種不算錯
        errors_online = [e for e in pg.errors if "/mock-api/" not in e and "status of 401" not in e
                         and "ERR_BLOCKED_BY_CLIENT" not in e and "ERR_INTERNET_DISCONNECTED" not in e]
        check("過程中沒有其他錯誤（含 CSP 阻擋）", not errors_online, errors_online[:5])

    def guide_ok(m):
        """「怎麼操作」正開著動作 m：正確動畫會動、錯誤示範張數對、出處或「一般原則」寫對；回傳有問題的地方。"""
        mk_want = MOTIONS[m]["mistakes"]
        n_anim = sum(1 for x in mk_want if x.get("anim"))
        ok_stage = wait(f"document.getElementById('guide-title').textContent === {json.dumps(MOTIONS[m]['title'])}"
                        " && !!document.querySelector('#guide-stage svg animate')", 5)
        click("#btn-guide-mistakes")
        ok_mk = wait(f"document.querySelectorAll('#guide-mistakes .mk-stage svg').length === {n_anim}", 5)
        cards = js("(()=>[...document.querySelectorAll('#guide-mistakes .mistake')].map(s=>({what:s.querySelector('.mk-what').textContent,"
                   "stage:!!s.querySelector('.mk-stage'), src:(s.querySelector('.mk-src')||{}).textContent||'',"
                   "general:!!s.querySelector('.tag-general'), links:[...s.querySelectorAll('.mk-src a')].map(a=>a.href)})))()")
        bad = []
        if not ok_stage:
            bad.append("正確動畫沒出現")
        if not ok_mk or js("document.querySelectorAll('#guide-mistakes .hint').length"):
            bad.append("錯誤示範動畫張數不對或讀不到")
        for x, c in zip(mk_want, cards):
            if c["what"] != (x["what"] if x["basis"] == "none" else "✗ " + x["what"]) or c["stage"] != bool(x.get("anim")):
                bad.append(["文字或動畫不對", x["what"]])
            if x["basis"] == "source" and ("出處：" not in c["src"] or c["general"]
                                           or c["links"] != [SOURCES[i]["url"] for i in x["src"]]):
                bad.append(["出處不對", x["what"], c["src"]])
            if x["basis"] == "general":
                rule = GENERAL_RULES[x.get("rule", "rom")]
                refs = [SOURCES[i]["url"] for i in x.get("ref", [])]
                if (not c["general"] or rule["text"] not in c["src"]
                        or c["links"] != [SOURCES[i]["url"] for i in rule["src"]] + refs
                        or (("正確做法參考" in c["src"]) != bool(refs))):
                    bad.append(["一般原則不對", x["what"], c["src"]])
            if x["basis"] == "none" and (c["src"] or c["stage"]):
                bad.append(["找不到來源的卻有出處或動畫", x["what"]])
        if len(cards) != 2:
            bad.append(f"錯誤卡片 {len(cards)} 張")
        click("#btn-guide-mistakes")
        return bad

    def test_anim():
        """重訓每種動作逐台點過＋動畫排版（要先在新增紀錄的表單上）。"""
        # 逐台點過：正確動畫會動、錯誤示範張數對、出處或「一般原則」寫對
        per = []
        for m in sorted(BY_MOTION):
            click("#f-bodypart button[data-part='']")
            set_val("#f-equipment", "")
            set_val("#f-equipment", BY_MOTION[m])
            both = MULTI.get(BY_MOTION[m], [])  # 一台兩種動作的：上面有切換按鈕
            chips = js("[...document.querySelectorAll('#guide-variants button')].map(b=>b.dataset.id)") if shown("#guide-variants") else []
            if chips != both:
                per.append([m, ["切換動作的按鈕不對", chips]])
            if both:
                click(f"#guide-variants button[data-id={m}]")
            bad = guide_ok(m)
            if bad:
                per.append([m, bad])
        check(f"每種動作逐台點過：正確動畫會出現、錯誤示範張數對、出處或「一般原則」寫對（重訓 {len(BY_MOTION)} 種）", not per, per)
        # 排版：每張動畫 0～6 秒每 0.25 秒，字不超出畫面、兩段字不疊在一起（tests/anim_layout.js）
        lay = js("(" + open(os.path.join(HERE, "anim_layout.js"), encoding="utf-8").read().strip() + f")({json.dumps(have_anim)}, 'illus/anim/')")
        check(f"動畫排版：字不超出畫面、兩段字不疊在一起（{len(have_anim)} 張，每 0.25 秒）", not lay, lay[:8])

    def test_cardio():
        """有氧（v1.7.0）：會清空資料庫、放自己的假紀錄。"""
        pg.clear_indexeddb(BASE)
        pg.open(URL)
        wait("window.__fitnessReady === true", 30)
        ROW = "划船機（Hammer Iso-Lateral Row）"
        # 重訓的舊紀錄（v1.6.0 的格式，沒有 kind）：全程不能被動到；「拳擊有氧」是跟有氧同名的自訂器材
        LIFT = [("w1", "2026-01-04T09:00", ROW, "背", 40, "kg", 3), ("w2", "2026-01-05T09:00", "拳擊有氧", "其他", 12, "kg", None)]
        js("(async()=>{const db=await import('./js/db.js'); let i=0; for(const [id,date,equipment,bodyPart,weight,unit,sets] of " + json.dumps(LIFT)
           + ") await db.saveRecord({id,date,equipment,bodyPart,weight,unit,sets,note:'',photoIds:[],ai:null,createdAt:++i,updatedAt:i}); return i})()")

        def recs(cond="true"):
            return json.loads(js(f"(async()=>{{const db=await import('./js/db.js'); return JSON.stringify((await db.listRecords()).filter(r=>{cond}))}})()"))

        lift0 = recs("r.kind!=='cardio'")

        def seg_set(i, **kv):
            for k, v in kv.items():
                set_val(f"#c-segs .c-seg:nth-child({i}) input[data-key={k}]", v)

        def pick_type(t):
            click(f"#c-types button[data-id={t}]")

        def save_ok():
            click("#btn-c-save")
            return wait_view("home")

        def save_err(word):
            click("#btn-c-save")
            pg.pump(0.1)
            return view() == "view-cardio" and shown("#c-error") and word in text("#c-error")

        go_home()
        click("#btn-new-cardio")
        names = js("[...document.querySelectorAll('#c-types button')].map(b=>b.textContent)")
        check("新增有氧：標題對、列出 12 種項目、選了才出現要填的格子", wait_view("cardio") and text("#title") == "新增有氧" and names == [
            "室內跑步機", "室外跑步", "健走／爬山", "飛輪", "健身車", "室外騎車", "划船機", "橢圓機", "登階機", "游泳", "跳繩", "其他"]
            and not shown("#c-body"), names)
        check("沒選項目就存：提示先選", save_err("請先選項目"), text("#c-error"))
        pg.shot(os.path.join(OUT, "10_新增有氧_選項目.png"))
        pick_type("treadmill")
        labels = js("[...document.querySelectorAll('#c-segs .c-field .label')].map(e=>e.textContent)")
        check("室內跑步機：時間、距離、坡度、速度，可以加段", labels == ["運動時間（必填）", "距離（公里）", "坡度", "速度（公里／時）"] and shown("#btn-add-seg"), labels)
        check("運動時間沒填不能存", save_err("運動時間"), text("#c-error"))
        seg_set(1, min="10", sec="75")
        check("秒數超過 59 不能存", save_err("0～59"), text("#c-error"))
        seg_set(1, min="30", sec="", dist="5", incline="1", speed="10")
        check("邊填邊算總計和配速：30 分、5 公里 → 每公里 6:00", text("#c-total") == "總計：30 分、5 公里、平均 6:00／公里", text("#c-total"))
        set_val("#c-hr", "300")
        check("心率 300 不能存", save_err("平均心率"), text("#c-error"))
        set_val("#c-hr", "135")
        set_val("#c-kcal", "280")
        set_val("#c-date", "2026-02-01T07:30")
        set_val("#c-note", "有點喘")
        js("window.scrollTo(0,0)")
        pg.shot(os.path.join(OUT, "11_新增有氧_跑步機.png"))
        ok = save_ok()
        r = recs("r.kind==='cardio'")
        check("存好回主畫面，資料格式正確", ok and len(r) == 1 and {k: r[0].get(k) for k in ("kind", "activity", "equipment", "bodyPart", "date", "segs", "stroke", "hr", "kcal", "note", "photoIds", "ai")}
              == {"kind": "cardio", "activity": "treadmill", "equipment": "室內跑步機", "bodyPart": "有氧", "date": "2026-02-01T07:30",
                  "segs": [{"sec": 1800, "dist": 5, "incline": 1, "speed": 10}], "stroke": None, "hr": 135, "kcal": 280, "note": "有點喘", "photoIds": [], "ai": None}, r)

        click("#btn-new-cardio")
        wait_view("cardio")
        pick_type("treadmill")
        check("選了做過的項目：黃框顯示上次（距離、時間、配速、檔位）", shown("#c-last") and all(x in text("#c-last") for x in ("2月1日", "5 公里", "30 分", "6:00／公里", "坡度 1、速度 10")), text("#c-last"))
        seg_set(1, min="10", dist="1.5", incline="1", speed="9")
        click("#btn-add-seg")
        seg_set(2, min="10", sec="30", dist="1.4", incline="5", speed="8")
        click("#btn-add-seg")
        seg_set(3, min="99")
        heads = js("[...document.querySelectorAll('.c-seg-head strong')].map(e=>e.textContent)")
        click("#c-segs .c-seg:nth-child(3) .c-seg-head button")
        kept = js("[...document.querySelectorAll('#c-segs .c-seg')].map(b=>[...b.querySelectorAll('input')].map(i=>i.value))")
        check("加段、刪段：其他段填的字都還在，總計自動加起來", heads == ["第 1 段", "第 2 段", "第 3 段"]
              and kept == [["10", "", "1.5", "1", "9"], ["10", "30", "1.4", "5", "8"]]
              and text("#c-total") == "總計：20 分 30 秒、2.9 公里、平均 7:04／公里", [heads, kept, text("#c-total")])
        seg_set(2, min="", sec="")
        check("第 2 段沒填時間：講清楚是哪一段", save_err("第 2 段"), text("#c-error"))
        seg_set(2, min="10", sec="30")
        pg.shot(os.path.join(OUT, "12_新增有氧_兩段.png"))
        set_val("#c-date", "2026-02-08T07:30")
        pg.set_files("#c-in-album", [os.path.join(FIX, "label.jpg")])
        check("有氧也能加照片", wait("document.querySelectorAll('#c-photo-strip .thumb').length === 1", 15))
        check("兩段的紀錄存檔", save_ok() and [len(x["segs"]) for x in recs("r.kind==='cardio'")] == [2, 1])

        click("#btn-new-cardio")
        wait_view("cardio")
        pick_type("spin")
        seg_set(1, min="20", sec="30", dist="8")
        pick_type("rower")
        labels = js("[...document.querySelectorAll('#c-segs input')].map(i=>[i.dataset.key,i.value])")
        check("換項目：時間留著；單位從公里變公尺，距離清掉重填", labels == [["min", "20"], ["sec", "30"], ["dist", ""], ["level", ""]], labels)
        seg_set(1, dist="5000", level="6")
        set_val("#c-date", "2026-02-09T07:30")
        check("划船機：每 500 公尺的配速", "2:03／500 公尺" in text("#c-total"), text("#c-total"))
        check("划船機存檔", save_ok())

        click("#btn-new-cardio")
        wait_view("cardio")
        pick_type("swim")
        check("游泳：有泳姿、池長、趟數，沒有加段", js("[...document.querySelectorAll('#c-stroke button')].map(b=>b.textContent)") == ["自由式", "蛙式", "仰式", "蝶式", "混合"]
              and js("[...document.querySelectorAll('#c-segs input')].map(i=>i.dataset.key)") == ["min", "sec", "pool", "laps"] and not shown("#btn-add-seg"))
        js("[...document.querySelectorAll('#c-stroke button')].find(b=>b.textContent==='蛙式').click(); 1")
        seg_set(1, min="30", pool="25", laps="40")
        check("游泳：池長 × 趟數算出總距離和每 100 公尺配速", text("#c-total") == "總計：30 分、1000 公尺、平均 3:00／100 公尺", text("#c-total"))
        set_val("#c-date", "2026-02-10T07:30")
        check("游泳存檔（記下泳姿）", save_ok() and recs("r.activity==='swim'")[0]["stroke"] == "蛙式")

        click("#btn-new-cardio")
        wait_view("cardio")
        pick_type("other")
        seg_set(1, min="45")
        check("「其他」沒取名不能存", save_err("名稱"), text("#c-error"))
        set_val("#c-name", "拳擊有氧")
        set_val("#c-date", "2026-02-11T07:30")
        check("「其他」自己取名存檔", save_ok() and recs("r.activity==='other'")[0]["equipment"] == "拳擊有氧")
        click("#btn-new-cardio")
        wait_view("cardio")
        pick_type("other")
        js("[...document.querySelectorAll('#c-names button')].find(b=>b.textContent==='拳擊有氧').click(); 1")
        check("用過的名稱可以直接點，點了顯示上次", val("#c-name") == "拳擊有氧" and shown("#c-last") and "45 分" in text("#c-last"), text("#c-last"))
        xss = "<img src=x onerror=__x=1>"  # 名稱最多 30 字
        set_val("#c-name", xss)
        seg_set(1, min="1")
        set_val("#c-date", "2026-02-12T07:30")
        check("名稱裡的 HTML 只當文字（存檔）", save_ok())

        # 每一種都選一次：格子畫得出來、存得進去
        bad_t = []
        want = {"spin": {"dist": "18.2", "level": "12"}, "outdoor_run": {"dist": "5"}, "walk_hike": {"dist": "4", "climb": "320"}, "bike": {"dist": "10", "level": "0"}, "outdoor_cycle": {"dist": "21.5"},
                "elliptical": {"dist": "3", "level": "7", "incline": "5"}, "stair": {"floors": "85", "level": "7"}, "jump_rope": {"jumps": "1100"}}
        for t, kv in want.items():
            click("#btn-new-cardio")
            wait_view("cardio")
            pick_type(t)
            seg_set(1, min="20", **kv)
            set_val("#c-date", "2026-02-13T07:30")
            if not save_ok() or recs(f"r.activity==={q(t)}")[0]["segs"] != [{"sec": 1200, **{k: float(v) for k, v in kv.items()}}]:
                bad_t.append(t)
        check("其他 8 種有氧都存得進去、數字一樣（阻力 0 也算有填）", not bad_t, bad_t)

        # 重訓表單的「上次」不會抓到有氧的同名紀錄
        click("#btn-new")
        wait_view("form")
        js("(()=>{const s=document.getElementById('f-equipment'); s.append(new Option('拳擊有氧','拳擊有氧')); s.value='拳擊有氧'; s.dispatchEvent(new Event('change')); return 1})()")
        check("重訓的「上次」不會抓到同名的有氧紀錄", "12 kg" in text("#last-time"), text("#last-time"))
        js("document.getElementById('btn-cancel').click()")
        confirm_ok()
        wait_view("home")

        # ---------- 過往紀錄 ----------
        more = [("t1", "2026-02-15T07:00", [{"sec": 1770, "dist": 5, "incline": 1, "speed": 10.2}], 131), ("t2", "2026-02-22T07:00", [{"sec": 1650, "dist": 5, "incline": 1, "speed": 11}], None),
                ("t3", "2026-02-22T18:00", [{"sec": 3600, "dist": 8, "incline": 0}], 142)]
        js("(async()=>{const db=await import('./js/db.js'); for(const [id,date,segs,hr] of " + json.dumps(more)
           + ") await db.saveRecord({id,kind:'cardio',activity:'treadmill',date,equipment:'室內跑步機',bodyPart:'有氧',segs,stroke:null,hr,kcal:null,note:'',photoIds:[],ai:null,createdAt:1,updatedAt:1}); return 1})()")
        open_tab("equip")
        rows = js("[...document.querySelectorAll('#hist-equip .item')].map(b=>[b.querySelector('.eq-name').textContent, b.querySelector('.w').textContent])")
        check("照項目：重訓、有氧排在一起，「划船機」重訓和有氧分成兩項", ["室內跑步機", "8 公里"] in rows and ["划船機（有氧）", "5000 公尺"] in rows and ["划船機", "40 kg"] in rows
              and [n for n, _ in rows].count("拳擊有氧") == 2 and [xss, "1 分"] in rows, rows)
        check("名稱裡的 HTML 沒有被執行", js("window.__x") is None)
        click("#hist-kind button[data-kind=cardio]")
        n_c = js("[...document.querySelectorAll('#hist-equip .item')].map(b=>b.dataset.name)")
        pg.shot(os.path.join(OUT, "13_照項目_有氧.png"))
        click("#hist-kind button[data-kind=lift]")
        n_l = js("[...document.querySelectorAll('#hist-equip .item')].map(b=>b.dataset.name)")
        check("只看有氧 13 項、只看重訓 2 項", len(n_c) == 13 and all(x.startswith("cardio:") for x in n_c) and n_l == ["拳擊有氧", ROW], [n_c, n_l])
        click("#hist-kind button[data-kind='']")
        click("#hist-equip .item[data-name='cardio:treadmill:']")
        wait_view("machine")
        bests = js("[...document.querySelectorAll('#m-bests > div')].map(d=>d.textContent)")
        check("跑步機：最遠 8 公里、最快 5:30／公里，寫第一次做到的日期", len(bests) == 2 and bests[0].startswith("最遠8 公里") and "2月22日" in bests[0]
              and bests[1].startswith("最快5:30／公里") and not shown("#m-best-box"), bests)
        chips = js("[...document.querySelectorAll('#m-metrics button')].map(b=>b.textContent)")
        check("折線圖可以切換：配速、距離、時間、坡度、速度、心率、熱量，先看配速", chips == ["配速", "距離", "時間", "坡度", "速度", "心率", "熱量"]
              and text("#m-metrics button.on") == "配速", chips)

        def dots():
            return js("[...document.querySelectorAll('#m-chart .hc-dot:not(.hc-on)')].map(c=>+c.getAttribute('cy'))")

        ys = dots()
        check("配速圖：一天一點、同一天取最快、越快畫越高（7:04 最低、5:30 最高）", len(ys) == 4 and ys[1] == max(ys) and ys[3] == min(ys) and "往上越快" in text("#m-chart-note"), [ys, text("#m-chart-note")])
        ax = js("[...document.querySelectorAll('#m-chart .hc-axis:not(.hc-date)')].map(t=>t.textContent)")
        check("配速圖的直軸寫分:秒", all(re.fullmatch(r"\d+:\d\d", x) for x in ax[:-1]) and ax[-1] == "每公里", ax)
        check("先顯示最近一天：5:30／公里", "5:30／公里" in text("#m-readout") and "2月22日" in text("#m-readout"), text("#m-readout"))
        pg.shot(os.path.join(OUT, "14_跑步機_配速.png"))
        js("(()=>{const s=document.querySelector('#m-gears select[data-gear=incline]'); s.value='1'; s.dispatchEvent(new Event('change')); return 1})()")
        ys = dots()
        check("只看坡度 1：換檔位那筆只算坡度 1 的那段（10 分 1.5 公里＝6:40）", len(ys) == 4 and "只算這個檔位" in text("#m-chart-note"), [ys, text("#m-chart-note")])
        js("(()=>{const e=document.querySelector('#m-chart svg'); for(let i=0;i<2;i++) e.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft'})); return 1})()")
        check("只看坡度 1：2 月 8 日是 6:40", "6:40／公里" in text("#m-readout") and "2月8日" in text("#m-readout"), text("#m-readout"))
        click("#m-metrics button[data-id=hr]")
        check("只看坡度 1 的心率：只算整筆都是坡度 1 的（2 天）", len(dots()) == 2 and "整筆" in text("#m-chart-note"), [dots(), text("#m-chart-note")])
        js("(()=>{const s=document.querySelector('#m-gears select[data-gear=incline]'); s.value=''; s.dispatchEvent(new Event('change')); return 1})()")
        bad_m = []
        for m in js("[...document.querySelectorAll('#m-metrics button')].map(b=>b.dataset.id)"):
            click(f"#m-metrics button[data-id={m}]")
            n = len(dots())
            if n != {"rate": 4, "amount": 4, "time": 4, "incline": 4, "speed": 4, "hr": 3, "kcal": 0}[m] or (m == "kcal") != ("只有 1 天" in text("#m-chart-note")):
                bad_m.append([m, n, text("#m-chart-note")])
        check("每種數字都畫得出來；熱量只有 1 天，不畫線、寫明原因", not bad_m, bad_m)
        tags = js("Object.fromEntries([...document.querySelectorAll('#m-list .item')].filter(b=>b.querySelector('.best')).map(b=>[b.dataset.id,[...b.querySelectorAll('.best')].map(e=>e.textContent).join()]))")
        check("每次的紀錄：標出最遠、最快那筆", tags == {"t3": "最遠", "t2": "最快"}, tags)
        js("[...document.querySelectorAll('#m-list .item')].find(b=>b.textContent.includes('2月8日')).click(); 1")
        wait_view("detail")
        dl = js("[...document.querySelectorAll('#d-cardio dt')].map(d=>[d.textContent,d.nextSibling.textContent])")
        check("單筆內容：時間、配速、每一段、照片", text("#d-weight") == "2.9 公里" and dl == [["時間", "20 分 30 秒"], ["平均配速", "7:04／公里"],
              ["第 1 段", "10 分 · 1.5 公里 · 坡度 1、速度 9"], ["第 2 段", "10 分 30 秒 · 1.4 公里 · 坡度 5、速度 8"]]
              and js("document.querySelectorAll('#d-photos img').length") == 1, dl)
        pg.shot(os.path.join(OUT, "15_有氧單筆.png"))
        click("#btn-edit")
        check("修改有氧：回到有氧表單，每段和照片都帶回來", wait_view("cardio") and text("#title") == "修改有氧" and text("#c-types button.on") == "室內跑步機"
              and js("[...document.querySelectorAll('#c-segs .c-seg')].map(b=>[...b.querySelectorAll('input')].map(i=>i.value))") == kept
              and js("document.querySelectorAll('#c-photo-strip .thumb').length") == 1)
        seg_set(2, min="11", sec="0")
        click("#btn-back")
        wait("!document.getElementById('modal').hidden", 5)
        check("改到一半按返回：先問要不要離開", shown("#modal"))
        click("#modal-cancel")
        click("#btn-c-save")
        check("修改後存檔：回到單筆內容，數字更新", wait_view("detail") and "21 分" in text("#d-cardio"), text("#d-cardio"))
        click("#btn-back")
        check("返回：回到跑步機那頁", wait_view("machine") and "室內跑步機" in text("#m-head"))
        click("#m-list .item[data-id=t2]")
        wait_view("detail")
        click("#btn-delete")
        confirm_ok()
        check("刪掉最快那筆：最快重算成 5:54／公里", wait_view("machine") and "5:54／公里" in text("#m-bests"), text("#m-bests"))
        open_tab("date")
        rows = js("[...document.querySelectorAll('#list .item')].map(b=>b.textContent)")
        check("照日期：有氧和重訓都在，有氧寫時間和配速", len(rows) == len(recs()) and any("游泳" in x and "蛙式" in x and "1000 公尺" in x for x in rows)
              and any("40 kg" in x for x in rows), rows[:3])
        check("重訓的舊紀錄一字不差", recs("r.kind!=='cardio'") == lift0)

        # ---------- 備份 ----------
        before = recs()
        res = json.loads(js("""(async()=>{
          const db=await import('./js/db.js'), bk=await import('./js/backup.js');
          const dump=async()=>JSON.stringify(await db.listRecords());
          const f=(o)=>new File([JSON.stringify(o)],'b.json',{type:'application/json'});
          const {blob}=await bk.buildBackupFile(); const data=JSON.parse(await blob.text());
          const all=await dump();
          const bad=structuredClone(data); bad.records.find(r=>r.kind==='cardio').segs[0].sec=null;
          let err=''; try{ await bk.importBackupFile(f(bad)); }catch(e){ err=e.message; }
          const same1=(await dump())===all;
          for(const r of await db.listRecords()) await db.deleteRecord(r.id);
          const empty=(await db.listRecords()).length;
          const n=await bk.importBackupFile(f(data));
          const back=await dump(); const photos=(await db.getPhotosOf(data.photos[0].recordId)).length;
          const lift={...data, version:1, records:data.records.filter(r=>!r.kind), photos:[]};
          const old=await bk.importBackupFile(f(lift));
          return JSON.stringify({version:data.version, err, same1, empty, n, back, photos, old});})()"""))
        res["same2"] = json.loads(res.pop("back")) == before  # 欄位順序不算
        check("備份含有氧：檔案標版本 2；匯出、清空、再匯入，每筆和照片都一樣", res["version"] == 2 and res["empty"] == 0 and res["same2"] and res["n"]["count"] == len(before) and res["photos"] == 1, res)
        check("備份裡有一筆有氧壞掉：整批不匯入、資料沒變", "整批沒有匯入" in res["err"] and res["same1"], res["err"])
        check("舊版（版本 1、只有重訓）的備份檔照樣能匯入", res["old"]["count"] == 2, res["old"])

        # 小螢幕（iPhone SE 寬 320）：不會左右溢出
        pg.cmd("Emulation.setDeviceMetricsOverride", width=320, height=568, deviceScaleFactor=2, mobile=True)
        wide = {}
        open_tab("equip")
        wide["照項目"] = js("document.documentElement.scrollWidth")
        click("#hist-equip .item[data-name='cardio:rower:']")
        wait_view("machine")
        pg.pump(0.2)
        wide["單項"] = js("document.documentElement.scrollWidth")
        go_home()
        wide["主畫面"] = js("document.documentElement.scrollWidth")
        click("#btn-new-cardio")
        wait_view("cardio")
        for t in ("treadmill", "swim", "other", "elliptical"):
            pick_type(t)
            wide[t] = js("document.documentElement.scrollWidth")
        for t in CARDIO:  # 「怎麼操作」和常見錯誤也不能撐寬
            pick_type(t)
            click("#btn-guide-mistakes")
            wide[f"{t}（常見錯誤）"] = js("document.documentElement.scrollWidth")
        check("小螢幕（寬 320）有氧的每個畫面都不會左右溢出", all(v <= 320 for v in wide.values()), wide)
        pg.shot(os.path.join(OUT, "16_有氧_小螢幕.png"))
        # 11 種有氧逐項點過：縮圖、人體小圖、動畫、錯誤示範、出處
        per = []
        for m in CARDIO:
            pick_type(m)
            bad = guide_ok(m)
            aria = js("document.getElementById('guide-stage').getAttribute('aria-label')")
            if "用力 2 秒" in aria or (MOTIONS[m].get("pace") or "連續動作") not in aria:
                bad.append(["動畫的說明不對", aria])
            if not wait("(()=>{const i=document.querySelector('#guide-muscles .gm-body'); return !!i && i.complete && i.naturalWidth > 0})()", 5):
                bad.append("人體小圖沒出現")
            if ("座椅" in text("#guide-note")) == (MOTIONS[m].get("machine") is False):
                bad.append(["一般動作要點那行不對", text("#guide-note")])
            if not js(f"(()=>{{const i=document.querySelector('#c-types button[data-id={m}] img'); return !!i && i.naturalWidth > 0}})()"):
                bad.append("項目按鈕沒有縮圖")
            d, dose = DOSE[m], text("#guide-dose")
            want_t = f"練多久、{d['gear']}怎麼調" if d.get("gear") else "練多久、強度怎麼抓"
            links = js("[...document.querySelectorAll('#guide-dose > .mk-src a')].map(a=>a.href)")
            if not shown("#guide-dose") or text("#guide-dose .dose-title") != want_t or not all(x in dose for x in
                    d["time"] + d.get("set", []) + d["adjust"]) or links != [SOURCES[i]["url"] for i in d["src"]]:
                bad.append(["練多久、怎麼調那塊不對", text("#guide-dose .dose-title"), links])
            if bad:
                per.append([m, bad])
        check(f"有氧逐項點過：縮圖、人體小圖、正確動畫、錯誤示範張數、出處都對（{len(CARDIO)} 種）", not per, per)
        pick_type("rower")
        check("划船機：寫第一次划 3～5 分鐘、風門先設 3 到 5、風門不是強度", all(x in text("#guide-dose") for x in ("第一次划 3～5 分鐘", "先設 3 到 5", "風門不是強度")), text("#guide-dose")[:200])
        n_gear = js("document.querySelectorAll('#guide-dose .dose-more li').length")
        check("「暖身、心率、怎麼慢慢加」先收起來，點了才打開", not js("document.querySelector('#guide-dose .dose-more').open"))
        click("#guide-dose .dose-more summary")
        check("點開看得到心率、暖身、檔位怎麼試和出處", js("document.querySelector('#guide-dose .dose-more').open") and all(x in text("#guide-dose .dose-more") for x in ("220 減年齡", "暖身", "一次加一格", "出處：")))
        pg.pump(0.2)
        check("小螢幕點開「怎麼慢慢加」也不會左右溢出", js("document.documentElement.scrollWidth") <= 320)
        pick_type("swim")
        check("游泳：看呼吸判斷，不寫心率、不寫檔位怎麼試", js("document.querySelectorAll('#guide-dose .dose-more li').length") == n_gear - 2
              and "看呼吸" in text("#guide-dose") and "220" not in text("#guide-dose") and "一次加一格" not in text("#guide-dose"))
        pick_type("walk_hike")
        check("健走：有心率，沒有檔位怎麼試", js("document.querySelectorAll('#guide-dose .dose-more li').length") == n_gear - 1 and "一次加一格" not in text("#guide-dose"))
        week0 = js("document.querySelector('#c-week').open")
        click("#c-week summary")
        check("一週總量只放在項目下面一次，點了才打開，附出處", not week0 and all(x in text("#c-week") for x in ("150～300 分鐘", "全部加起來", "出處："))
              and js("document.querySelector('#c-week').open") and "150～300" not in text("#guide-dose"))
        pick_type("other")
        check("「其他」沒有示意圖，不顯示「怎麼操作」", not shown("#guide"))
        pg.cmd("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=3, mobile=True)
        click("#btn-back")
        confirm_ok()
        wait_view("home")

    def test_history():
        """過往紀錄：會清空資料庫、放自己的假紀錄。"""
        # ---------- 12b. 過往紀錄（v1.6.0）：照項目、折線圖、月曆、照日期 ----------
        pg.clear_indexeddb(BASE)
        pg.open(URL)
        wait("window.__fitnessReady === true", 30)
        today = js("(()=>{const d=new Date(), p=n=>String(n).padStart(2,'0'); return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())}`})()")
        CH = "胸推機（HOIST Chest Press）"
        # (id, 日期時間, 器材, 部位, 重量, 單位, 組數)；腿推機有舊名稱、kg 和 lb 混用、同一天兩筆、跨年
        SEED = [("h1", "2025-12-28T09:00", "腿推機", "腿", 60, "kg", 3), ("h2", "2026-01-04T09:00", LEG, "腿", 64, "kg", 4),
                ("h3", "2026-01-04T09:20", LEG, "腿", 70, "kg", 2), ("h4", "2026-01-11T09:00", LEG, "腿", 160, "lb", 4),
                ("h5", "2026-01-18T09:00", LEG, "腿", 70, "kg", 4), ("h6", "2026-01-11T09:30", CH, "胸", 30, "kg", 4),
                ("h7", f"{today}T00:05", "壺鈴", "其他", 16, "kg", None), ("h8", "2026-01-05T08:00", "舊家的器材", "臀", 20, "kg", None)]
        js("(async()=>{const db=await import('./js/db.js'); let i=0; for(const [id,date,equipment,bodyPart,weight,unit,sets] of " + json.dumps(SEED)
           + ") await db.saveRecord({id,date,equipment,bodyPart,weight,unit,sets,note:'',photoIds:[],ai:null,createdAt:++i,updatedAt:i}); return i})()")
        before = js("(async()=>{const db=await import('./js/db.js'); return JSON.stringify(await db.listRecords())})()")

        def rows_of(sel):
            return js(f"[...document.querySelectorAll({q(sel + ' .item')})].map(b=>b.dataset.name||b.dataset.id)")

        def tap_mid(sel):
            js(f"document.querySelector({q(sel)}).scrollIntoView({{block:'center'}})")
            pg.pump(0.2)
            pg.tap(*pg.center(sel))
            pg.pump(0.2)

        click("#btn-history")
        wait_view("history")
        check("查看過往紀錄：先顯示「照項目」，只列做過的器材、最近做的在前、新舊名稱算同一台", text("#hist-tabs button.on") == "照項目"
              and rows_of("#hist-equip") == ["壺鈴", LEG, CH, "舊家的器材"], rows_of("#hist-equip"))
        legrow = js(f"[...document.querySelectorAll('#hist-equip .item')].find(b=>b.dataset.name==={q(LEG)}).textContent")
        check("照項目每列：中文名、品牌英文、上次日期和重量", all(x in legrow for x in ("腿推機", "HOIST Leg Press", "上次：", "1月18日", "70 kg")), legrow)
        check("照項目：有示意圖的放縮圖；清單裡沒有的器材放部位方塊（用紀錄的部位）",
              js(f"[...document.querySelectorAll('#hist-equip .item')].map(b=>b.querySelector('img.eq-thumb')?.getAttribute('src')||b.querySelector('.eq-part').textContent)")
              == ["illus/thumb/kettlebell_swing.svg", "illus/thumb/leg_press.svg", "illus/thumb/chest_press.svg", "臀"])
        pg.shot(os.path.join(OUT, "07_照項目.png"))
        js(f"[...document.querySelectorAll('#hist-equip .item')].find(b=>b.dataset.name==={q(LEG)}).click(); 1")
        wait_view("machine")
        check("單台器材：最重紀錄 160 lb（比 70 kg 重）、寫第一次做到的日期", text("#m-best") == "160 lb" and "1月11日" in text("#m-best-when"),
              [text("#m-best"), text("#m-best-when")])
        check("單台器材：列出每次（含舊名稱那筆），最新的在前，只有最重那筆標「最重」", rows_of("#m-list") == ["h5", "h4", "h3", "h2", "h1"]
              and js("[...document.querySelectorAll('#m-list .item')].filter(b=>b.querySelector('.best')).map(b=>b.dataset.id)") == ["h4"]
              and "共 5 筆" in text("#m-count"), rows_of("#m-list"))
        dots = js("document.querySelectorAll('#m-chart .hc-dot:not(.hc-on)').length")
        check("折線圖：一天一個點（5 筆、4 天）、同一天取最重、註明換算成 kg", dots == 4 and "換算成 kg" in text("#m-chart-note")
              and "取最重" in text("#m-chart-note"), [dots, text("#m-chart-note")])
        ys = js("[...document.querySelectorAll('#m-chart .hc-dot:not(.hc-on)')].map(c=>+c.getAttribute('cy'))")
        check("折線圖：高低對得上重量（60 < 70 = 70 < 160 lb）", ys[0] > ys[1] > ys[2] and abs(ys[1] - ys[3]) < 0.2, ys)
        check("折線圖：橫軸跨年時標年份", js("[...document.querySelectorAll('#m-chart .hc-date')].map(t=>t.textContent)")[:2] == ["2025/12/28", "2026/1/18"],
              js("[...document.querySelectorAll('#m-chart .hc-date')].map(t=>t.textContent)"))
        check("折線圖：先顯示最近一天的重量", "70 kg" in text("#m-readout") and "1月18日" in text("#m-readout"), text("#m-readout"))
        h0 = js("document.getElementById('m-readout').offsetHeight")
        js("document.querySelector('#m-chart svg').scrollIntoView({block:'center'})")
        pg.pump(0.2)
        pt = js("(()=>{const r=document.querySelectorAll('#m-chart .hc-dot:not(.hc-on)')[2].getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2]})()")
        pg.tap(*pt)
        pg.pump(0.2)
        check("點圖上的點：顯示那天的重量（原本的單位＋換算）、圖不會上下跳", "160 lb（約 72.57 kg）" in text("#m-readout") and "1月11日" in text("#m-readout")
              and js("document.getElementById('m-readout').offsetHeight") == h0, text("#m-readout"))
        js("document.querySelector('#m-chart svg').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft'})); 1")
        check("按左鍵：換到前一天，取那天最重的 70 kg × 2 組", "70 kg" in text("#m-readout") and "1月4日" in text("#m-readout") and "2 組" in text("#m-readout"), text("#m-readout"))
        pg.shot(os.path.join(OUT, "08_單台器材.png"))
        js("window.scrollTo(0, 200)")
        y0 = js("window.scrollY")
        click("#m-list .item[data-id=h2]")
        check("點其中一次：打開那筆紀錄的內容", wait_view("detail") and text("#d-weight") == "64 kg", text("#d-weight"))
        click("#btn-back")
        check("按返回：回到這台器材、捲回原本的位置", wait_view("machine") and text("#m-best") == "160 lb" and y0 > 0 and abs(js("window.scrollY") - y0) < 2,
              [y0, js("window.scrollY")])
        click("#m-list .item[data-id=h4]")
        wait_view("detail")
        click("#btn-delete")
        confirm_ok()
        check("刪掉最重那筆：回到這台器材，最重、筆數、圖都重算", wait_view("machine") and text("#m-best") == "70 kg" and "1月4日" in text("#m-best-when")
              and "共 4 筆" in text("#m-count") and "換算" not in text("#m-chart-note"), [text("#m-best"), text("#m-count"), text("#m-chart-note")])
        click("#btn-back")
        wait_view("history")
        click("#hist-equip .item[data-name=壺鈴]")
        wait_view("machine")
        check("只有 1 天紀錄的器材：不畫線、寫明原因", js("!document.querySelector('#m-chart svg')") and "2 天以上" in text("#m-chart-note")
              and not shown("#m-readout"), text("#m-chart-note"))
        click("#m-list .item")
        wait_view("detail")
        click("#btn-delete")
        confirm_ok()
        check("這台的紀錄全刪掉：回到照項目，那台不再列出", wait_view("history") and rows_of("#hist-equip") == [LEG, CH, "舊家的器材"], rows_of("#hist-equip"))

        click("#hist-tabs button[data-tab=cal]")
        ty, tm = int(today[:4]), int(today[5:7])
        check("月曆：先顯示這個月，不能再往後；沒練的月份寫「沒有紀錄」", text("#cal-title") == f"{ty}年{tm}月" and js("document.getElementById('cal-next').disabled")
              and ((ty, tm) == (2026, 1) or "沒有紀錄" in text("#cal-sum")), [text("#cal-title"), text("#cal-sum")])
        for _ in range((ty - 2026) * 12 + tm - 1):
            click("#cal-prev")
        days_on = js("[...document.querySelectorAll('#cal-grid button')].map(b=>b.dataset.day)")
        check("月曆 2026年1月：有練的日子標黃（4、5、11、18 日），先列最近那天做的", text("#cal-title") == "2026年1月"
              and days_on == ["2026-01-04", "2026-01-05", "2026-01-11", "2026-01-18"] and "練了 4 天" in text("#cal-sum")
              and rows_of("#cal-day") == ["h5"], [days_on, text("#cal-sum"), rows_of("#cal-day")])
        check("月曆：1 日排在週四那一欄", js("[...document.querySelectorAll('#cal-grid .cal-d, #cal-grid > span:not(.cal-wd)')].findIndex(e=>e.textContent==='1')") == 4)
        small = js("[...document.querySelectorAll('#cal-grid button, #cal-prev, #cal-next')].map(b=>{const r=b.getBoundingClientRect(); return [Math.round(r.width),Math.round(r.height)]}).filter(([w,h])=>w<40||h<44)")
        check("月曆：日期格子夠大、手指點得到", not small, small)
        tap_mid("#cal-grid button[data-day='2026-01-04']")
        check("點 1 月 4 日：列出那天做的 2 筆", rows_of("#cal-day") == ["h3", "h2"] and "1月4日" in text("#cal-day .day-head"), rows_of("#cal-day"))
        pg.shot(os.path.join(OUT, "09_月曆.png"))
        click("#cal-day .item[data-id=h3]")
        wait_view("detail")
        click("#btn-back")
        check("從月曆打開再返回：還在同一個月、同一天", wait_view("history") and shown("#hist-cal") and text("#cal-title") == "2026年1月"
              and rows_of("#cal-day") == ["h3", "h2"], [text("#cal-title"), rows_of("#cal-day")])
        click("#cal-prev")
        check("月曆往前到最早的月份就不能再往前", text("#cal-title") == "2025年12月" and js("document.getElementById('cal-prev').disabled")
              and rows_of("#cal-day") == ["h1"], text("#cal-title"))
        click("#hist-tabs button[data-tab=date]")
        check("照日期：保留原本的長清單，全部紀錄最新的在前", rows_of("#list") == ["h5", "h6", "h8", "h3", "h2", "h1"]
              and js("[...document.querySelectorAll('#list .day-head')].length") == 5, rows_of("#list"))
        after = js("(async()=>{const db=await import('./js/db.js'); return JSON.stringify(await db.listRecords())})()")
        check("看過往紀錄不會改到資料（只少了剛才刪掉的 2 筆）", json.loads(after) == [r for r in json.loads(before) if r["id"] not in ("h4", "h7")])
        go_home()
        click("#btn-history")
        wait_view("history")
        check("從主畫面再進來：回到「照項目」", text("#hist-tabs button.on") == "照項目" and shown("#hist-equip"))
        # 小螢幕（iPhone SE 寬 320）：不會左右溢出
        pg.cmd("Emulation.setDeviceMetricsOverride", width=320, height=568, deviceScaleFactor=2, mobile=True)
        wide = {}
        for t in ("equip", "cal", "date"):
            click(f"#hist-tabs button[data-tab={t}]")
            pg.pump(0.2)
            wide[t] = js("document.documentElement.scrollWidth")
        click("#hist-tabs button[data-tab=equip]")
        click("#hist-equip .item")
        wait_view("machine")
        pg.pump(0.2)
        wide["machine"] = js("document.documentElement.scrollWidth")
        check("小螢幕（寬 320）：過往紀錄、單台器材都不會左右溢出", all(w == 320 for w in wide.values()), wide)
        w0 = js("document.querySelector('#m-chart svg').getBoundingClientRect().width")
        pg.cmd("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=3, mobile=True)
        check("畫面變寬（轉方向）：折線圖跟著重畫", wait(f"+document.querySelector('#m-chart svg').getAttribute('width') > {w0} + 50", 5),
              [w0, js("document.querySelector('#m-chart svg').getAttribute('width')")])

    # ---------- 1. 啟動 ----------
    pg.open(URL)
    check("啟動完成", wait("window.__fitnessReady === true", 30))
    check("打開先到主畫面：「新增重訓」「新增有氧」「查看過往紀錄」三顆大按鈕，右上角有設定、沒有返回", view() == "view-home"
          and js("[...document.querySelectorAll('#view-home > .btn')].filter(b=>b.getClientRects().length).map(b=>b.textContent)")
          == ["＋ 新增重訓", "＋ 新增有氧", "查看過往紀錄"] and shown("#btn-settings") and not shown("#btn-back"), view())
    pg.shot(os.path.join(OUT, "01_主畫面.png"))
    click("#btn-history")
    check("還沒有紀錄時：過往紀錄寫「還沒有紀錄」，三頁都不放空的內容", wait_view("history") and shown("#list-empty") and items() == 0
          and not any(shown(f"#hist-{t}") for t in ("equip", "cal", "date")))
    click("#btn-back")
    check("按返回：回到主畫面", wait_view("home"), view())

    if PART == "anim":
        click("#btn-new")
        test_anim()
    if PART == "cardio":
        test_cardio()
    if PART == "history":
        test_history()
    if PART in ("anim", "history", "cardio"):
        check_errors()
        raise PartDone

    # ---------- 2. 新增：加照片、沒金鑰時按 AI ----------
    click("#btn-new")
    check("進入新增畫面", view() == "view-form")
    check("沒照片時 AI 按鈕不能按", js("document.getElementById('btn-ai').disabled"))
    pg.set_files("#in-album", [os.path.join(FIX, "label.jpg"), os.path.join(FIX, "stack.jpg")])
    check("加入 2 張照片", wait("document.querySelectorAll('#photo-strip .thumb').length === 2"))
    check("有照片後 AI 按鈕可以按", not js("document.getElementById('btn-ai').disabled"))
    click("#btn-ai")
    check("沒金鑰按 AI：提示去設定", wait("!document.getElementById('ai-status').hidden") and "金鑰" in text("#ai-status-text")
          and shown("#btn-ai-settings"), text("#ai-status-text"))
    http_count0 = http("GET", "/mock-api/last")["count"]
    check("沒金鑰時沒有送出請求", http_count0 == 0)

    # ---------- 3. 設定金鑰（從表單過去，回來表單還在） ----------
    click("#btn-ai-settings")
    # 開設定要先讀資料庫（非同步），等畫面切過去再檢查
    check("進入設定", wait("document.getElementById('view-settings').hidden === false", 5))
    set_val("#s-key", "abc123")
    click("#btn-key-save")
    check("不是 sk-ant- 開頭的金鑰不收", "不是 Claude API 金鑰" in text("#key-check-result"))
    set_val("#s-key", KEY)
    click("#btn-key-save")
    check("金鑰已儲存（畫面只顯示遮住的金鑰）", wait("document.getElementById('key-status').textContent.includes('…')")
          and KEY not in text("#key-status"), text("#key-status"))
    click("#btn-key-check")
    check("檢查金鑰（假 API）", wait("document.getElementById('key-check-result').textContent.includes('可以用')"), text("#key-check-result"))
    click("#btn-back")
    check("回到表單、照片還在", view() == "view-form" and js("document.querySelectorAll('#photo-strip .thumb').length") == 2)

    # ---------- 4. AI 辨識成功 ----------
    control("ok", AI_OK)
    click("#btn-ai")
    ok_ai = wait("document.getElementById('ai-status').classList.contains('ok')", 30)
    check("AI 辨識完成", ok_ai, text("#ai-status-text"))
    last = http("GET", "/mock-api/last")["last"] or {}
    body, hdr = last.get("body", {}), last.get("headers", {})
    content = (body.get("messages") or [{}])[0].get("content", [])
    imgs = [c for c in content if c.get("type") == "image"]
    check("請求：模型 claude-opus-5-5", body.get("model") == "claude-opus-5-5", body.get("model"))
    check("請求：2 張照片、JPEG、base64", len(imgs) == 2 and all(i["source"]["media_type"] == "image/jpeg" and len(i["source"]["data"]) > 1000 for i in imgs))
    check("請求：結構化輸出 json_schema＋effort medium",
          body.get("output_config", {}).get("format", {}).get("type") == "json_schema" and body.get("output_config", {}).get("effort") == "medium")
    check("請求：拒答備援 fallbacks=default＋beta 標頭", body.get("fallbacks") == "default"
          and "server-side-fallback-2026-07-01" in hdr.get("anthropic-beta", ""), hdr.get("anthropic-beta"))
    # SDK 1.x（API 版本 2026-10-21）把金鑰放在 Authorization: Bearer；舊版 SDK 用 x-api-key，兩種都算對
    check("請求：金鑰有帶、瀏覽器直連標頭", (hdr.get("authorization") == f"Bearer {KEY}" or hdr.get("x-api-key") == KEY)
          and hdr.get("anthropic-dangerous-direct-browser-access") == "true",
          {k: ("(金鑰)" if KEY in v else v) for k, v in hdr.items() if k.startswith(("x-", "anthropic", "authorization"))})
    check("請求：器材清單和偏好單位有送", any("器材清單" in c.get("text", "") and "kg" in c.get("text", "") for c in content if c.get("type") == "text"))
    check("AI 結果填進表單", val("#f-equipment") == LEG and val("#f-weight") == "64"
          and text("#f-bodypart button.on") == "腿" and text("#f-unit button.on") == "kg",
          [val("#f-equipment"), val("#f-weight"), text("#f-bodypart button.on"), text("#f-unit button.on")])
    check("顯示判斷方式和費用估算", "140 LBS" in text("#ai-status-text") and "US$" in text("#ai-status-text"))
    check("AI 填好器材：表單上的器材按鈕也換成那台（名稱、縮圖）", "腿推機" in text("#ep-name")
          and js("(document.querySelector('#ep-thumb img.eq-thumb')||{}).getAttribute?.('src')") == "illus/thumb/leg_press.svg",
          [text("#btn-equip-pick")])
    pg.shot(os.path.join(OUT, "02_AI填好.png"))

    # ---------- 5. 儲存、清單、重開還在 ----------
    click("#sets-plus"); click("#sets-plus"); click("#sets-plus"); click("#sets-plus")
    set_val("#f-note", "<img src=x onerror=\"window.__xss=1\">最後一組很吃力")
    click("#btn-save")
    check("儲存後回到主畫面", wait_view("home"), view())
    open_tab("date")
    check("照日期清單有 1 筆", items() == 1 and shown("#list .item"))
    row = text("#list .item")
    check("清單顯示器材、重量、組數", "腿推機" in row and "64 kg" in row and "4 組" in row, row)
    check("清單縮圖有載入", wait("!!document.querySelector('#list .item .pic img')"))
    pg.shot(os.path.join(OUT, "03_清單.png"))
    pg.open(URL)
    wait("window.__fitnessReady === true", 30)
    open_tab("date")
    check("重新整理後紀錄還在", items() == 1)

    # ---------- 6. 單筆內容、XSS ----------
    click("#list .item")
    check("單筆內容", wait("document.getElementById('view-detail').hidden === false", 5)
          and text("#d-equipment") == LEG and text("#d-weight") == "64 kg", [view(), text("#d-equipment"), text("#d-weight")])
    check("單筆有 2 張照片", wait("document.querySelectorAll('#d-photos img').length === 2"))
    check("備註當純文字顯示（沒有被當成程式執行）", "<img" in text("#d-note") and js("!document.querySelector('#d-note img') && !window.__xss"))
    check("顯示 AI 當時的判斷", "AI 當時判斷" in text("#d-ai"))
    pg.shot(os.path.join(OUT, "04_單筆內容.png"))

    # ---------- 7. 修改 ----------
    click("#btn-edit")
    wait("document.getElementById('view-form').hidden === false && document.querySelectorAll('#photo-strip .thumb').length === 2", 5)
    check("修改畫面帶入原資料", view() == "view-form" and val("#f-weight") == "64" and val("#f-sets") == "4"
          and js("document.querySelectorAll('#photo-strip .thumb').length") == 2)
    click("#photo-strip .thumb .remove")
    set_val("#f-weight", "70")
    click("#btn-save")
    check("修改後重量 70 kg、照片剩 1 張", wait("document.getElementById('d-weight').textContent === '70 kg'")
          and wait("document.querySelectorAll('#d-photos img').length === 1"))
    click("#btn-back")
    check("單筆內容按返回：回到原本那一頁（照日期），重量已更新", wait_view("history") and shown("#hist-date") and "70 kg" in text("#list .item"), text("#list .item"))
    go_home()

    # ---------- 8. 驗證、部位篩選器材、部位自動帶、上次重量提示 ----------
    click("#btn-new")
    click("#btn-save")
    check("沒選器材不能存", "器材" in text("#form-error"), text("#form-error"))
    check("部位排在器材上面", js("!!(document.getElementById('f-bodypart').compareDocumentPosition("
                                 "document.getElementById('f-equipment')) & Node.DOCUMENT_POSITION_FOLLOWING)"))
    check("新增時部位是「全部」、選單列全部內建器材", text("#f-bodypart button.on") == "全部"
          and sorted(opts()) == sorted(n for n, _ in PRESET), [text("#f-bodypart button.on"), len(opts())])
    click("#f-bodypart button[data-part='腿']")
    check("點「腿」：選單只列腿的器材、還保留「新增器材」", sorted(opts()) == sorted(part_of("腿")) and val("#f-equipment") == ""
          and js("!!document.querySelector('#f-equipment option[value=\"__new__\"]')"), opts())
    pg.shot(os.path.join(OUT, "02b_部位篩選器材.png"))
    check("選單按品牌分組（腿・HOIST／Matrix／Hammer Strength／通用）",
          js("[...document.querySelectorAll('#f-equipment optgroup')].map(g=>g.label).join('|')")
          == "腿・HOIST|腿・Matrix|腿・Hammer Strength|腿・通用",
          js("[...document.querySelectorAll('#f-equipment optgroup')].map(g=>g.label)"))
    set_val("#f-equipment", LEG)
    check("在「腿」選到腿推機", val("#f-equipment") == LEG and text("#f-bodypart button.on") == "腿")
    check("顯示上次同器材的重量", shown("#last-time") and "70 kg × 4 組" in text("#last-time"), text("#last-time"))
    lt = js("(()=>{const b=document.getElementById('last-time'), w=b.querySelector('.lt-what'), c=getComputedStyle(b);"
            "return {border:c.borderTopColor, width:c.borderTopWidth, size:w?getComputedStyle(w).fontSize:'', what:w?w.textContent:'',"
            "anim:c.animationName, flash:b.classList.contains('flash')}})()")
    check("上次提示很顯眼：黃框、重量組數用大字", lt["border"] == "rgb(255, 201, 40)" and lt["width"] == "2px"
          and float(lt["size"].rstrip("px") or 0) >= 22 and lt["what"] == "70 kg × 4 組", lt)
    check("上次提示出現時會閃", lt["flash"] and lt["anim"] == "last-flash", lt)
    pg.cmd("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    check("手機開「減少動態效果」時不閃", js("getComputedStyle(document.getElementById('last-time')).animationName") == "none")
    pg.cmd("Emulation.setEmulatedMedia", features=[])
    js("window.__csp=[]; document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective+' '+e.blockedURI)); 1")
    check("選器材後顯示操作說明：動畫示意圖、4 點要點、註明以機台為準", wait(
        "!document.getElementById('guide').hidden && !!document.querySelector('#guide-stage svg animate')", 5)
          and not shown("#guide-img") and shown("#guide-stage svg")
          and text("#guide-title") == "腿推" and js("document.querySelectorAll('#guide-tips li').length") == 4
          and shown("#guide-note") and js("document.getElementById('guide-stage').getAttribute('aria-label')").startswith("腿推機示意圖")
          and "動畫" in js("document.getElementById('guide-stage').getAttribute('aria-label')"),
          [text("#guide-title"), js("document.getElementById('guide-stage').innerHTML.slice(0,80)")])
    t0 = js("document.querySelector('#guide-stage svg').getCurrentTime()")
    pg.pump(0.6)
    t1 = js("document.querySelector('#guide-stage svg').getCurrentTime()")
    check("動畫會動（一直循環播）", not js("document.querySelector('#guide-stage svg').animationsPaused()") and t1 > t0, [t0, t1])
    check("放進畫面的動畫沒有程式、連結、內嵌樣式", js(
        "(()=>{const s=document.getElementById('guide-anim'); return !s.querySelector('svg script, svg foreignObject, svg image, svg style, svg a')"
        " && ![...s.querySelectorAll('svg, svg *')].some(n=>[...n.attributes].some(a=>/^on|href$|^style$|^class$/i.test(a.name)))})()"))
    js("document.getElementById('guide').scrollIntoView({block:'start'})")
    pg.shot(os.path.join(OUT, "02c_操作說明_動畫.png"))
    click("#btn-guide-pause")
    ta = js("document.querySelector('#guide-stage svg').getCurrentTime()")
    pg.pump(0.5)
    tb = js("document.querySelector('#guide-stage svg').getCurrentTime()")
    check("按「暫停」：動畫停在當下那一格、按鈕變「▶ 播放」", js("document.querySelector('#guide-stage svg').animationsPaused()")
          and abs(tb - ta) < 0.01 and text("#btn-guide-pause") == "▶ 播放", [ta, tb, text("#btn-guide-pause")])
    click("#btn-guide-pause")
    check("再按「播放」：繼續動", not js("document.querySelector('#guide-stage svg').animationsPaused()")
          and text("#btn-guide-pause") == "⏸ 暫停")
    click("#btn-guide-mistakes")
    mk = js("(()=>[...document.querySelectorAll('#guide-mistakes .mistake')].map(s=>({head:s.querySelector('.mk-head').textContent,"
            "what:s.querySelector('.mk-what').textContent, svg:!!s.querySelector('.mk-stage svg animate'),"
            "src:(s.querySelector('.mk-src')||{}).textContent||'', links:[...s.querySelectorAll('.mk-src a')].map(a=>[a.href,a.target,a.rel])})))()")
    check("按「⚠ 常見錯誤」：正確動畫收起、出現 2 個錯誤示範（① 受傷、② 效果），按鈕變「看正確動作」",
          wait("document.querySelectorAll('#guide-mistakes .mk-stage svg').length === 2", 5)
          and not shown("#guide-stage") and shown("#guide-mistakes") and len(mk) == 2
          and mk[0]["head"].startswith("①") and "受傷" in mk[0]["head"] and mk[1]["head"].startswith("②")
          and "鎖死" in mk[0]["what"] and "一小段" in mk[1]["what"] and "看正確動作" in text("#btn-guide-mistakes"), mk)
    mk = js("(()=>[...document.querySelectorAll('#guide-mistakes .mistake')].map(s=>({svg:!!s.querySelector('.mk-stage svg animate'),"
            "src:(s.querySelector('.mk-src')||{}).textContent||'', general:!!s.querySelector('.tag-general'),"
            "links:[...s.querySelectorAll('.mk-src a')].map(a=>[a.href,a.target,a.rel])})))()")
    check("錯誤示範有動畫；① 寫出處 ACE（附原文連結、另開新頁），② 標「一般原則」",
          all(x["svg"] for x in mk) and "出處：ACE" in mk[0]["src"] and not mk[0]["general"]
          and mk[0]["links"] and mk[0]["links"][0][0].startswith("https://www.acefitness.org/") and mk[0]["links"][0][1] == "_blank"
          and "noopener" in mk[0]["links"][0][2] and mk[1]["general"] and "一般原則" in mk[1]["src"], mk)
    js("document.getElementById('guide').scrollIntoView({block:'start'})")
    pg.shot(os.path.join(OUT, "02d_常見錯誤.png"))
    click("#btn-guide-mistakes")
    check("再按一次：回到正確動作", shown("#guide-stage svg") and not shown("#guide-mistakes") and text("#btn-guide-mistakes") == "⚠ 常見錯誤")
    # 瀏覽器在下一次畫面更新時才通知「減少動態效果」改了；測試用的無畫面 Chrome 在畫面沒變化時可能不更新畫面，
    # 通知就不會來（12-24 新舊版都偶爾沒到）。先讓畫面每一格都更新，再最多等 3 秒
    js("window.__tick = true; (function f(){ if (window.__tick) requestAnimationFrame(f); })(); 1")
    pg.cmd("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    rm_state = "({mm: matchMedia('(prefers-reduced-motion: reduce)').matches, ev: window.__mq, now: Math.round(performance.now()),"\
               " paused: document.querySelector('#guide-stage svg').animationsPaused(), btn: document.getElementById('btn-guide-pause').textContent,"\
               " animHidden: document.getElementById('guide-anim').hidden, stageHidden: document.getElementById('guide-stage').hidden,"\
               " svgs: document.querySelectorAll('#guide-anim svg').length})"
    check("手機開「減少動態效果」：動畫停住不自己動", wait("document.querySelector('#guide-stage svg').animationsPaused()", 3)
          and text("#btn-guide-pause") == "▶ 播放", js(rm_state))
    set_val("#f-equipment", "")
    set_val("#f-equipment", LEG)
    still = None
    check("「減少動態效果」時重新選器材：一出現就停在代表性的那一格", wait("!!document.querySelector('#guide-stage svg')", 5)
          and (still := js("(()=>{const s=document.querySelector('#guide-stage svg'); return [s.animationsPaused(), s.getCurrentTime(), +s.getAttribute('data-still')]})()"))[0]
          and abs(still[1] - still[2]) < 0.05, still)
    pg.cmd("Emulation.setEmulatedMedia", features=[])
    check("關掉「減少動態效果」：動畫恢復播放", wait("!document.querySelector('#guide-stage svg').animationsPaused()", 3))
    js("window.__tick = false; 1")
    # 內收機：① 找不到權威來源（只放一般提醒、不畫錯誤動畫），② 一般原則
    click("#f-bodypart button[data-part='']")
    set_val("#f-equipment", BY_MOTION["adductor"])
    click("#btn-guide-mistakes")
    ad = js("(()=>[...document.querySelectorAll('#guide-mistakes .mistake')].map(s=>({what:s.querySelector('.mk-what').textContent,"
            "why:s.querySelector('.mk-why').textContent, stage:!!s.querySelector('.mk-stage'), src:!!s.querySelector('.mk-src'),"
            "general:!!s.querySelector('.tag-general')})))()")
    check("內收機：① 找不到權威來源，只放一般提醒、沒有錯誤動畫；② 有錯誤動畫、標「一般原則」",
          wait("document.querySelectorAll('#guide-mistakes .mk-stage svg').length === 1", 5) and len(ad) == 2
          and "找不到權威來源" in ad[0]["what"] and ad[0]["why"].startswith("一般提醒") and not ad[0]["stage"] and not ad[0]["src"]
          and ad[1]["stage"] and ad[1]["general"], ad)
    js("document.getElementById('guide').scrollIntoView({block:'start'})")
    pg.shot(os.path.join(OUT, "02e_常見錯誤_內收機.png"))
    # 動畫檔讀不到時（例如網路斷掉又沒快取）：改放靜態圖（要在逐台點過之前測，App 讀過的圖會記住、不再抓）
    js("window.__realFetch = window.fetch; window.fetch = (u, ...r) => String(u).includes('illus/anim/pec_fly.svg')"
       " ? Promise.reject(new Error('測試：讀不到')) : window.__realFetch(u, ...r); 1")
    click("#f-bodypart button[data-part='']")
    set_val("#f-equipment", "")
    set_val("#f-equipment", BY_MOTION["pec_fly"])
    check("動畫檔讀不到時：改放靜態圖", wait("(()=>{const i=document.querySelector('#guide-stage img'); return !!i && i.complete && i.naturalWidth>0"
                                         " && i.getAttribute('src')==='illus/pec_fly.svg'})()", 5),
          js("document.getElementById('guide-stage').innerHTML.slice(0,120)"))
    js("window.fetch = window.__realFetch; 1")
    if PART == "all":
        test_anim()

    click("#f-bodypart button[data-part='']")
    set_val("#f-equipment", LEG)
    check("動畫、錯誤示範都沒有被 CSP 擋", js("window.__csp.length") == 0, js("window.__csp"))
    yt = js("(()=>{const a=document.getElementById('guide-yt'); return [a.href, a.target, a.rel]})()")
    check("YouTube 搜尋連結：用品牌＋英文名稱、另開新頁", yt[0].startswith("https://www.youtube.com/results?search_query=")
          and "HOIST%20Leg%20Press" in yt[0] and yt[1] == "_blank" and "noopener" in yt[2], yt)
    js("document.getElementById('guide').scrollIntoView({block:'center'})")
    pg.shot(os.path.join(OUT, "02c_操作說明.png"))
    js("window.scrollTo(0,0)")
    click("#f-bodypart button[data-part='胸']")
    check("改點「胸」：腿推機被清掉、選單只列胸、上次重量提示收起", val("#f-equipment") == ""
          and sorted(opts()) == sorted(part_of("胸")) and not shown("#last-time"), [val("#f-equipment"), opts()])
    check("器材清掉後操作說明收起", not shown("#guide"))
    click("#f-bodypart button[data-part='']")
    check("點「全部」：選單列回全部器材", sorted(opts()) == sorted(n for n, _ in PRESET), len(opts()))
    set_val("#f-equipment", LEG)
    check("在「全部」直接選器材：部位自動帶「腿」、選單跟著只列腿", text("#f-bodypart button.on") == "腿"
          and val("#f-equipment") == LEG and sorted(opts()) == sorted(part_of("腿")), [text("#f-bodypart button.on"), opts()])
    # 新增器材時再點部位：輸入框留著，新器材歸到剛點的部位
    set_val("#f-equipment", "__new__")
    set_val("#f-new-equipment", "臀橋架")
    click("#f-bodypart button[data-part='臀']")
    check("輸入新器材時點部位：輸入框和字都還在", shown("#new-equip-row") and val("#f-new-equipment") == "臀橋架"
          and val("#f-equipment") == "__new__" and sorted(opts()) == sorted(part_of("臀")), opts())
    check("選「新增器材」時不顯示操作說明", not shown("#guide"))
    click("#btn-add-equip")
    wait("document.getElementById('f-equipment').value === '臀橋架'", 5)  # 加入要先存資料庫（非同步）
    check("新器材加進「臀」並選到它", val("#f-equipment") == "臀橋架" and text("#f-bodypart button.on") == "臀"
          and sorted(opts()) == sorted(part_of("臀") + ["臀橋架"]), [val("#f-equipment"), opts()])
    check("自己新增的器材：沒有示意圖，只給 YouTube 搜尋（用中文名稱）", shown("#guide") and not shown("#guide-img")
          and not shown("#guide-tips") and not shown("#guide-video")
          and "%E8%87%80%E6%A9%8B%E6%9E%B6" in js("document.getElementById('guide-yt').href"),
          js("document.getElementById('guide-yt').href"))
    click("#f-bodypart button[data-part='胸']")
    set_val("#f-equipment", "胸推機")
    check("改點「胸」後選胸推機", val("#f-equipment") == "胸推機" and text("#f-bodypart button.on") == "胸")
    click("#btn-save")
    check("沒填重量不能存", "重量" in text("#form-error"), text("#form-error"))
    set_val("#f-weight", "30")
    set_val("#f-sets", "0")
    click("#btn-save")
    check("組數 0 不能存", "組數" in text("#form-error"), text("#form-error"))
    set_val("#f-sets", "")
    click("#f-unit button[data-unit=lb]")
    click("#btn-save")
    wait_view("home")
    open_tab("date")
    check("胸推機 30 lb 存好（2 筆）", items() == 2 and "30 lb" in text("#list"))
    go_home()

    # ---------- 8c. 器材清單（v1.5.0）：按「器材」開清單，每台有示意圖縮圖、人體小圖、練哪裡 ----------
    MOTION_OF = {e["name"]: e.get("motion") for e in _eq}

    def sheet_rows():
        return js("(()=>[...document.querySelectorAll('#equip-list .eq-row')].map(b=>({v:b.dataset.value,"
                  "thumb:(b.querySelector('img.eq-thumb')||{getAttribute(){return ''}}).getAttribute('src'),"
                  "body:(b.querySelector('img.eq-body')||{getAttribute(){return ''}}).getAttribute('src'),"
                  "part:(b.querySelector('.eq-part')||{}).textContent||'', name:b.querySelector('.eq-name').textContent,"
                  "sub:(b.querySelector('.eq-sub')||{}).textContent||'', muscle:(b.querySelector('.eq-muscle')||{}).textContent||'',"
                  "on:b.classList.contains('on')})))()")

    def want_muscle(m):
        return f"練：{'、'.join(n[0] for n in MUSC[m]['names'])}" if m in MUSC else ""

    click("#btn-new")
    check("器材欄改成按鈕（原本的下拉選單藏起來），沒選時寫「請選擇器材…」", shown("#btn-equip-pick") and js("document.getElementById('f-equipment').classList.contains('visually-hidden')")
          and "請選擇器材" in text("#btn-equip-pick") and not shown("#ep-thumb"), text("#btn-equip-pick"))
    click("#f-bodypart button[data-part='腿']")
    click("#btn-equip-pick")
    check("按器材：打開器材清單，標題寫部位、清單上方的部位按鈕也是「腿」", shown("#equip-sheet") and text("#equip-sheet-title") == "選擇器材（腿）"
          and text("#equip-parts button.on") == "腿" and js("document.body.classList.contains('sheet-open')"),
          [text("#equip-sheet-title"), text("#equip-parts button.on")])
    rows = sheet_rows()
    check("清單列的器材跟選單一樣（只有腿的、同樣的順序），最後是「＋ 新增器材」",
          [r["v"] for r in rows] == opts() + ["__new__"], [r["v"] for r in rows][:5])
    check("清單按品牌分組（腿・HOIST／Matrix／Hammer Strength／通用）",
          js("[...document.querySelectorAll('#equip-list .eq-group')].map(h=>h.textContent).join('|')")
          == "腿・HOIST|腿・Matrix|腿・Hammer Strength|腿・通用")
    def bad_rows_of(rs, part):
        """清單裡圖、部位方塊、人體小圖、「練：…」、名稱拆行不對的器材（最後一列是「＋ 新增器材」，不算）。"""
        return [r["v"] for r in rs[:-1] if (r["thumb"] != (f"illus/thumb/{MOTION_OF[r['v']]}.svg" if MOTION_OF.get(r["v"]) else ""))
                or (not MOTION_OF.get(r["v"]) and r["part"] != part)
                or r["body"] != (f"illus/body/{MUSC[MOTION_OF[r['v']]]['fig']}.svg" if MOTION_OF.get(r["v"]) in MUSC else "")
                or r["muscle"] != want_muscle(MOTION_OF.get(r["v"]))
                or r["name"] + (f"（{r['sub']}）" if r["sub"] else "") != r["v"]]
    bad_rows = bad_rows_of(rows, "腿")
    check("每一列：有示意圖的放縮圖、沒有的放部位方塊；寫了練哪裡的有人體小圖和「練：…」；名稱拆成中文和品牌英文兩行",
          not bad_rows, bad_rows)
    for m in ("leg_press", "leg_ext", "seated_leg_curl", "prone_leg_curl"):
        r = next((x for x in rows if MOTION_OF.get(x["v"]) == m), None)
        check(f"樣張「{MOTIONS[m]['title']}」那列：人體小圖＋「{want_muscle(m)}」", bool(r) and r["body"].startswith("illus/body/")
              and r["muscle"] == want_muscle(m), r)
    check("清單裡的圖都載入成功", wait("[...document.querySelectorAll('#equip-sheet img')].every(i=>i.complete && i.naturalWidth>0)", 10),
          js("[...document.querySelectorAll('#equip-sheet img')].filter(i=>!(i.complete && i.naturalWidth>0)).map(i=>i.getAttribute('src'))"))
    pg.shot(os.path.join(OUT, "02e_器材清單.png"))
    ext = BY_MOTION["leg_ext"]
    js(f"[...document.querySelectorAll('#equip-list .eq-row')].find(b=>b.dataset.value==={q(ext)}).click(); 1")
    check("點一台：清單關掉、選到那台，按鈕顯示名稱、縮圖、練哪裡", not shown("#equip-sheet") and val("#f-equipment") == ext
          and text("#ep-name") == ext.split("（")[0] and text("#ep-muscle") == want_muscle("leg_ext")
          and shown("#ep-thumb") and not js("document.body.classList.contains('sheet-open')"),
          [val("#f-equipment"), text("#btn-equip-pick")])
    gm = js("(()=>{const p=document.getElementById('guide-muscles'); return {t:p.textContent, hidden:p.hidden,"
            "links:[...p.querySelectorAll('a')].map(a=>[a.href,a.target,a.rel])}})()")
    check("怎麼操作：寫「練到：大腿前側（股四頭肌）」和出處連結（另開新頁）", not gm["hidden"] and shown("#guide")
          and gm["t"].startswith("練到：大腿前側（股四頭肌）") and "出處：ACE" in gm["t"]
          and [l[0] for l in gm["links"]] == [SOURCES[x]["url"] for x in MUSC["leg_ext"]["src"]]
          and all(l[1] == "_blank" and "noopener" in l[2] for l in gm["links"]), gm)
    pg.shot(os.path.join(OUT, "02f_選好器材.png"))
    click("#btn-equip-pick")
    on = [r["v"] for r in sheet_rows() if r["on"]]
    check("再打開：選到的那台有標出來", on == [ext] and js("document.querySelector('#equip-list .eq-row.on').getAttribute('aria-current')") == "true", on)
    click("#equip-parts button[data-part='胸']")
    check("在清單上點「胸」：清單換成胸的器材，表單上的部位也變「胸」、原本選的腿伸展清掉",
          [r["v"] for r in sheet_rows()] == opts() + ["__new__"] and sorted(opts()) == sorted(part_of("胸"))
          and text("#f-bodypart button.on") == "胸" and val("#f-equipment") == "" and text("#equip-sheet-title") == "選擇器材（胸）",
          [text("#f-bodypart button.on"), val("#f-equipment")])
    # 其他部位逐一打開：每一列的圖和「練：…」都對、圖都載入、名稱沒有超出螢幕
    seen, bad_all, wide = set(), [], []
    for part in js("[...document.querySelectorAll('#equip-parts button')].map(b=>b.dataset.part)"):
        if part not in dict(PRESET).values():
            continue
        click(f"#equip-parts button[data-part='{part}']")
        rs = sheet_rows()
        seen |= {MOTION_OF.get(r["v"]) for r in rs[:-1]} - {None}
        bad_all += bad_rows_of(rs, part)
        if not wait("[...document.querySelectorAll('#equip-sheet img')].every(i=>i.complete && i.naturalWidth>0)", 10):
            bad_all.append(f"{part}：有圖沒載入")
        wide += js("[...document.querySelectorAll('#equip-list .eq-row')].filter(r=>r.scrollWidth>r.clientWidth+1||[...r.querySelectorAll('.eq-text span')].some(t=>t.getBoundingClientRect().right>r.getBoundingClientRect().right-4)).map(r=>r.dataset.value)")
        pg.shot(os.path.join(OUT, f"02g_器材清單_{part}.png"))
    check("每個部位的清單：每種動作都出現過（一台兩種的看第一種），縮圖、人體小圖、「練：…」都對、圖都載入", seen == {e["motion"] for e in _eq if e.get("motion")} and not bad_all, [sorted(set(MOTIONS) - seen), bad_all])
    check("每個部位的清單：文字都沒有超出那一列", not wide, wide)
    click("#equip-parts button[data-part='胸']")
    click("#btn-equip-close")
    check("按「關閉」：清單關掉、回到器材按鈕", not shown("#equip-sheet") and js("document.activeElement.id") == "btn-equip-pick"
          and "請選擇器材（胸）" in text("#btn-equip-pick"), text("#btn-equip-pick"))
    click("#btn-equip-pick")
    js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'})); 1")
    check("按 Esc 也會關掉清單", not shown("#equip-sheet"))
    click("#btn-equip-pick")
    click("#equip-list .eq-row.new")
    check("點「＋ 新增器材」：清單關掉、出現輸入框", not shown("#equip-sheet") and shown("#new-equip-row")
          and val("#f-equipment") == "__new__" and "新增器材" in text("#ep-name"), text("#btn-equip-pick"))
    click("#btn-back")
    if wait("!document.getElementById('modal').hidden", 2):
        click("#modal-ok")
    check("離開新增畫面回到主畫面", wait_view("home"), view())

    # ---------- 8b. 常用器材的教學影片（點了才載入；測試裡擋掉 YouTube，不真的連出去） ----------
    if VIDEOS:
        vname = next(iter(VIDEOS))
        vid = VIDEOS[vname]["id"]
        vpart = dict(PRESET)[vname]
        pg.cmd("Network.enable")
        pg.cmd("Network.setBlockedURLs", urls=["*youtube*", "*ytimg*", "*googlevideo*", "*google*", "*doubleclick*", "*gstatic*"])
        js("window.__csp=[]; document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective+' '+e.blockedURI)); 1")
        click("#btn-new")
        click(f"#f-bodypart button[data-part='{vpart}']")
        set_val("#f-equipment", vname)
        check("常用器材：有「播放教學影片」按鈕和影片來源，還沒載入影片", shown("#btn-guide-video")
              and VIDEOS[vname]["channel"] in text("#guide-video-info")
              and js("document.querySelectorAll('iframe').length") == 0, text("#guide-video-info"))
        pg.cmd("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        click("#btn-guide-video")
        check("沒網路按播放：提示、不載入影片", wait("document.getElementById('toast').textContent.includes('沒有網路')", 5)
              and js("document.querySelectorAll('iframe').length") == 0, text("#toast"))
        pg.cmd("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        click("#btn-guide-video")
        src = js("document.querySelector('#guide-video-box iframe')?.src || ''")
        check("按播放：用 youtube-nocookie 嵌入這支影片", src.startswith(f"https://www.youtube-nocookie.com/embed/{vid}?")
              and not shown("#btn-guide-video"), src)
        pg.pump(1)
        check("影片框沒有被 CSP 擋", js("window.__csp.length") == 0, js("window.__csp"))
        click(f"#f-bodypart button[data-part='{'胸' if vpart != '胸' else '背'}']")
        check("換部位（器材清掉）：影片關掉", js("document.querySelectorAll('iframe').length") == 0)
        click(f"#f-bodypart button[data-part='{vpart}']")
        set_val("#f-equipment", vname)
        click("#btn-guide-video")
        click("#btn-cancel")
        confirm_ok()
        check("離開表單：影片關掉", wait_view("home")
              and js("document.querySelectorAll('iframe').length") == 0)
        pg.cmd("Network.setBlockedURLs", urls=[])

    # ---------- 9. AI 認出清單外的新器材 ----------
    click("#btn-new")
    pg.set_files("#in-camera", [os.path.join(FIX, "stack.jpg")])
    wait("document.querySelectorAll('#photo-strip .thumb').length === 1")
    control("ok", AI_NEW)
    click("#btn-ai")
    wait("document.getElementById('ai-status').classList.contains('ok')", 30)
    check("新器材：選單選到它、單位 lb、部位臀", val("#f-equipment") == "臀部外展機" and val("#f-weight") == "88"
          and text("#f-unit button.on") == "lb" and text("#f-bodypart button.on") == "臀")
    check("新器材：提示會加進清單", "不在器材清單" in text("#ai-status-text"))
    click("#btn-save")
    wait_view("home")
    click("#btn-settings")
    check("新器材存檔後加進「我新增的器材」", "臀部外展機" in text("#s-custom-equip"), text("#s-custom-equip"))
    click("#btn-back")

    # ---------- 10. AI 錯誤處理 ----------
    click("#btn-new")
    pg.set_files("#in-album", [os.path.join(FIX, "stack.jpg")])
    wait("document.querySelectorAll('#photo-strip .thumb').length === 1")
    control("401")
    click("#btn-ai")
    check("金鑰錯誤：提示並給去設定按鈕", wait("document.getElementById('ai-status').classList.contains('err')", 30)
          and "金鑰" in text("#ai-status-text") and shown("#btn-ai-settings"), text("#ai-status-text"))
    check("金鑰錯誤：表單沒被清掉", js("document.querySelectorAll('#photo-strip .thumb').length") == 1)
    control("refusal", AI_OK)
    click("#btn-ai")
    check("AI 拒答：請手動填", wait("document.getElementById('ai-status-text').textContent.includes('安全機制')", 30), text("#ai-status-text"))
    control("slow", AI_OK)
    click("#btn-ai")
    wait("document.getElementById('ai-status').classList.contains('loading')", 5)
    click("#btn-ai-cancel")
    check("辨識中可以取消", wait("document.getElementById('ai-status-text').textContent.includes('已取消')", 10), text("#ai-status-text"))
    check("取消後欄位沒被亂填", val("#f-weight") == "")
    control("ok", AI_MISMATCH)
    click("#btn-ai")
    wait("document.getElementById('ai-status-text').textContent.includes('髖外展訓練機')", 30)
    check("AI 部位跟清單分類不同：部位用 AI 的、器材還在選單裡", text("#f-bodypart button.on") == "臀"
          and val("#f-equipment") == "髖外展訓練機" and "髖外展訓練機" in opts()
          and set(part_of("臀")) <= set(opts()) and not set(part_of("胸")) & set(opts()),
          [text("#f-bodypart button.on"), val("#f-equipment"), opts()])
    control("ok", AI_OK)
    click("#btn-cancel")
    confirm_ok()
    check("取消新增（有改過要先確認）回到主畫面", wait_view("home"))
    click("#btn-new")
    pg.set_files("#in-album", [os.path.join(FIX, "stack.jpg")])
    wait("document.querySelectorAll('#photo-strip .thumb').length === 1")
    control("ok", AI_OLD)
    click("#btn-ai")
    wait("document.getElementById('ai-status').classList.contains('ok') && document.getElementById('f-weight').value === '50'", 30)
    check("舊名稱：選單裡留著、放在「這筆紀錄的器材」", val("#f-equipment") == "腿推機"
          and js("document.querySelector('#f-equipment option[value=\"腿推機\"]').parentElement.label") == "腿・這筆紀錄的器材",
          [val("#f-equipment"), js("document.querySelector('#f-equipment option:checked')?.parentElement?.label")])
    check("舊名稱：上次重量接得上新名稱的紀錄", shown("#last-time") and "70 kg × 4 組" in text("#last-time"), text("#last-time"))
    check("舊名稱：操作說明照樣找得到", text("#guide-title") == "腿推"
          and wait("!!document.querySelector('#guide-stage svg animate')", 5), text("#guide-title"))
    set_val("#f-date", "2030-01-01T10:00")  # 讓這筆排在最新，下面才看得出「上次」有接到它
    click("#btn-save")
    wait_view("home")
    open_tab("date")
    check("舊名稱紀錄存好（4 筆）", items() == 4)
    go_home()
    click("#btn-settings")
    check("舊名稱沒有被當成新器材加進「我新增的器材」", "腿推機" not in text("#s-custom-equip"), text("#s-custom-equip"))
    click("#btn-back")
    click("#btn-new")
    click("#f-bodypart button[data-part='腿']")
    set_val("#f-equipment", LEG)
    check("新名稱：上次重量接得上舊名稱的紀錄", "50 kg" in text("#last-time"), text("#last-time"))
    click("#btn-cancel")
    confirm_ok()
    wait_view("home")

    # ---------- 11. 刪除 ----------
    open_tab("date")
    js("[...document.querySelectorAll('#list .item')].find(e=>e.textContent.includes('胸推機')).click()")
    wait("document.getElementById('view-detail').hidden === false", 5)
    click("#btn-delete")
    check("刪除前要確認", wait("!document.getElementById('modal').hidden", 5) and "無法復原" in text("#modal-text"))
    click("#modal-cancel")
    check("按取消不刪", view() == "view-detail")
    click("#btn-delete")
    confirm_ok()
    check("刪除後剩 3 筆、留在照日期那一頁", wait("document.querySelectorAll('#list .item').length === 3") and "胸推機" not in text("#list")
          and view() == "view-history" and shown("#hist-date"))
    go_home()

    # ---------- 12. 匯出備份 ----------
    click("#btn-settings")
    click("#btn-export")
    wait("document.getElementById('backup-result').textContent.includes('已匯出')", 20)
    files = []
    for _ in range(100):
        files = [f for f in glob.glob(os.path.join(DL, "*.json"))]
        if files:
            break
        time.sleep(0.1)
    check("匯出備份檔", len(files) == 1, text("#backup-result"))
    backup_path = files[0] if files else None
    if backup_path:
        raw = open(backup_path, encoding="utf-8").read()
        data = json.loads(raw)
        # 腿推機修改時刪了 1 張（剩 1）＋臀部外展機 1 張＋舊名稱腿推機 1 張；胸推機已刪 → 3 筆、3 張
        check("備份檔：3 筆紀錄、3 張照片", data.get("format") == "fitness-log-backup" and len(data["records"]) == 3 and len(data["photos"]) == 3,
              [len(data.get("records", [])), len(data.get("photos", []))])
        check("備份檔裡沒有 API 金鑰", KEY not in raw and "apiKey" not in raw)
        check("備份檔有自訂器材", "臀部外展機" in json.dumps(data["settings"], ensure_ascii=False))
        shutil.copy(backup_path, os.path.join(DL, "backup_copy.json.bak"))

    if PART == "all":
        test_history()
        test_cardio()

    # ---------- 13. 清空後匯入還原 ----------
    pg.clear_indexeddb(BASE)
    pg.open(URL)
    wait("window.__fitnessReady === true", 30)
    click("#btn-history")
    check("清空資料後是空清單", wait_view("history") and shown("#list-empty") and items() == 0)
    go_home()
    click("#btn-settings")
    pg.set_files("#in-import", [os.path.join(FIX, "not-backup.json")])
    confirm_ok()
    check("不是備份檔：拒絕匯入", wait("document.getElementById('backup-result').textContent.includes('不是健身紀錄的備份檔')", 10), text("#backup-result"))
    if backup_path:
        pg.set_files("#in-import", [backup_path])
        confirm_ok()
        check("匯入備份", wait("document.getElementById('backup-result').textContent.includes('匯入完成')", 20), text("#backup-result"))
        check("匯入後自訂器材回來", "臀部外展機" in text("#s-custom-equip"))
        check("匯入不會帶回金鑰（要重新輸入）", "還沒設定" in text("#key-status"))
        open_tab("date")
        check("匯入後清單 3 筆、縮圖有載入", wait("document.querySelectorAll('#list .item').length === 3")
              and wait("document.querySelectorAll('#list .item .pic img').length === 3"))

    check_errors()
    pg.shot(os.path.join(OUT, "05_匯入後清單.png"))
    go_home()
    click("#btn-settings")
    pg.shot(os.path.join(OUT, "06_設定.png"))

    # ---------- 14. 離線開啟 ----------
    pg.open(URL)
    wait("window.__fitnessReady === true", 30)
    has_sw = wait("navigator.serviceWorker && !!navigator.serviceWorker.controller", 20)
    check("Service Worker 已接管（離線用）", has_sw)
    server.terminate()
    server.wait(5)
    pg.open(URL)
    check("伺服器關掉後仍能開啟 App", wait("window.__fitnessReady === true", 30))
    open_tab("date")
    check("離線時資料照常顯示", items() == 3)
except PartDone:
    pass
finally:
    pg.close()
    try:
        server.terminate()
    except Exception:
        pass
    shutil.rmtree(DL, ignore_errors=True)

print(f"\n共 {total} 項，失敗 {len(fails)} 項" + (f"：{fails}" if fails else ""))
sys.exit(1 if fails else 0)
