#!/usr/bin/env python3
"""器材清單用的縮圖：從 illus/<動作>.svg（靜態示意圖）拿掉文字和紅色警示點，存成 illus/thumb/<動作>.svg。

縮圖很小（清單裡約 88×55），文字看不清楚、紅色 ①② 會像「做錯了」、黃色節奏箭頭太擠，
所以只留人、機台和黃色的出力部位，再把畫面裁到只剩人和機台（地板線不算），讓圖在小格子裡放大。
用法：python3 -I tools/make_thumbs.py          （全部重產）
      python3 -I tools/make_thumbs.py leg_press  （只產幾種）
示意圖改了（tools/make_anim.py 重產）之後，要再跑一次這支。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "illus")
OUT = os.path.join(SRC, "thumb")
RED = "#ff5a5a"
HEAD = "<!-- 健身紀錄 器材清單縮圖（原創線條圖；tools/make_thumbs.py 從 illus/ 的靜態示意圖產生，不要手改） -->"


ARROW = 'stroke="#ffc928" stroke-width="3.5"'  # 黃色節奏箭頭的線（箭頭尖是黃色 polygon）
TICK = 'stroke="#4b535e" stroke-width="3"'      # 會往後跑的地面記號（有氧）：縮圖太小，看起來像雜點
INSET_X = {"jump_rope": 190, "oblique_crunch": 210}  # 右邊有「側面看」「從上面看」小框的動作：整個落在這條 x 右邊的東西都不放進縮圖，不然人會被縮得很小
ASPECT = 1.6  # 跟原圖一樣 320:200
PAD = 8
THICK = 1.6   # 縮小後線太細，線條加粗
BIG_R = 1.25  # 頭、關節的圓點放大


def nums(s, attr):
    m = re.search(rf'\s{attr}="([^"]*)"', s)
    return [float(v) for v in re.split(r"[ ,]+", m.group(1).strip())] if m else []


def is_arrow_tip(s):
    """黃色三角形＝節奏箭頭的尖；四個點以上的 polygon 是身體（例如握力訓練機的手掌），要留著。"""
    return s.startswith("<polygon") and 'fill="#ffc928"' in s and len(nums(s, "points")) == 6


def left_x(s):
    """這個圖形最左邊的 x。"""
    if s.startswith("<circle"):
        return nums(s, "cx")[0] - nums(s, "r")[0]
    pts = nums(s, "points")
    return min(pts[0::2]) if pts else float("-inf")


def bbox_of(elems):
    xs, ys = [], []
    for s in elems:
        if s.startswith("<polyline"):
            pts = nums(s, "points")
            px, py = pts[0::2], pts[1::2]
            if len(set(py)) == 1 and max(px) - min(px) > 200:
                continue  # 地板線不算（很長的水平線），裁掉也沒關係
            w = (nums(s, "stroke-width") or [0])[0] / 2
            xs += [min(px) - w, max(px) + w]
            ys += [min(py) - w, max(py) + w]
        elif s.startswith("<polygon"):
            pts = nums(s, "points")
            xs += pts[0::2]
            ys += pts[1::2]
        elif s.startswith("<circle"):
            cx, cy, r = nums(s, "cx")[0], nums(s, "cy")[0], nums(s, "r")[0]
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]
    x0, x1, y0, y1 = min(xs) - PAD, max(xs) + PAD, min(ys) - PAD, max(ys) + PAD
    w, h = x1 - x0, y1 - y0
    if w / h < ASPECT:  # 補成原圖的長寬比，置中
        x0 -= (h * ASPECT - w) / 2
        w = h * ASPECT
    else:
        y0 -= (w / ASPECT - h) / 2
        h = w / ASPECT
    return x0, y0, w, h


def thumb(src, inset_x=float("inf")):
    keep = []
    head = None
    for ln in src.splitlines():
        s = ln.strip()
        if not s or s.startswith("<!--") or s == "</svg>":
            continue
        if s.startswith("<svg"):
            head = ln
            continue
        if s.startswith("<text") or RED in s or ARROW in s or TICK in s or is_arrow_tip(s):
            continue  # 文字、紅色警示點、黃色節奏箭頭、地面記號都拿掉
        if left_x(s) > inset_x:
            continue  # 「側面看」小框
        ln = re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{float(m.group(1)) * THICK:g}"', ln)
        if s.startswith("<circle"):
            ln = re.sub(r'\sr="([\d.]+)"', lambda m: f' r="{float(m.group(1)) * BIG_R:g}"', ln)
        keep.append(ln)
    x0, y0, w, h = bbox_of([k.strip() for k in keep])
    # 縮圖不用語音說明動作細節（清單那列已經有器材名稱），讀螢幕軟體略過這張圖
    head = re.sub(r'\srole="img"', "", head)
    head = re.sub(r'\saria-label="[^"]*"', ' aria-hidden="true"', head)
    head = re.sub(r'viewBox="[^"]*"', f'viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}"', head)
    head = re.sub(r'\swidth="\d+" height="\d+"', ' width="160" height="100"', head)
    return "\n".join([HEAD, head, *keep, "</svg>"]) + "\n"


def main(names):
    os.makedirs(OUT, exist_ok=True)
    if not names:
        names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".svg"))
    for n in names:
        with open(os.path.join(SRC, f"{n}.svg"), encoding="utf-8") as f:
            t = thumb(f.read(), INSET_X.get(n, float("inf")))
        p = os.path.join(OUT, f"{n}.svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(t)
        print(os.path.relpath(p, ROOT), len(t.encode()), "bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
