"""腹斜肌捲腹的動畫（oblique_crunch），12-31 畫。跟一般捲腹（trunk.py 的 ab_crunch）是同一台機器，座椅轉到側邊。

整個人和機台用同一組 3D 座標算，再用斜上方的鏡頭投影到畫面，所以三張圖是同一個人、同一台機器：
- 座標：x＝人的左手邊、y＝往上、z＝機器的正前方；原點＝坐著時兩髖中間。
- 座椅（連同骨盆、兩條腿）轉向人的右手邊 SEAT 度；握把裝在擺臂上，擺臂只會往機器的正前方（z）轉，
  所以上身是往 z 方向捲。骨盆朝右前、上身往正前捲，靠近的是「左邊肋骨」和「左邊骨盆」：縮短、出力的是左邊腰側。
- 正確動畫和錯誤②的鏡頭在人的正前方偏一邊：機器正前方在畫面上是右下，轉過去的膝蓋在左下，兩個方向一眼分得開。
  錯誤①的鏡頭在正側面（人面向右，跟一般捲腹那張一樣）。
透視縮短：大腿、手臂、上身在畫面上的長度會變，3D 裡的長度固定（上身是一段一段等長接起來的弧線）。
"""
import math

from .core import (GRAY_TEXT, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ghost_caption, lerp, phase_labels, prog,
                   tempo_prog, top_label, view_label)

MACHINE = "#5b6470"
SKIN = "#eef0f3"

# 人的尺寸（3D，固定）
TORSO, THIGH, SHIN = 68.0, 48.0, 40.0
UA, FA = 27.0, 25.0
HEAD_R, HEAD_OFF = 12.0, 20.0
SH_W, HIP_W, WAIST_W = 20.0, 11.0, 9.5      # 肩、髖、腰側離身體中線
N = 14                                      # 上身分成幾小段

SEAT = 50.0                                 # 座椅轉到側邊幾度
CURL, CURL_PW = 62.0, 1.15                  # 捲到底時上端比下端多彎幾度、彎的分布
FLOOR_Y = -47.0
ANKLE_Y = FLOOR_Y + 4.0


# ───────────────────────── 3D 小工具 ─────────────────────────
def v_add(p, q, k=1.0):
    return tuple(a + b * k for a, b in zip(p, q))


def v_unit(v):
    d = math.sqrt(sum(c * c for c in v))
    return tuple(c / d for c in v)


def v_lerp(p, q, s):
    return tuple(a + (b - a) * s for a, b in zip(p, q))


def ik3(base, tip, a, b, pole):
    """3D 兩節連桿：關節往 pole 那個方向彎。"""
    v = v_add(tip, base, -1.0)
    d = math.sqrt(sum(c * c for c in v))
    d = max(min(d, a + b - 1e-6), abs(a - b) + 1e-6)
    n = v_unit(v)
    along = (a * a + d * d - b * b) / (2 * d)
    h = math.sqrt(max(0.0, a * a - along * along))
    k = sum(p * c for p, c in zip(pole, n))
    side = v_unit(tuple(p - k * c for p, c in zip(pole, n)))
    return tuple(p + c * along + s * h for p, c, s in zip(base, n, side))


def camera(az, el, cx, cy):
    """鏡頭：az＝機器正前方往畫面右邊偏幾度（0＝正面看、90＝側面看人面向右），el＝從上面往下看幾度。"""
    a, e = math.radians(az), math.radians(el)

    def f(p):
        x, y, z = p
        sx = x * math.cos(a) + z * math.sin(a)
        near = z * math.cos(a) - x * math.sin(a)
        return (cx + sx, cy - (y * math.cos(e) - near * math.sin(e)))
    return f


# ───────────────────────── 人的姿勢 ─────────────────────────
def pelvis_axes(turn):
    """骨盆轉向右手邊 turn 度：回傳 (骨盆的前方, 骨盆的左方)。"""
    r = math.radians(turn)
    return (-math.sin(r), 0.0, math.cos(r)), (math.cos(r), 0.0, math.sin(r))


def pose(k, turn=SEAT, straight=0.0, lift=0.0, head_nod=8.0):
    """k＝捲的程度（0 坐直、1 捲到底）。turn＝座椅角度。straight＝整個上身直直往前倒幾度（錯誤①）。lift＝屁股離開椅面多少。"""
    fwd, left = pelvis_axes(turn)
    hip = (0.0, lift, lift * 0.6)
    tilt = lambda s: straight + CURL * k * s ** CURL_PW
    spine, p = [hip], hip
    for i in range(N):
        a = math.radians(tilt((i + 0.5) / N))
        p = v_add(p, (0.0, math.cos(a), math.sin(a)), TORSO / N)
        spine.append(p)

    def axes(s):
        """上身第 s（0～1）處的 (往上, 往前, 往左)：下端跟骨盆同方向，往上慢慢轉成朝機器正前方。"""
        a = math.radians(tilt(s))
        up, nz = (0.0, math.cos(a), math.sin(a)), (0.0, -math.sin(a), math.cos(a))
        w = math.radians(turn * (1.0 - min(1.0, s / 0.8)))
        lf = v_add(tuple(c * math.sin(w) for c in nz), (1.0, 0.0, 0.0), math.cos(w))
        fr = v_add(tuple(c * math.cos(w) for c in nz), (1.0, 0.0, 0.0), -math.sin(w))
        return up, fr, lf

    def flank(side, s0=0.0, s1=0.62):
        """腰側的弧線：從骨盆側邊到肋骨側邊。side=+1 左邊、-1 右邊。"""
        out = []
        for i in range(N + 1):
            s = i / N
            if s0 - 1e-9 <= s <= s1 + 1e-9:
                out.append(v_add(v_add(spine[i], axes(s)[2], side * WAIST_W), axes(s)[1], 3.0))
        return out

    up1, fr1, _ = axes(1.0)
    neck = spine[-1]
    a = math.radians(tilt(1.0) + head_nod * max(k, 0.0))
    head = v_add(neck, (0.0, math.cos(a), math.sin(a)), HEAD_OFF)
    out = {"hip": hip, "spine": spine, "neck": neck, "head": head, "up": up1, "front": fr1, "flank": flank,
           "nose": v_add(head, (0.0, -math.sin(a), math.cos(a)), HEAD_R)}
    hd = handles(neck)
    out["yoke"] = hd
    for s in (-1, 1):
        h = v_add(hip, left, s * HIP_W)
        h0 = v_add((0.0, 0.0, 0.0), left, s * HIP_W)
        ankle = v_add(v_add(h0, fwd, THIGH), (0.0, ANKLE_Y, 0.0))
        out["hip", s] = h
        out["ankle", s] = ankle
        out["knee", s] = ik3(h, ankle, THIGH, SHIN, v_add(fwd, (0.0, 1.0, 0.0), 0.6))
        out["toe", s] = v_add(v_add(ankle, fwd, 13.0), (0.0, -3.0, 0.0))
        out["heel", s] = v_add(v_add(ankle, fwd, -4.0), (0.0, -3.0, 0.0))
        sh = v_add(neck, (s * SH_W, 0.0, 0.0))
        hand = hd["grip", s]
        out["sh", s], out["hand", s] = sh, hand
        out["elbow", s] = ik3(sh, hand, UA, FA, v_add(v_add((s * 0.6, 0.0, 0.0), up1, -1.0), fr1, 0.7))
    return out


# ───────────────────────── 機台 ─────────────────────────
# 擺臂繞背後的橫軸 PIV 往機器正前方轉；轉幾度由脖子的位置決定（擺臂一直在肩膀後面）。
PIV = (0.0, 14.0, -16.0)
BRACKET_Z = -25.0                           # 撐住轉軸的支架在背後多遠
GRIP_X = 31.0
YOKE = {"mid": (0.0, 80.0, -14.0), "end": (GRIP_X, 80.0, -14.0), "grip": (GRIP_X, 80.0, 9.0),
        "tip": (GRIP_X, 80.0, 14.0)}
_A0 = math.atan2(0.0 - PIV[2], TORSO - PIV[1])


def handles(neck):
    phi = math.atan2(neck[2] - PIV[2], neck[1] - PIV[1]) - _A0

    def r(p, sx=1):
        y, z = p[1] - PIV[1], p[2] - PIV[2]
        return (sx * p[0], PIV[1] + y * math.cos(phi) - z * math.sin(phi), PIV[2] + y * math.sin(phi) + z * math.cos(phi))
    return {(k, s): r(YOKE[k], s) for k in YOKE for s in (-1, 1)}


def seat_pad(turn, w=17.0, back=-14.0, front=20.0, y=-9.0):
    fwd, left = pelvis_axes(turn)
    c = [v_add(v_add((0.0, y, 0.0), fwd, f), left, s) for f, s in ((back, -w), (back, w), (front, w), (front, -w))]
    return c + c[:1]


def machine(sc, cam, ps, turn=SEAT):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    arm = [cam(p) for p in ((0.0, -24.0, 0.0), (0.0, -24.0, BRACKET_Z), (0.0, PIV[1], BRACKET_Z), PIV)]
    sc.poly("f", lambda t: arm)                                                                  # 從椅腳往後往上，撐住擺臂的轉軸
    x = cam((0.0, -9.0, 0.0))[0]
    sc.poly("f", lambda t: [(x, cam((0.0, -9.0, 0.0))[1]), (x, 182)])                            # 椅腳
    # 擺臂：背後一支直的、肩膀後面一支橫的（兩邊往前伸的握把在 grips）
    sc.poly("m", lambda t: [cam(PIV), cam(ps(t)["yoke"]["mid", 1])])
    sc.poly("m", lambda t: [cam(ps(t)["yoke"]["end", s]) for s in (-1, 1)])
    sc.dot(MACHINE, lambda t: cam(PIV), 6)
    pad = [cam(p) for p in seat_pad(turn)]
    sc.poly("m", lambda t: pad)
    sc.items.append(("polygon", (MACHINE, pad[:4]), None))


def grips(sc, cam, ps):
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: [cam(ps(t)["yoke"]["end", s]), cam(ps(t)["yoke"]["tip", s])])


def legs(sc, cam, ps, sty="p", feet=True):
    for s in (-1, 1):
        sc.poly(sty, lambda t, s=s: [cam(ps(t)[k, s]) for k in ("hip", "knee", "ankle")])
        if feet:
            sc.poly(sty, lambda t, s=s: [cam(ps(t)[k, s]) for k in ("heel", "toe")])


def pelvis(sc, cam, ps, sty="p"):
    sc.poly(sty, lambda t: [cam(ps(t)["hip", s]) for s in (-1, 1)])


def spine(sc, cam, ps, sty="p", i0=0, i1=N):
    sc.poly(sty, lambda t: [cam(p) for p in ps(t)["spine"][i0:i1 + 1]])


def upper(sc, cam, ps, face=True):
    """肩膀、頭、手臂（在身體前面，最後畫）。"""
    sc.poly("p", lambda t: [cam(ps(t)["sh", s]) for s in (-1, 1)])
    sc.dot(SKIN, lambda t: cam(ps(t)["head"]), HEAD_R)
    if face:
        sc.dot(MACHINE, lambda t: cam(ps(t)["nose"]), 3.0)                                       # 臉朝的方向
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [cam(ps(t)[k, s]) for k in ("sh", "elbow", "hand")])


def memo(fn):
    """同一個時間點的姿勢只算一次。"""
    cache = {}

    def g(t):
        k = round(t, 4)
        if k not in cache:
            cache[k] = fn(t)
        return cache[k]
    return g


# 右邊「從上面看」小框：同一組 3D 座標從正上方往下看，機器的正前方朝畫面下方。
# （放右邊是因為做清單縮圖的 make_thumbs.py 可以用 INSET_X 把右邊的小框拿掉）
BOX = (216.0, 46.0, 314.0, 150.0)
BOX_C, BOX_K = (272.0, 91.0), 0.75


def inset(sc, ps, turn, ghost_turn=None):
    x0, y0, x1, y1 = BOX
    sc.poly("c", lambda t: [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
    sc.text("從上面看", x0 + 6, y0 + 15, GRAY_TEXT, size=12, weight=600)

    def at(p):
        return (BOX_C[0] + p[0] * BOX_K, BOX_C[1] + p[2] * BOX_K)
    pad = [at(p) for p in seat_pad(turn)]
    sc.items.append(("polygon", (MACHINE, pad[:4]), None))
    sc.poly("m", lambda t: pad)
    if ghost_turn is not None:
        g = pose(0.0, turn=ghost_turn)
        for s in (-1, 1):
            sc.poly("g", lambda t, s=s: [at(g["hip", s]), at(g["knee", s])])
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [at(ps(t)["hip", s]), at(ps(t)["knee", s])])
    sc.poly("p", lambda t: [at(ps(t)["sh", s]) for s in (-1, 1)])
    sc.dot(SKIN, lambda t: at(ps(t)["head"]), 8)
    sc.dot(MACHINE, lambda t: add(at(ps(t)["head"]), (0, 6)), 2.4)


# ───────────────────────── 三張圖 ─────────────────────────
FRONT = camera(28.0, 20.0, 134.0, 119.0)
SIDE = camera(90.0, 12.0, 116.0, 128.0)
LUMB = 8                                    # 上身鏈條的前 8 段＝下背、腹部那一段


def curl_arrow(sc, cam, a0, a1, win, r=96.0, x=30.0, n=14):
    """捲的方向：繞腰、往機器正前方轉的弧形箭頭（3D 算好再投影）。"""
    ps = []
    for i in range(n + 1):
        a = math.radians(lerp(a0, a1, i / n))
        ps.append(cam((x, 17.0 + r * math.cos(a), r * math.sin(a))))
    sc.poly("a", lambda t: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


def oblique_crunch():
    cam = FRONT
    ps = memo(lambda t: pose(prog(t)))
    sc = Scene("腹斜肌捲腹動畫：座椅轉到側邊坐穩，雙手握住肩膀上方的握把，用腰側把上身斜斜地往前往下捲 2 秒，停 1 秒，"
               "慢慢回來 3 秒；右邊小圖是從上面看，座椅和大腿朝斜前方、肩膀朝正前方", 1.5)
    machine(sc, cam, ps)
    legs(sc, cam, ps)
    pelvis(sc, cam, ps)
    grips(sc, cam, ps)
    spine(sc, cam, ps)
    sc.poly("t", lambda t: [cam(p) for p in ps(t)["flank"](1)])
    upper(sc, cam, ps)
    inset(sc, ps, SEAT)
    curl_arrow(sc, cam, 22, 52, W_PUSH)
    curl_arrow(sc, cam, 52, 22, W_BACK)
    phase_labels(sc, 205, 28, "斜斜往下捲 2 秒", "慢慢回來 3 秒")
    sc.marker(1, lambda t: cam(v_lerp(ps(t)["hip"], ps(t)["hip", -1], 0.4)), "屁股坐穩", 90, 108, anchor="end")
    sc.marker(2, lambda t: cam(ps(t)["knee", -1]), "座椅轉到側邊", 95, 154, anchor="end")
    correct = sc

    f = [tempo_prog(0.4, 0.2, 0.7, st) for st in (0.3, 2.3, 4.3)]
    sw = lambda t: sum(g(t) for g in f)
    cam1 = SIDE
    ps1 = memo(lambda t: pose(0.0, straight=55.0 * sw(t), lift=9.0 * sw(t)))
    sc = Scene("錯誤示範（側面）：腹斜肌捲腹用甩的，0.4 秒就從髖部把整個上身甩下去，上身沒有捲、屁股離開椅面", 0.8)
    machine(sc, cam1, ps1)
    legs(sc, cam1, ps1)
    grips(sc, cam1, ps1)
    g1 = memo(lambda t: pose(prog(t)))
    spine(sc, cam1, g1, "g")
    sc.poly("g", lambda t: circle_pts(cam1(g1(t)["head"]), HEAD_R), win=[(0.5, 5.4)])
    spine(sc, cam1, ps1, "p", LUMB - 1)
    spine(sc, cam1, ps1, "r", 0, LUMB)
    pelvis(sc, cam1, ps1, "r")
    upper(sc, cam1, ps1, face=False)
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "做太快、用甩的")
    sc.text("0.4 秒甩下去", 8, 66, RED, size=14)
    sc.text("屁股離開椅面", 8, 140, RED, size=13)
    ghost_caption(sc, "灰色虛線＝正確：慢慢捲，屁股坐穩")
    wrong1 = sc

    ps2 = memo(lambda t: pose(prog(t), turn=0.0))
    ok = pose(0.0)
    sc = Scene("錯誤示範：腹斜肌捲腹座椅沒轉到側邊，膝蓋朝正前方，上身只是往正前方捲，變成一般捲腹", 2.5)
    machine(sc, cam, ps2, 0.0)
    legs(sc, cam, lambda t: ok, "g", feet=False)
    legs(sc, cam, ps2)
    pelvis(sc, cam, ps2)
    grips(sc, cam, ps2)
    spine(sc, cam, ps2, "p", LUMB - 1)
    spine(sc, cam, ps2, "r", 0, LUMB)
    upper(sc, cam, ps2)
    inset(sc, ps2, 0.0, SEAT)
    sc.cross()
    top_label(sc, "座椅沒轉")
    sc.text("主要練到", 14, 88, RED, size=14)
    sc.text("腹部正面", 14, 110, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確：座椅轉到側邊再捲")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"oblique_crunch": oblique_crunch}
