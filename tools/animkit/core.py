"""動畫示意圖的共用核心：節奏、樣式、兩節連桿、Scene（一張動畫 SVG）和標字小工具。

各動作的畫法放在同資料夾的其他模組（samples.py、chest.py…），每個模組只 import 這裡的東西，
並提供 BUILDERS = {"動作 id": 函式}；函式回傳 (正確動畫, 錯誤示範①或None, 錯誤示範②或None) 三個 Scene。
這個檔是所有模組共用的：改這裡會影響全部 30 種動畫，改之前要重產全部、逐張檢查。
"""
import math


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
    "k": 'stroke="#4b535e" stroke-width="3" stroke-linecap="round" fill="none"',          # 會往後跑的地面記號（有氧；縮圖不放）
    "w": 'stroke="#3f7fa8" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"',    # 水面（游泳）
    "o": 'stroke="#9aa3ae" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"',    # 跳繩的繩子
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


def circle_pts(c, r, n=24):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]



def view_label(sc, txt="正面看"):
    """錯誤示範改畫另一個角度時，左上角的灰字（例如「正面看」）。"""
    sc.text(txt, 22, 26, GRAY_TEXT, size=13, weight=600)


def tempo_prog(push, hold, back, start=0.0):
    """自訂節奏的進度函式（給「用甩的、放太快」這類錯誤示範用）：
    從 start 秒開始，用 push 秒到底、停 hold 秒、用 back 秒放回，之後停在起點直到 6 秒一圈結束。"""
    def f(t):
        t = t - start
        if t <= 0:
            return 0.0
        if t <= push:
            return ease(t / push)
        if t <= push + hold:
            return 1.0
        if t <= push + hold + back:
            return 1.0 - ease((t - push - hold) / back)
        return 0.0
    return f
