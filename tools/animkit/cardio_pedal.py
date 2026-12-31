"""三種踩踏有氧的動畫：飛輪（spin）、健身車（bike）、室外騎車（outdoor_cycle）。

側面看、人面向右，曲柄順時針轉＝往前騎。三種共用同一雙腿和同一組踩踏函式（foot_at、leg_at）：
- 曲柄繞中軸轉圈，兩個踏板差半圈；腳掌踩在踏板上，腳跟隨著轉圈微微抬起、放下，腳踝在踏板上方一點。
- 髖固定在坐墊上，膝蓋用 ik() 反算、往前彎。坐墊高度調到踏板在最低點時膝蓋彎約 30 度（接近伸直、沒有打直）。
- 6 秒 3 圈（一圈 2 秒，放慢示範）。
錯誤示範「膝蓋歪」側面看不出來，改畫正面：腿用 3D 座標算（每節實際長度固定）再投影成正面，
所以畫面上大腿、小腿的長度會變（透視縮短）。
"""
import math

from .cardio_core import conveyor, phase, rot, slow_label
from .core import (DUR, GRAY_TEXT, RED, YELLOW, Scene, add, circle_pts, ghost_caption, ik, lerp, top_label,
                   view_label)

MACHINE = "#5b6470"
FRAME = "#3a414b"
SKIN = "#eef0f3"

# 人體尺寸（跟 ground.py 一樣）
SHIN, THIGH, TORSO = 37.0, 39.0, 48.0
UA, FA = 30.0, 28.0
HEAD_R, HEAD_OFF = 12.0, 21.0
FLOOR = 182.0

# 踩踏：中軸、曲柄長、腳踝相對踏板的位置（腳掌的前段踩在踏板上）
R = 15.0
CY = 157.0
TURNS = 3
ANKLE_OFF, HEEL_OFF, TOE_OFF = (-10.0, -8.5), (-14.0, -6.0), (8.0, -6.0)
HIP_OFF = (-28.0, -65.0)          # 坐墊高度調對時，髖相對中軸的位置


# ───────────────────────── 小工具 ─────────────────────────
def up_dir(lean):
    """上身方向：lean＝往前（畫面右邊）傾幾度，0＝直立。"""
    a = math.radians(lean)
    return (math.sin(a), -math.cos(a))


def unit(v):
    d = math.sqrt(sum(c * c for c in v))
    return tuple(c / d for c in v)


def bezier(p0, p1, p2, n=10):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]) for s in (i / n for i in range(n + 1))]


def glute_arc(shoulder, hip, knee):
    """臀部的弧線（側面、人面向右）：從下背繞過髖後面到大腿上段（跟 ground.py 同一種畫法）。"""
    u = unit((shoulder[0] - hip[0], shoulder[1] - hip[1]))
    w = unit((knee[0] - hip[0], knee[1] - hip[1]))
    fu, fw = (-u[1], u[0]), (w[1], -w[0])
    back = unit((-(fu[0] + fw[0]), -(fu[1] + fw[1])))
    return bezier(add(add(hip, u, 13), fu, -2), add(hip, back, 16), add(add(hip, w, 15), fw, -2))


def ik3(base, tip, a, b, pole):
    """3D 兩節連桿：關節往 pole 那個方向彎。座標是 (x 往前, y 往下, z 往身體外側)。"""
    v = tuple(q - p for p, q in zip(base, tip))
    d = math.sqrt(sum(c * c for c in v))
    d = max(min(d, a + b - 1e-6), abs(a - b) + 1e-6)
    n = unit(v)
    along = (a * a + d * d - b * b) / (2 * d)
    h = math.sqrt(max(0.0, a * a - along * along))
    k = sum(p * c for p, c in zip(pole, n))
    side = unit(tuple(p - k * c for p, c in zip(pole, n)))
    return tuple(p + c * along + s * h for p, c, s in zip(base, n, side))


def arc(c, r, a0, a1, n=12):
    """圓弧：角度從正上方算起、順時針為正（跟曲柄角度同一種算法）。"""
    out = []
    for i in range(n + 1):
        a = math.radians(lerp(a0, a1, i / n))
        out.append((c[0] + r * math.sin(a), c[1] - r * math.cos(a)))
    return out


def arc_arrow(sc, c, r, a0, a1, sty="a", head=YELLOW, win=None):
    ps = arc(c, r, a0, a1)
    sc.poly(sty, lambda t: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win, sty=sty, head=head)


def floor(sc):
    sc.poly("f", lambda t: [(25, FLOOR), (300, FLOOR)])


# ───────────────────────── 踩踏（三種共用） ─────────────────────────
def crank(t, turns=TURNS, start=60.0):
    """近的那隻腳的曲柄角度：0＝最高點、90＝最前面、180＝最低點，順時針轉（往前踩）。"""
    return (start + 360.0 * phase(t, turns)) % 360.0


def foot_at(c, deg):
    """曲柄在 deg 度時的踏板、腳踝、腳跟、腳尖。腳跟在往上提的那半圈抬高一點、往下踩時放平。"""
    a = math.radians(deg)
    pedal = (c[0] + R * math.sin(a), c[1] - R * math.cos(a))
    tilt = 9.0 - 7.0 * math.sin(a)
    out = {"pedal": pedal, "tilt": tilt}
    for k, off in (("ankle", ANKLE_OFF), ("heel", HEEL_OFF), ("toe", TOE_OFF)):
        out[k] = rot(add(pedal, off), pedal, tilt)
    return out


def leg_at(hip, c, deg):
    f = foot_at(c, deg)
    f["knee"] = ik(hip, f["ankle"], THIGH, SHIN, -1)
    return f


def crank_arm(sc, c, deg):
    """一邊的曲柄和踏板。"""
    sc.poly("f", lambda t: [c, foot_at(c, deg(t))["pedal"]])

    def board(t):
        f = foot_at(c, deg(t))
        return [rot(add(f["pedal"], (dx, 0)), f["pedal"], f["tilt"]) for dx in (-6, 6)]
    sc.poly("f", board)


def rider_far(sc, c, hip, deg, sh, hand2):
    """遠的那邊（先畫）：手、曲柄、腿。"""
    sc.poly("p", lambda t: [sh(t), ik(sh(t), hand2(t), UA, FA, +1), hand2(t)])
    far = lambda t: deg(t) + 180.0
    crank_arm(sc, c, far)

    def leg(t):
        L = leg_at(hip(t), c, far(t))
        return [hip(t), L["knee"], L["ankle"]]
    sc.poly("p", leg)
    sc.poly("p", lambda t: [leg_at(hip(t), c, far(t))[k] for k in ("heel", "toe")])


def rider_near(sc, c, hip, deg, sh, head, hand, thigh="t", shin="p", glute="t", red_win=None, white_win=None):
    """近的那邊（後畫）：頭、上身、曲柄、腿、手。red_win 有給時，那段時間大腿、小腿改成紅色，其他時間白色。"""
    L = lambda t: leg_at(hip(t), c, deg(t))
    sc.dot(SKIN, head, HEAD_R)
    sc.poly("p", lambda t: [hip(t), sh(t)])
    crank_arm(sc, c, deg)
    sc.dot(MACHINE, lambda t: c, 5)
    sc.poly("p", lambda t: [L(t)["heel"], L(t)["toe"]])
    if red_win is None:
        sc.poly(shin, lambda t: [L(t)["knee"], L(t)["ankle"]])
        if glute:
            sc.poly(glute, lambda t: glute_arc(sh(t), hip(t), L(t)["knee"]))
        sc.poly(thigh, lambda t: [hip(t), L(t)["knee"]])
    else:
        for sty, win in (("p", white_win), ("r", red_win)):
            sc.poly(sty, lambda t: [hip(t), L(t)["knee"], L(t)["ankle"]], win=win)
    sc.poly("p", lambda t: [sh(t), ik(sh(t), hand(t), UA, FA, +1), hand(t)])


def seat(sc, hip, lift=0.0):
    """坐墊：髖的正下方，後面寬、前面窄長。"""
    x, y = hip[0], hip[1] + 11.5 + lift
    sc.poly("m", lambda t: [(x - 11, y), (x + 9, y)])


# ───────────────────────── 飛輪 ─────────────────────────
SP_C = (122.0, CY)
SP_HIP = add(SP_C, HIP_OFF)
SP_LEAN = 42.0
SP_SH = add(SP_HIP, up_dir(SP_LEAN), TORSO)
SP_HEAD = add(SP_SH, up_dir(28.0), HEAD_OFF)
SP_HAND, SP_HAND2 = add(SP_C, (46, -71)), add(SP_C, (54, -76))
SP_NODE = add(SP_C, (46, -46))                    # 前面的車架接點
SP_KNOB = add(SP_C, (34, -40))                    # 阻力旋鈕：在車架上、手搆得到
SP_FW, SP_FR = add(SP_C, (82, -5)), 25.0


def spin_bike(sc, deg):
    """飛輪車：前面一個大飛輪（裡面的十字跟著曲柄轉）、坐墊、把手、阻力旋鈕。"""
    x, y = SP_C
    floor(sc)
    sc.poly("f", lambda t: [SP_C, (x - 44, 178), (x - 52, 178)])                 # 後腳
    sc.poly("f", lambda t: [SP_FW, (SP_FW[0] + 32, 178), (SP_FW[0] + 38, 178)])  # 前腳
    sc.poly("f", lambda t: [SP_C, (SP_HIP[0] + 1, SP_HIP[1] + 12)])              # 坐墊桿
    sc.poly("f", lambda t: [SP_C, SP_NODE, SP_FW])                               # 車架、前叉
    sc.poly("f", lambda t: [SP_NODE, (x + 42, y - 69)])                          # 把手桿
    sc.poly("m", lambda t: [(x + 40, y - 67), (x + 58, y - 72)])                 # 把手
    sc.poly("m", lambda t: circle_pts(SP_FW, SP_FR))
    for off in (45.0, 135.0):
        sc.poly("c", lambda t, off=off: [add(SP_FW, up_dir(deg(t) + off), k * (SP_FR - 5)) for k in (-1, 1)])
    sc.dot(MACHINE, lambda t: SP_FW, 5)
    seat(sc, SP_HIP)
    knob_base = add(SP_KNOB, (6, 7))
    sc.poly("f", lambda t: [SP_KNOB, knob_base])
    sc.dot(MACHINE, lambda t: SP_KNOB, 6)


def spin():
    hip, sh = (lambda t: SP_HIP), (lambda t: SP_SH)
    head = lambda t: SP_HEAD
    hand, hand2 = (lambda t: SP_HAND), (lambda t: SP_HAND2)

    # 正確
    deg = lambda t: crank(t)
    sc = Scene("飛輪動畫（側面，放慢示範）：屁股往後坐在坐墊寬的地方，上身往前傾，手輕扶把手，阻力加夠，"
               "雙腳畫圓往前踩", 0.2)
    rider_far(sc, SP_C, hip, deg, sh, hand2)
    spin_bike(sc, deg)
    rider_near(sc, SP_C, hip, deg, sh, head, hand)
    arc_arrow(sc, SP_C, 37.0, 58, 98)
    slow_label(sc)
    sc.marker(1, lambda t: leg_at(SP_HIP, SP_C, deg(t))["ankle"], "往前踩", 64, 152, anchor="end")
    sc.marker(2, lambda t: SP_KNOB, "阻力加夠", 200, 116)
    correct = sc

    # 錯誤①：倒著踩 2 圈、突然停住，再重來。2 圈剛好回到原來的角度，接回開頭不會跳
    BACK_T, HOLD_A = 3.4, 60.0

    def deg1(t):
        if t <= BACK_T:                                   # 起步慢慢加速（0.8 秒），之後等速，到底直接停住
            a, v = 0.8, 720.0 / (BACK_T - 0.4)
            d = v * t * t / (2 * a) if t < a else v * (t - a / 2)
        else:                                             # 急停的反彈：很快就停
            u = t - BACK_T
            d = 720.0 + 9.0 * math.sin(2 * math.pi * u / 0.4) * max(0.0, 1 - u / 0.6)
        return HOLD_A - d

    def jolt(t):
        """急停時上身往前衝一下再回來。"""
        u = t - BACK_T
        return 7.0 * math.sin(math.pi * u / 0.6) if 0 < u < 0.6 else 0.0

    sh1 = lambda t: add(SP_HIP, up_dir(SP_LEAN + jolt(t)), TORSO)
    head1 = lambda t: add(sh1(t), up_dir(28.0 + 1.5 * jolt(t)), HEAD_OFF)
    go, stop = [(0.0, BACK_T)], [(BACK_T, DUR + 1)]
    sc = Scene("錯誤示範（側面）：飛輪倒著踩，踩了兩圈又突然停住，膝蓋受力很大", 4.4)
    rider_far(sc, SP_C, hip, deg1, sh1, hand2)
    spin_bike(sc, deg1)
    rider_near(sc, SP_C, hip, deg1, sh1, head1, hand, red_win=stop, white_win=go)
    arc_arrow(sc, SP_C, 37.0, 104, 66, sty="x", head=RED)
    sc.dot(RED, lambda t: leg_at(SP_HIP, SP_C, deg1(t))["knee"], 9, win=stop, pulse=True)
    sc.text("倒著踩", 64, 152, RED, size=14, anchor="end", win=go)
    sc.text("急停！", 64, 152, RED, size=14, anchor="end", win=stop)
    sc.cross()
    top_label(sc, "倒踩又急停")
    wrong1 = sc

    # 錯誤②：轉速是正確的 2 倍多（6 秒 7 圈），阻力 0，屁股在坐墊上彈
    FAST = 7
    deg2 = lambda t: crank(t, FAST)

    def bounce(t):
        """曲柄轉到水平時兩隻腳都沒踩到底，屁股離開坐墊；轉到垂直時落回坐墊（這樣腿才搆得到踏板）。"""
        return 7.0 * math.sin(math.radians(deg2(t))) ** 2

    hip2 = lambda t: add(SP_HIP, (0, -bounce(t)))
    sh2 = lambda t: add(hip2(t), up_dir(SP_LEAN + 0.5 * bounce(t)), TORSO)
    head2 = lambda t: add(sh2(t), up_dir(28.0), HEAD_OFF)
    sc = Scene("錯誤示範（側面）：飛輪阻力轉到 0，雙腳踩得很快，屁股在坐墊上彈上彈下", 0.6)
    rider_far(sc, SP_C, hip2, deg2, sh2, hand2)
    spin_bike(sc, deg2)
    rider_near(sc, SP_C, hip2, deg2, sh2, head2, hand, thigh="r", shin="r", glute="r")
    sc.ring(RED, lambda t: SP_KNOB, 9)
    sc.text("阻力 0", 200, 116, RED, size=15)
    sc.text("踩很快", 74, 113, RED, size=14, anchor="end")
    sc.cross()
    top_label(sc, "踩快沒阻力")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 健身車（直立式） ─────────────────────────
BK_C = (138.0, CY)
BK_HIP = add(BK_C, HIP_OFF)
BK_LEAN = 12.0
BK_SH = add(BK_HIP, up_dir(BK_LEAN), TORSO)
BK_HEAD = add(BK_SH, up_dir(8.0), HEAD_OFF)
BK_HAND, BK_HAND2 = add(BK_C, (27, -85)), add(BK_C, (33, -88))
BK_SHELL = [(-13, 13), (-15, -8), (-4, -20), (30, -32), (50, -32), (58, -22), (62, 13)]     # 機殼的外框（相對中軸）
BK_LOW = 26.0                                                                            # 錯誤②：坐墊低多少


def bike_machine(sc, seat_low=0.0):
    """直立式健身車：機殼把裡面都包住（沒有外露的飛輪）、直立的控制台、直立的把手。"""
    x, y = BK_C
    shell = [add(BK_C, p) for p in BK_SHELL]
    floor(sc)
    sc.items.append(("polygon", ("#262c34", shell), None))
    hx, hy = BK_HIP[0], BK_HIP[1]
    drop = seat_low
    top = (hx + 1 + drop * 0.42, hy + 12 + drop)
    sc.poly("f", lambda t: [(x - 8, y - 10), top])                       # 坐墊桿
    sc.poly("f", lambda t: [(x - 40, 179), (x - 12, 172)])               # 後腳
    for p, q in zip(shell, [*shell[1:], shell[0]]):                      # 一段一段畫，轉角才是圓的
        sc.poly("m", lambda t, p=p, q=q: [p, q])
    sc.poly("m", lambda t: [(x + 42, y - 32), (x + 46, y - 92)])         # 控制台的柱子
    sc.poly("m", lambda t: [(x + 40, y - 106), (x + 51, y - 88)])        # 螢幕
    sc.poly("f", lambda t: [(x + 44, y - 64), (x + 30, y - 66), (x + 28, y - 76)])
    sc.poly("m", lambda t: [(x + 28, y - 76), (x + 26, y - 94)])         # 直立的把手
    seat(sc, (hx + drop * 0.42, hy + drop))


def bike():
    hip, sh = (lambda t: BK_HIP), (lambda t: BK_SH)
    head = lambda t: BK_HEAD
    hand, hand2 = (lambda t: BK_HAND), (lambda t: BK_HAND2)
    deg = lambda t: crank(t)

    sc = Scene("健身車動畫（側面，放慢示範）：上身坐直，手扶直立的把手，踏板在最低點時腿接近伸直，"
               "膝蓋對著腳，雙腳畫圓往前踩", 0.6)
    rider_far(sc, BK_C, hip, deg, sh, hand2)
    bike_machine(sc)
    rider_near(sc, BK_C, hip, deg, sh, head, hand)
    slow_label(sc)
    L = lambda t: leg_at(BK_HIP, BK_C, deg(t))
    sc.marker(1, lambda t: L(t)["knee"], "膝蓋對腳", 216, 112)
    sc.marker(2, lambda t: (BK_HIP[0] - 12, BK_HIP[1] + 10), "坐墊調夠高", 84, 134, anchor="end")
    correct = sc

    wrong1 = front_view("bike")

    # 錯誤②：坐墊太低
    hip2p = add(BK_HIP, (BK_LOW * 0.42, BK_LOW))
    sh2p = add(hip2p, up_dir(8.0), TORSO)
    head2p = add(sh2p, up_dir(6.0), HEAD_OFF)
    hip2, sh2, head2 = (lambda t: hip2p), (lambda t: sh2p), (lambda t: head2p)
    sc = Scene("錯誤示範（側面）：健身車坐墊太低，踏板在最低點時膝蓋還彎很多，踩到最高點膝蓋抬得很高、快頂到上身", 0.7)
    rider_far(sc, BK_C, hip2, deg, sh2, hand2)
    bike_machine(sc, BK_LOW)
    rider_near(sc, BK_C, hip2, deg, sh2, head2, hand, thigh="r", shin="r", glute=None)
    # 正確的坐墊高度（往後面多畫一點，才不會被人擋住）＋往上調的灰箭頭
    sx, sy = BK_HIP[0], BK_HIP[1] + 11.5
    sc.poly("g", lambda t: [(sx - 24, sy), (sx + 9, sy)])
    sc.arrow((sx - 14, sy + 20), (sx - 14, sy + 15), sty="g", head=GRAY_TEXT)
    sc.text("坐墊太低", 82, 130, RED, size=14, anchor="end")
    sc.cross()
    top_label(sc, "腿伸不直")
    ghost_caption(sc, "灰色虛線＝正確的坐墊高度，腿才伸得開")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 室外騎車 ─────────────────────────
# 輪子跟路面同速、不打滑：6 秒前進 OC_K 格路面記號＝輪子剛好轉 OC_TURNS 圈
OC_GAP, OC_K, OC_TURNS = 60.0, 13, 4
OC_WR = OC_K * OC_GAP / (2 * math.pi * OC_TURNS)         # 輪子外緣的半徑（約 31）
OC_C = (132.0, CY)
OC_HIP = add(OC_C, HIP_OFF)
OC_LEAN = 40.0
OC_SH = add(OC_HIP, up_dir(OC_LEAN), TORSO)
OC_HEAD = add(OC_SH, up_dir(24.0), HEAD_OFF)
OC_HAND, OC_HAND2 = add(OC_C, (45, -72)), add(OC_C, (53, -77))
OC_AXLE_Y = FLOOR - 2 - OC_WR
OC_RW, OC_FW = (OC_C[0] - 45.0, OC_AXLE_Y), (OC_C[0] + 63.0, OC_AXLE_Y)


def road(sc):
    sc.poly("f", lambda t: [(10, FLOOR), (310, FLOOR)])
    conveyor(sc, "k", lambda u: [(310 - u, 190), (292 - u, 190)], 300.0, OC_GAP, OC_K)


def bicycle(sc):
    """腳踏車：兩個輪子（輪輻跟著路面速度轉）、車架、鏈條、坐墊、把手。"""
    x, y = OC_C
    seat_top, seat_node = (OC_HIP[0] + 1, OC_HIP[1] + 12), add(OC_C, (-20.5, -44))
    head_top, head_low = add(OC_C, (38, -60)), add(OC_C, (42, -46))
    wheel_deg = lambda t: 360.0 * OC_TURNS * t / DUR
    for ax in (OC_RW, OC_FW):
        for off in (0.0, 60.0, 120.0):
            sc.poly("c", lambda t, ax=ax, off=off: [add(ax, up_dir(wheel_deg(t) + off), k * (OC_WR - 9)) for k in (-1, 1)])
        sc.poly("m", lambda t, ax=ax: circle_pts(ax, OC_WR - 4.5, 32))
        sc.dot(MACHINE, lambda t, ax=ax: ax, 4)
    for tube in ([OC_RW, OC_C, seat_top], [OC_RW, seat_node, head_top], [OC_C, head_low],
                 [add(OC_C, (36, -70)), head_top, head_low, OC_FW]):
        sc.poly("f", lambda t, tube=tube: tube)
    sc.poly("m", lambda t: [(x + 36, y - 68), (x + 57, y - 73)])            # 把手
    seat(sc, OC_HIP)


def outdoor_cycle():
    hip, sh = (lambda t: OC_HIP), (lambda t: OC_SH)
    head = lambda t: OC_HEAD
    hand, hand2 = (lambda t: OC_HAND), (lambda t: OC_HAND2)
    deg = lambda t: crank(t)
    sc = Scene("室外騎車動畫（側面，放慢示範）：騎腳踏車往右前進，手扶把手、上身往前傾，"
               "踏板在最低點時腿接近伸直，膝蓋對著腳，雙腳畫圓往前踩", 0.2)
    road(sc)
    rider_far(sc, OC_C, hip, deg, sh, hand2)
    bicycle(sc)
    rider_near(sc, OC_C, hip, deg, sh, head, hand)
    slow_label(sc)
    sc.arrow((252, 82), (278, 82))
    sc.marker(1, lambda t: leg_at(OC_HIP, OC_C, deg(t))["knee"], "膝蓋對腳", 232, 62)
    return sc, front_view("outdoor_cycle"), None


# ───────────────────────── 正面看：膝蓋往外歪（健身車、室外騎車共用） ─────────────────────────
# 3D 座標：(x 往前, y 往下, z 往身體外側)，x、y 跟側面圖同一組數字；正面看＝(中線 ± z, y)。
# 每節 3D 長度固定，畫面上的大腿、小腿會有透視縮短。
FV_X = 150.0
FV_HIP, FV_FOOT, FV_SH = 10.0, 18.0, 18.0


def front_view(kind):
    bike_ = kind == "bike"
    c, hip, sh, head, hand, hz = ((BK_C, BK_HIP, BK_SH, BK_HEAD, BK_HAND, 19.0) if bike_
                                  else (OC_C, OC_HIP, OC_SH, OC_HEAD, OC_HAND, 31.0))
    at = lambda s, z, y: (FV_X + s * z, y)
    name = "健身車" if bike_ else "室外騎車"
    sc = Scene(f"錯誤示範（正面）：{name}踩的時候膝蓋往外歪，沒有跟腳上下一直線（往內歪也一樣不對）", 0.7)
    floor(sc)
    # 上身：肩線、兩側、髖
    sc.dot(SKIN, lambda t: (FV_X, head[1]), HEAD_R)
    sc.poly("p", lambda t: [at(-1, FV_SH, sh[1]), at(1, FV_SH, sh[1]), at(1, FV_HIP, hip[1]), at(-1, FV_HIP, hip[1]),
                            at(-1, FV_SH, sh[1])])
    if bike_:
        for s in (-1, 1):
            sc.poly("f", lambda t, s=s: [(FV_X, 178), at(s, 34, 179)])                     # 底座
            sc.poly("m", lambda t, s=s: [at(s, 4, 129), at(s, 4, 172)])                    # 機殼（正面看很窄）
    else:
        sc.poly("f", lambda t: [(FV_X - 8, OC_AXLE_Y), (FV_X + 8, OC_AXLE_Y)])
        sc.poly("m", lambda t: [(FV_X, FLOOR - 6.5), (FV_X, FLOOR - 2 - 2 * OC_WR + 4.5)])  # 前輪（正面看很窄）

    deg = lambda t, s: crank(t) + (0.0 if s < 0 else 180.0)     # 人的右腳在畫面左邊，跟側面圖近的那隻同步

    def leg(t, s):
        f = foot_at(c, deg(t, s))
        k = ik3((*hip, FV_HIP), (*f["ankle"], FV_FOOT), THIGH, SHIN, (0.35, 0.0, 1.0))
        return f, k

    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: [at(s, FV_FOOT, 94), at(s, FV_FOOT, 172)])
        py = lambda t, s=s: foot_at(c, deg(t, s))["pedal"][1]
        sc.poly("f", lambda t, s=s, py=py: [at(s, 11, c[1]), at(s, 11, py(t)), at(s, 25, py(t))])
        sc.poly("p", lambda t, s=s, py=py: [at(s, FV_FOOT - 2, py(t) - 6), at(s, FV_FOOT + 5, py(t) - 6)])
        sc.poly("r", lambda t, s=s: [at(s, FV_HIP, hip[1]), at(s, leg(t, s)[1][2], leg(t, s)[1][1]),
                                     at(s, FV_FOOT, leg(t, s)[0]["ankle"][1])])
    # 把手、控制台在人的前面，後畫
    if bike_:
        sc.poly("m", lambda t: [(FV_X, 128), (FV_X, c[1] - 92)])
        sc.poly("m", lambda t: [(FV_X - 10, c[1] - 98), (FV_X + 10, c[1] - 98)])
        sc.poly("f", lambda t: [at(-1, hz, c[1] - 74), at(1, hz, c[1] - 74)])
        for s in (-1, 1):
            sc.poly("m", lambda t, s=s: [at(s, hz, c[1] - 76), at(s, hz, c[1] - 94)])
    else:
        sc.poly("f", lambda t: [at(-1, 8, OC_AXLE_Y), at(-1, 8, 114), at(1, 8, 114), at(1, 8, OC_AXLE_Y)])   # 前叉
        sc.poly("f", lambda t: [(FV_X, 114), (FV_X, c[1] - 69)])
        sc.poly("m", lambda t: [at(-1, 37, c[1] - 69), at(1, 37, c[1] - 69)])
    for s in (-1, 1):
        def arm(t, s=s):
            e = ik3((*sh, FV_SH), (*hand, hz), UA, FA, (-0.2, 0.7, 0.7))
            return [at(s, FV_SH, sh[1]), at(s, e[2], e[1]), at(s, hz, hand[1])]
        sc.poly("p", arm)
    sc.cross()
    view_label(sc, "正面看")
    top_label(sc, "膝蓋往外歪")
    ghost_caption(sc, "灰色虛線＝正確：膝蓋和腳上下一直線")
    return sc


BUILDERS = {"spin": spin, "bike": bike, "outdoor_cycle": outdoor_cycle}
