#!/usr/bin/env python3
"""產生「怎麼操作」的動畫示意圖（SMIL 動畫 SVG，原創線條圖，Claude 繪製）。

用法（在專案根目錄）：
    python3 -I tools/make_anim.py

會寫出：
    illus/anim/<動作>.svg        正確動作的動畫（照節奏：用力 2 秒、停 1 秒、放回 3 秒；紅色 ①② 是容易做錯的地方）
    illus/anim/<動作>-1.svg      錯誤示範 ①（最容易受傷的）；找不到權威來源的就沒有這張
    illus/anim/<動作>-2.svg      錯誤示範 ②（新手常犯、效果最差的）
    illus/<動作>.svg             靜態圖（取動畫其中一格，給沒辦法播動畫時用）

做法：每種動作用關節角度算出每 0.1 秒的姿勢（大腿、小腿、手臂長度固定，用兩節連桿反算膝蓋、手肘位置），
寫成 <animate> 的 values；瀏覽器在相鄰兩格之間自己補成平順的動作。
顏色、線條粗細沿用 v1.3.0 的靜態示意圖；用屬性寫顏色、不用 <style>，因為 App 的 CSP 不允許頁面內嵌樣式。

12-21 先做 3 種樣張（坐姿划船、腿推機、內收機，使用者選的），使用者看過同意才做其他 27 種。
"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ANIM = os.path.join(ROOT, "illus", "anim")
OUT_STATIC = os.path.join(ROOT, "illus")

# 正確節奏（使用者 12-21 選的）：用力 2 秒、停 1 秒、放回 3 秒，一下 6 秒
PUSH, HOLD, BACK = 2.0, 1.0, 3.0
DUR = PUSH + HOLD + BACK
STEP = 0.1
TIMES = [round(i * STEP, 3) for i in range(int(round(DUR / STEP)) + 1)]

FONT = "-apple-system, PingFang TC, Noto Sans TC, sans-serif"
RED = "#ff5a5a"
YELLOW = "#ffc928"
GRAY_TEXT = "#9aa3ae"

# 線條樣式（跟靜態示意圖的 .m .f .p .t .a 一樣）
STY = {
    "m": 'stroke="#5b6470" stroke-width="9" stroke-linecap="round" fill="none"',          # 機台
    "f": 'stroke="#3a414b" stroke-width="4" stroke-linecap="round" fill="none"',          # 機架、地板
    "c": 'stroke="#3a414b" stroke-width="2.5" stroke-linecap="round" fill="none"',        # 纜繩
    "p": 'stroke="#eef0f3" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"',  # 人
    "t": f'stroke="{YELLOW}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"',  # 練到的肌肉
    "r": f'stroke="{RED}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"',     # 做錯的部位
    "g": f'stroke="{GRAY_TEXT}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="5 6" fill="none" opacity="0.85"',  # 正確位置（虛線）
    "a": f'stroke="{YELLOW}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" fill="none"',  # 箭頭
    "x": f'stroke="{RED}" stroke-width="6" stroke-linecap="round" fill="none"',           # 大紅叉
}


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def prog(t):
    """0＝起點姿勢，1＝用力到底的姿勢；照「用力 2 秒、停 1 秒、放回 3 秒」。"""
    if t <= PUSH:
        return ease(t / PUSH)
    if t <= PUSH + HOLD:
        return 1.0
    return 1.0 - ease((t - PUSH - HOLD) / BACK)


def lerp(a, b, s):
    return a + (b - a) * s


def lerp2(p, q, s):
    return (lerp(p[0], q[0], s), lerp(p[1], q[1], s))


def add(p, q, k=1.0):
    return (p[0] + q[0] * k, p[1] + q[1] * k)


def ik(base, tip, a, b, side):
    """兩節連桿：從 base（肩、髖）到 tip（手、腳踝），第一節長 a、第二節長 b，回傳中間關節（肘、膝）。
    side=+1：關節在 base→tip 方向的順時針那側（畫面 y 往下）；-1：逆時針那側。"""
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    d = math.hypot(dx, dy)
    d = max(min(d, a + b - 1e-6), abs(a - b) + 1e-6)
    c = (a * a + d * d - b * b) / (2 * a * d)
    th = math.atan2(dy, dx) + side * math.acos(max(-1.0, min(1.0, c)))
    return (base[0] + a * math.cos(th), base[1] + a * math.sin(th))


def fmt(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def pts(ps):
    return " ".join(f"{fmt(x)},{fmt(y)}" for x, y in ps)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def windows_anim(wins):
    """只在 wins（[(開始秒, 結束秒), ...]）這幾段顯示：回傳 (一開始的 opacity, <animate> 字串)。"""
    def vis(t):
        return any(a <= t < b for a, b in wins)
    marks = sorted({0.0, *[a for a, _ in wins if 0 < a < DUR], *[b for _, b in wins if 0 < b < DUR]})
    vals = ["1" if vis(m) else "0" for m in marks]
    kt = ";".join(fmt3(m / DUR) for m in marks)
    return vals[0], (f'<animate attributeName="opacity" calcMode="discrete" dur="{fmt(DUR)}s" '
                     f'repeatCount="indefinite" values="{";".join(vals)}" keyTimes="{kt}"/>')


def fmt3(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s or "0"


class Scene:
    """一張圖：靜態元素＋隨時間變化的元素。render(None) 出動畫，render(秒數) 出那一格的靜態圖。"""

    def __init__(self, label, still):
        self.label = label
        self.still = still  # 靜態圖、暫停時預設停在第幾秒
        self.items = []

    # 每個 item：(種類, 參數, 顯示時段)
    def poly(self, sty, fn, win=None):
        self.items.append(("poly", (sty, fn), win))

    def dot(self, fill, fn, r, win=None, pulse=False):
        self.items.append(("dot", (fill, fn, r, pulse), win))

    def ring(self, color, fn, r, win=None):
        self.items.append(("ring", (color, fn, r), win))

    def text(self, s, x, y, fill, size=15, anchor="start", win=None, fn=None, weight=700):
        self.items.append(("text", (s, x, y, fill, size, anchor, fn, weight), win))

    def marker(self, num, fn, label, lx, ly, anchor="start", win=None):
        """紅色警示點：跟著關節走的紅點（裡面寫 1、2）＋紅字說明。"""
        self.dot(RED, fn, 8, win=win, pulse=True)
        self.text(str(num), 0, 0, "#ffffff", size=11, anchor="middle", win=win, fn=lambda t: add(fn(t), (0, 4)))
        self.text(("①" if num == 1 else "②") + label, lx, ly, RED, size=13, anchor=anchor, win=win)

    def arrow(self, p, q, win=None, sty="a", head=YELLOW):
        """直線箭頭 p→q（箭頭尖在 q 再往前 10）。"""
        dx, dy = q[0] - p[0], q[1] - p[1]
        d = math.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        tip = (q[0] + ux * 10, q[1] + uy * 10)
        l = (q[0] - uy * 7, q[1] + ux * 7)
        rr = (q[0] + uy * 7, q[1] - ux * 7)
        self.poly(sty, lambda t: [p, q], win=win)
        self.items.append(("polygon", (head, [tip, l, rr]), win))

    def cross(self, x=278, y=12, size=26):
        self.poly("x", lambda t: [(x, y), (x + size, y + size)])
        self.poly("x", lambda t: [(x + size, y), (x, y + size)])

    # ── 輸出 ──
    def render(self, at=None):
        out = []
        dur = f'dur="{fmt(DUR)}s" repeatCount="indefinite"'
        kt_all = ";".join(fmt3(t / DUR) for t in TIMES)

        def anim(attr, vals):
            # 去掉中間重複的格（例如「停 1 秒」那段），檔案小一點
            keep = [i for i in range(len(vals)) if i in (0, len(vals) - 1) or not (vals[i - 1] == vals[i] == vals[i + 1])]
            v = ";".join(vals[i] for i in keep)
            k = ";".join(fmt3(TIMES[i] / DUR) for i in keep)
            return f'<animate attributeName="{attr}" {dur} values="{v}" keyTimes="{k}"/>'

        for kind, args, win in self.items:
            if at is not None and win and not any(a <= at < b for a, b in win):
                continue
            body = []
            if kind == "poly":
                sty, fn = args
                if at is not None:
                    el = f'<polyline points="{pts(fn(at))}" {STY[sty]}/>'
                else:
                    vals = [pts(fn(t)) for t in TIMES]
                    if len(set(vals)) == 1:
                        el = f'<polyline points="{vals[0]}" {STY[sty]}/>'
                    else:
                        el = f'<polyline points="{vals[0]}" {STY[sty]}>{anim("points", vals)}</polyline>'
            elif kind == "polygon":
                fill, ps = args
                el = f'<polygon points="{pts(ps)}" fill="{fill}"/>'
            elif kind in ("dot", "ring"):
                if kind == "dot":
                    fill, fn, r, pulse = args
                    paint = f'fill="{fill}"'
                else:
                    color, fn, r = args
                    pulse = True
                    paint = f'fill="none" stroke="{color}" stroke-width="3"'
                if at is not None:
                    x, y = fn(at)
                    el = f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}" {paint}/>'
                else:
                    xs = [fmt(fn(t)[0]) for t in TIMES]
                    ys = [fmt(fn(t)[1]) for t in TIMES]
                    inner = ""
                    if len(set(xs)) > 1:
                        inner += anim("cx", xs)
                    if len(set(ys)) > 1:
                        inner += anim("cy", ys)
                    if pulse:
                        inner += (f'<animate attributeName="r" dur="1s" repeatCount="indefinite" '
                                  f'values="{fmt(r)};{fmt(r * 1.3)};{fmt(r)}"/>')
                    el = f'<circle cx="{xs[0]}" cy="{ys[0]}" r="{fmt(r)}" {paint}>{inner}</circle>'
            elif kind == "text":
                s, x, y, fill, size, anchor, fn, weight = args
                common = (f'fill="{fill}" font-size="{size}" font-weight="{weight}" font-family="{FONT}" '
                          f'text-anchor="{anchor}"')
                if fn is None:
                    el = f'<text x="{fmt(x)}" y="{fmt(y)}" {common}>{esc(s)}</text>'
                elif at is not None:
                    x, y = fn(at)
                    el = f'<text x="{fmt(x)}" y="{fmt(y)}" {common}>{esc(s)}</text>'
                else:
                    xs = [fmt(fn(t)[0]) for t in TIMES]
                    ys = [fmt(fn(t)[1]) for t in TIMES]
                    inner = (anim("x", xs) if len(set(xs)) > 1 else "") + (anim("y", ys) if len(set(ys)) > 1 else "")
                    el = f'<text x="{xs[0]}" y="{ys[0]}" {common}>{esc(s)}{inner}</text>'
            else:
                raise ValueError(kind)
            if at is None and win:
                op0, a = windows_anim(win)
                el = f'<g opacity="{op0}">{a}{el}</g>'
            out.append("  " + el)
        head = ('<!-- 健身紀錄 器材示意圖（原創線條圖，Claude 繪製；tools/make_anim.py 產生，不要手改） -->\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200" width="320" height="200" '
                f'role="img" aria-label="{esc(self.label)}"'
                + ("" if at is not None else f' data-still="{fmt(self.still)}"') + ">\n")
        return head + "\n".join(out) + "\n</svg>\n"


# 三段的顯示時段
W_PUSH = [(0.0, PUSH)]
W_HOLD = [(PUSH, PUSH + HOLD)]
W_BACK = [(PUSH + HOLD, DUR + 1)]
W_MARK = [(1.0, PUSH + HOLD)]          # 紅色警示點：用力到後段、停住的時候（最容易做錯的時刻）


def phase_labels(sc, x, y, push_txt, back_txt, anchor="start"):
    sc.text(push_txt, x, y, YELLOW, anchor=anchor, win=W_PUSH)
    sc.text("停 1 秒", x, y, YELLOW, anchor=anchor, win=W_HOLD)
    sc.text(back_txt, x, y, YELLOW, anchor=anchor, win=W_BACK)


def top_label(sc, txt):
    """錯誤示範的標題：放在右上角紅叉的左邊。"""
    sc.text(txt, 270, 31, RED, size=15, anchor="end")


def ghost_caption(sc, txt):
    sc.text(txt, 160, 197, GRAY_TEXT, size=12, anchor="middle", weight=600)


# ───────────────────────── 坐姿划船（側面，人面向右） ─────────────────────────
SR_HIP = (138.0, 140.0)
SR_TORSO = 72.0
SR_UA, SR_FA = 42.0, 40.0
SR_HAND0 = (222.0, 76.0)
SR_HAND_END_REL = (11.0, 20.0)   # 拉到底時手在肩膀前下方


def sr_dir(lean):
    """上身方向（lean>0＝往後仰幾度）；原本的圖上身略往前 2.4 度。"""
    phi = math.radians(2.4 - lean)
    return (math.sin(phi), -math.cos(phi))


def sr_shoulder(lean=0.0):
    return add(SR_HIP, sr_dir(lean), SR_TORSO)


def sr_head(lean=0.0):
    return add(SR_HIP, sr_dir(lean), SR_TORSO + 24)


def sr_machine(sc, hand_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(135, 148), (135, 182)])
    sc.poly("f", lambda t: [(262, 60), (262, 182)])
    sc.poly("f", lambda t: [(154, 100), (262, 100)])
    sc.poly("m", lambda t: [(110, 148), (160, 148)])       # 座椅
    sc.poly("m", lambda t: [(150, 82), (150, 118)])        # 胸墊
    sc.poly("c", lambda t: [add(hand_fn(t), (4, 0)), (262, 80)])   # 纜繩
    sc.dot("#5b6470", lambda t: (262, 80), 6)              # 滑輪
    sc.poly("m", lambda t: [add(hand_fn(t), (4, -12)), add(hand_fn(t), (4, 12))])  # 握把


def sr_legs(sc):
    sc.poly("p", lambda t: [SR_HIP, (186, 134), (186, 178)])


def seated_row():
    s_end = sr_shoulder(0)
    hand = lambda t: lerp2(SR_HAND0, add(s_end, SR_HAND_END_REL), prog(t))
    elbow = lambda t: ik(sr_shoulder(0), hand(t), SR_UA, SR_FA, +1)

    # 正確
    sc = Scene("坐姿划船動畫：胸口貼住胸墊、上身不動，手肘貼近身體往後拉 2 秒、停 1 秒、慢慢放回 3 秒", still=1.6)
    sr_machine(sc, hand)
    sc.dot("#eef0f3", lambda t: sr_head(0), 13)
    sc.poly("t", lambda t: [SR_HIP, sr_shoulder(0)])
    sr_legs(sc)
    sc.poly("p", lambda t: [sr_shoulder(0), elbow(t), hand(t)])
    sc.arrow((232, 52), (186, 52), win=W_PUSH)
    sc.arrow((186, 52), (232, 52), win=W_BACK)
    phase_labels(sc, 176, 36, "往後拉 2 秒", "慢慢放回 3 秒")
    # 紅點在手肘已經拉到身體後面才出現，免得手肘經過時和背上的紅點疊在一起
    sr_mark = [(1.5, PUSH + HOLD)]
    sc.marker(1, lambda t: (131, 124), "背不後仰", 121, 129, anchor="end", win=sr_mark)
    sc.marker(2, elbow, "手肘貼身", 30, 84, win=sr_mark)
    correct = sc

    # 錯誤 ①：拉的時候身體往後仰、下背拱起（側面）
    LEAN, ARCH = 24.0, 10.0
    lean = lambda t: LEAN * prog(t)
    hand1 = lambda t: lerp2(SR_HAND0, add(sr_shoulder(LEAN), SR_HAND_END_REL), prog(t))
    elbow1 = lambda t: ik(sr_shoulder(lean(t)), hand1(t), SR_UA, SR_FA, +1)

    def lower_back(t):
        d = sr_dir(lean(t))
        base = add(SR_HIP, d, SR_TORSO * 0.38)
        return add(base, (-d[1], d[0]), -ARCH * prog(t))   # 往肚子那側凸＝腰往前拱

    sc = Scene("錯誤示範：坐姿划船拉的時候身體往後仰、下背拱起", still=2.5)
    sr_machine(sc, hand1)
    sc.poly("g", lambda t: [SR_HIP, sr_shoulder(0)])
    sc.poly("g", lambda t: circle_pts(sr_head(0), 13))
    sc.dot("#eef0f3", lambda t: sr_head(lean(t)), 13)
    sc.poly("p", lambda t: [lower_back(t), sr_shoulder(lean(t))])
    sc.poly("r", lambda t: [SR_HIP, lower_back(t), add(lower_back(t), sr_dir(lean(t)), 16)])
    sr_legs(sc)
    sc.poly("p", lambda t: [sr_shoulder(lean(t)), elbow1(t), hand1(t)])
    sc.cross()
    top_label(sc, "身體後仰")
    sc.text("下背拱起", 112, 132, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：上身挺直、胸口貼住胸墊")
    wrong1 = sc

    # 錯誤 ②：手肘往兩側張開（正面）
    sc = Scene("錯誤示範（正面）：坐姿划船往後拉時手肘往兩側張開", still=2.5)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 134), (160, 182)])
    sc.poly("m", lambda t: [(122, 130), (198, 130)])
    sc.dot("#eef0f3", lambda t: (160, 40), 13)
    sc.poly("p", lambda t: [(160, 56), (160, 118)])
    sc.poly("p", lambda t: [(134, 66), (186, 66)])
    sc.poly("p", lambda t: [(146, 121), (174, 121)])
    sc.poly("p", lambda t: [(146, 121), (140, 142), (139, 178)])
    sc.poly("p", lambda t: [(174, 121), (180, 142), (181, 178)])
    for side in (-1, 1):
        def mx(p, side=side):
            return (160 + (p[0] - 160) * (-side), p[1]) if side == 1 else p
        sh = mx((134, 66))
        e0, h0 = mx((130, 84)), mx((142, 92))
        e_ok, h_ok = mx((128, 108)), mx((134, 98))
        e_bad, h_bad = mx((94, 74)), mx((110, 84))
        sc.poly("g", lambda t, sh=sh, e0=e0, h0=h0, e_ok=e_ok, h_ok=h_ok:
                [sh, lerp2(e0, e_ok, prog(t)), lerp2(h0, h_ok, prog(t))])
        sc.poly("p", lambda t, e0=e0, h0=h0, e_bad=e_bad, h_bad=h_bad:
                [lerp2(e0, e_bad, prog(t)), lerp2(h0, h_bad, prog(t))])
        sc.poly("r", lambda t, sh=sh, e0=e0, e_bad=e_bad: [sh, lerp2(e0, e_bad, prog(t))])
        sc.poly("m", lambda t, h0=h0, h_bad=h_bad: [add(lerp2(h0, h_bad, prog(t)), (0, -6)),
                                                     add(lerp2(h0, h_bad, prog(t)), (0, 6))])
    sc.cross()
    sc.text("正面看", 22, 26, GRAY_TEXT, size=13, weight=600)
    sc.text("手肘往外張", 84, 64, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：手肘貼近身體兩側往後拉")
    wrong2 = sc
    return correct, wrong1, wrong2


def circle_pts(c, r, n=24):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


# ───────────────────────── 腿推機（側面，人面向右） ─────────────────────────
LP_HIP = (98.0, 140.0)
LP_THIGH, LP_SHIN = 92.0, 74.0
LP_D = (math.cos(math.radians(12)), -math.sin(math.radians(12)))   # 踏板往前推的方向
LP_UP = (LP_D[1], -LP_D[0])                                          # 沿著踏板往上


def lp_ankle(kappa):
    """膝蓋角度 kappa（180＝完全打直）時的腳踝位置。"""
    k = math.radians(kappa)
    dist = math.sqrt(LP_THIGH ** 2 + LP_SHIN ** 2 - 2 * LP_THIGH * LP_SHIN * math.cos(k))
    return add(LP_HIP, LP_D, dist)


def lp_knee(kappa):
    return ik(LP_HIP, lp_ankle(kappa), LP_THIGH, LP_SHIN, -1)


def lp_toe(kappa):
    return add(add(lp_ankle(kappa), LP_D, 6), LP_UP, 22)


def lp_plate(kappa):
    c = add(add(lp_ankle(kappa), LP_D, 11), LP_UP, 12)
    return [add(c, LP_UP, 40), add(c, LP_UP, -40)]


def lp_scene(label, still, kappa_fn):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(120, 160), (120, 182)])
    b0, b1 = lp_plate(85)[1], lp_plate(180)[1]
    rail0, rail1 = add(b0, LP_D, -6), add(b1, LP_D, 22)
    sc.poly("f", lambda t: [rail0, rail1])                       # 滑軌
    sc.poly("f", lambda t: [rail1, (rail1[0], 182)])
    sc.poly("m", lambda t: [(38, 42), (92, 150)])                # 椅背
    sc.poly("m", lambda t: [(92, 153), (150, 160)])              # 椅墊
    sc.dot("#5b6470", lambda t: (118, 164), 5)
    sc.poly("m", lambda t: lp_plate(kappa_fn(t)))                # 踏板（跟著推）
    sc.dot("#5b6470", lambda t: lp_plate(kappa_fn(t))[1], 5)     # 滑輪
    sc.dot("#eef0f3", lambda t: (50, 40), 13)
    sc.poly("p", lambda t: [(60, 62), (98, 140)])
    sc.poly("p", lambda t: [(62, 66), (84, 112), (114, 160)])
    return sc


def leg_press():
    k0, k1 = 90.0, 160.0   # 起點膝蓋約 90 度；推到快伸直（保留約 20 度彎曲，不鎖死）
    kap = lambda t: lerp(k0, k1, prog(t))
    sc = lp_scene("腿推機動畫：用腳跟把踏板推 2 秒到膝蓋快伸直（不鎖死）、停 1 秒、慢慢收回 3 秒到膝蓋約 90 度", 1.2, kap)
    sc.poly("t", lambda t: [LP_HIP, lp_knee(kap(t))])
    sc.poly("p", lambda t: [lp_knee(kap(t)), lp_ankle(kap(t)), lp_toe(kap(t))])
    sc.arrow((190, 58), (238, 40), win=W_PUSH)
    sc.arrow((238, 40), (190, 58), win=W_BACK)
    phase_labels(sc, 196, 30, "用力推 2 秒", "慢慢收回 3 秒")
    sc.marker(1, lambda t: lp_knee(kap(t)), "膝蓋不鎖死", 172, 86, anchor="end", win=[(1.2, PUSH + HOLD)])
    sc.marker(2, lambda t: lp_knee(kap(t)), "收到約 90°", 140, 50, anchor="middle", win=[(0.0, 0.3), (5.2, DUR + 1)])
    correct = sc

    # 錯誤 ①：推到最後膝蓋鎖死
    kap1 = lambda t: lerp(k0, 180.0, prog(t))
    sc = lp_scene("錯誤示範：腿推機推到最後膝蓋打直鎖死", 2.5, kap1)
    sc.poly("r", lambda t: [LP_HIP, lp_knee(kap1(t)), lp_ankle(kap1(t))])
    sc.poly("p", lambda t: [lp_ankle(kap1(t)), lp_toe(kap1(t))])
    sc.ring(RED, lambda t: lp_knee(kap1(t)), 11, win=[(1.6, PUSH + HOLD)])
    sc.cross()
    top_label(sc, "膝蓋打直鎖死")
    wrong1 = sc

    # 錯誤 ②：只推一小段，範圍太短
    kap2 = lambda t: lerp(125.0, 148.0, prog(t))
    sc = lp_scene("錯誤示範：腿推機只推一小段，範圍太短", 2.5, kap2)
    sc.poly("g", lambda t: [LP_HIP, lp_knee(k0), lp_ankle(k0), lp_toe(k0)])
    sc.poly("r", lambda t: [LP_HIP, lp_knee(kap2(t)), lp_ankle(kap2(t))])
    sc.poly("p", lambda t: [lp_ankle(kap2(t)), lp_toe(kap2(t))])
    sc.cross()
    top_label(sc, "只推一小段")
    ghost_caption(sc, "灰色虛線＝應該收到的位置（膝蓋約 90 度）")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 內收機（正面） ─────────────────────────
AD_HIP_L, AD_HIP_R = (146.0, 122.0), (174.0, 122.0)
AD_LT = 52.0
AD_OPEN, AD_CLOSE = 67.0, 8.0   # 大腿往外打開的角度（起點、夾到底）


def ad_leg(alpha, side):
    """side=-1 左腿、+1 右腿；回傳 (髖, 膝, 腳)。"""
    hip = AD_HIP_L if side < 0 else AD_HIP_R
    k = math.sin(math.radians(alpha)) / math.sin(math.radians(AD_OPEN))
    knee = (hip[0] + side * AD_LT * math.sin(math.radians(alpha)), hip[1] - 4 * k)
    foot = (knee[0] + side * 8 * k, knee[1] + 48)
    return hip, knee, foot


def ad_scene(label, still, alpha_fn, thigh_sty="t", shin_sty="p"):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 132), (160, 182)])
    sc.poly("m", lambda t: [(124, 128), (196, 128)])
    for side in (-1, 1):
        # 墊子靠在膝蓋內側、腳踩在踏台上，都跟著腿動
        sc.poly("m", lambda t, s=side: [(ad_leg(alpha_fn(t), s)[1][0] - s * 10, 132), (ad_leg(alpha_fn(t), s)[1][0] - s * 10, 152)])
        sc.poly("m", lambda t, s=side: [(ad_leg(alpha_fn(t), s)[2][0] - s * 12, 174), (ad_leg(alpha_fn(t), s)[2][0] + s * 8, 174)])
    sc.dot("#eef0f3", lambda t: (160, 40), 13)
    sc.poly("p", lambda t: [(160, 56), (160, 118)])
    sc.poly("p", lambda t: [(138, 66), (182, 66)])
    sc.poly("p", lambda t: [(138, 66), (128, 94), (124, 118)])
    sc.poly("p", lambda t: [(182, 66), (192, 94), (196, 118)])
    sc.poly("p", lambda t: [(146, 121), (174, 121)])
    for side in (-1, 1):
        sc.poly(thigh_sty, lambda t, s=side: list(ad_leg(alpha_fn(t), s)[:2]))
        sc.poly(shin_sty, lambda t, s=side: list(ad_leg(alpha_fn(t), s)[1:]))
    return sc


def adductor():
    alpha = lambda t: lerp(AD_OPEN, AD_CLOSE, prog(t))
    sc = ad_scene("髖內收機動畫（正面）：膝蓋內側頂住墊子，雙腿往內夾 2 秒、停 1 秒、慢慢打開 3 秒", 1.2, alpha)
    sc.arrow((50, 146), (70, 146), win=W_PUSH)
    sc.arrow((270, 146), (250, 146), win=W_PUSH)
    sc.arrow((78, 146), (58, 146), win=W_BACK)
    sc.arrow((242, 146), (262, 146), win=W_BACK)
    phase_labels(sc, 202, 36, "往內夾 2 秒", "慢慢打開 3 秒")
    sc.marker(2, lambda t: ad_leg(alpha(t), 1)[1], "夾到底", 204, 112, win=[(1.2, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：找不到權威來源，不畫

    # 錯誤 ②：只夾一半，範圍太小
    alpha2 = lambda t: lerp(AD_OPEN, 40.0, prog(t))
    sc = ad_scene("錯誤示範（正面）：內收機只夾一半，範圍太小", 2.5, alpha2, thigh_sty="r", shin_sty="r")
    for side in (-1, 1):
        sc.poly("g", lambda t, s=side: list(ad_leg(AD_CLOSE, s)))
    sc.cross()
    top_label(sc, "只夾一半")
    ghost_caption(sc, "灰色虛線＝應該夾到的位置（墊子快碰在一起）")
    wrong2 = sc
    return correct, None, wrong2


def main():
    os.makedirs(OUT_ANIM, exist_ok=True)
    written = []
    for name, (correct, w1, w2) in {"seated_row": seated_row(), "leg_press": leg_press(), "adductor": adductor()}.items():
        for suffix, sc in (("", correct), ("-1", w1), ("-2", w2)):
            if sc is None:
                continue
            p = os.path.join(OUT_ANIM, f"{name}{suffix}.svg")
            with open(p, "w", encoding="utf-8") as f:
                f.write(sc.render())
            written.append(p)
        p = os.path.join(OUT_STATIC, f"{name}.svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(correct.render(at=correct.still))
        written.append(p)
    for p in written:
        print(os.path.relpath(p, ROOT), os.path.getsize(p), "bytes")


if __name__ == "__main__":
    main()
