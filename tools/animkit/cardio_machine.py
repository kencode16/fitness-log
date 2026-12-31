"""三台有氧器材的動畫：划船機（rower）、橢圓機（elliptical）、登階機（stair）。都是側面看，人面向右。

- rower：6 秒剛好划一下（拉 2 秒、回程 4 秒）。坐著時左右手腳同時動，側面看完全重疊，所以手腳各畫一條。
- elliptical：6 秒 3 圈。踏板掛在一根連桿上，連桿後端接飛輪的曲柄（轉圓圈）、前端接活動把手的下端（前後擺），
  踏板的橢圓軌跡是這組連桿真的算出來的，所以同一側的腳往前時，把手一定往後。
- stair：6 秒 4 階，每隻腳 3 秒一輪（踩著 2 秒、抬腳 1 秒）。踩著的腳跟階梯同速往左下方走，不會打滑。
手腳每一節的長度都固定，膝蓋、手肘用 core.ik() 反算。
"""
import math

from .cardio_core import conveyor, phase, rot, slow_label
from .core import (DUR, RED, YELLOW, Scene, add, circle_pts, ease, ghost_caption, ik, lerp, lerp2, top_label)

MACHINE = "#5b6470"
SKIN = "#eef0f3"
KNEE, ELBOW = -1, +1          # ik() 的方向：人面向右時膝蓋往前、手肘往後（往下）


# ───────────────────────── 小工具 ─────────────────────────
def up_dir(lean):
    """上身方向：lean＝往前（畫面右邊）傾幾度，負的＝往後仰，0＝直立。"""
    a = math.radians(lean)
    return (math.sin(a), -math.cos(a))


def key(t, *ks):
    """關鍵點 (秒, 值)：兩點之間平順地走，頭尾停住。"""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return ks[-1][1]


def unit(v):
    d = math.hypot(*v)
    return (v[0] / d, v[1] / d)


def bezier(p0, p1, p2, n=10):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]) for s in (i / n for i in range(n + 1))]


def glute_arc(shoulder, hip, knee, k=1.0):
    """臀部的弧線（側面、人面向右）：從下背繞過髖後面到大腿上段（跟 ground.py 同一種畫法）。"""
    u = unit((shoulder[0] - hip[0], shoulder[1] - hip[1]))
    w = unit((knee[0] - hip[0], knee[1] - hip[1]))
    fu, fw = (-u[1], u[0]), (w[1], -w[0])
    back = unit((-(fu[0] + fw[0]), -(fu[1] + fw[1])))
    return bezier(add(add(hip, u, 13 * k), fu, -2), add(hip, back, 16 * k), add(add(hip, w, 15 * k), fw, -2))


def foot_pts(ankle, deg=0.0, heel=-4.0, toe=17.0):
    """腳掌：deg＝腳尖往下壓幾度（負的＝腳尖翹起來）。"""
    return [rot(add(ankle, (heel, 2.5)), ankle, deg), rot(add(ankle, (toe, 2.5)), ankle, deg)]


# ───────────────────────── 划船機 ─────────────────────────
RW_SHIN, RW_THIGH, RW_TORSO, RW_UA, RW_FA = 37.0, 39.0, 48.0, 30.0, 28.0
RW_HEAD_R, RW_HEAD_OFF = 12.0, 21.0
RW_ANKLE = (186.0, 146.0)
RW_HIP_Y = RW_ANKLE[1] - 10.0
RW_SEAT0, RW_SEAT1 = 28.0, 73.6                # 髖在腳踝後面多遠：小腿垂直地面、腿推直
RW_LEAN0, RW_LEAN1 = 30.0, -13.0               # 上身：起點往前傾 30 度、拉到底稍微後仰
RW_ARM = 57.95                                 # 手臂伸直時肩到手
RW_PULL_DX = 15.0                              # 拉到底時手在肩膀前面多遠（剛好在肋骨下緣前面）
RW_HAND_Y = 115.0                              # 握把走的水平線
RW_RAIL_Y = RW_HIP_Y + 20.5
RW_WHEEL, RW_WHEEL_R = (279.0, 131.0), 24.0
RW_W_PULL, RW_W_BACK = [(0.0, 2.0)], [(2.0, DUR + 1)]


def rw_hip(s):
    return (RW_ANKLE[0] - lerp(RW_SEAT0, RW_SEAT1, s), RW_HIP_Y)


def rw_knee(hip):
    return ik(hip, RW_ANKLE, RW_THIGH, RW_SHIN, KNEE)


def rw_spine(hip, a, b, n=8):
    """上身：從髖到肩膀，總長固定；下面往前傾 a 度、上面往前傾 b 度（a＝b 就是打直）。"""
    out = [hip]
    for i in range(n):
        out.append(add(out[-1], up_dir(lerp(a, b, (i + 0.5) / n)), RW_TORSO / n))
    return out


def rw_hand(sh, pull, y=RW_HAND_Y):
    """握把：pull＝0 手臂伸直、1 拉到肋骨下緣；一直在高度 y 的水平線上。"""
    return (sh[0] + lerp(math.sqrt(RW_ARM ** 2 - (y - sh[1]) ** 2), RW_PULL_DX, pull), y)


# 正確的一下：腿 → 上身 → 手；回程手 → 上身 → 腿（三段各疊一點點，握把才不會一頓一頓）
def rw_leg(t):
    return key(t, (0.0, 0.0), (1.15, 1.0), (3.6, 1.0), (DUR, 0.0))


def rw_lean(t):
    return key(t, (0.9, RW_LEAN0), (1.6, RW_LEAN1), (2.6, RW_LEAN1), (3.8, RW_LEAN0))


def rw_arm(t):
    return key(t, (1.4, 0.0), (2.0, 1.0), (3.0, 0.0))


def rw_head(sh, lean):
    return add(sh, up_dir(lean * 0.7), RW_HEAD_OFF)


def rw_machine(sc, hip, hand, seats=(("m", None),)):
    y = RW_RAIL_Y
    sc.poly("f", lambda t: [(25, 182), (304, 182)])
    sc.poly("f", lambda t: [(92, y), (256, y)])                                        # 滑軌
    sc.poly("f", lambda t: [(98, y), (98, 182)])
    sc.poly("f", lambda t: [(256, y), (256, 182)])
    sc.poly("f", lambda t: [(RW_WHEEL[0], RW_WHEEL[1]), (RW_WHEEL[0], 182)])
    for k in (0, 90):                                                                    # 飛輪裡的葉片，看得出在轉
        sc.poly("f", lambda t, k=k: [rot(add(RW_WHEEL, (d, 0)), RW_WHEEL, k + 60.0 * t) for d in (-15, 15)])
    sc.poly("m", lambda t: circle_pts(RW_WHEEL, RW_WHEEL_R))
    a = add(RW_ANKLE, (1.5, 12.0))
    sc.poly("m", lambda t: [a, add(a, (18.0, -16.2))])                                  # 腳踏板
    sc.poly("f", lambda t: [add(a, (12.0, -6.0)), (a[0] + 24.0, y)])
    for sty, win in seats:                                                               # 滑座
        sc.poly(sty, lambda t: [add(hip(t), (-10, 11.5)), add(hip(t), (9, 11.5))], win=win)
    sc.poly("c", lambda t: [hand(t), (RW_WHEEL[0] - 20.0, 113.0)])                       # 鏈條


def rw_foot(sc):
    sc.poly("p", lambda t: foot_pts(RW_ANKLE, -42.0))


def rower():
    hip = lambda t: rw_hip(rw_leg(t))
    sh = lambda t: add(hip(t), up_dir(rw_lean(t)), RW_TORSO)
    hand = lambda t: rw_hand(sh(t), rw_arm(t))
    elbow = lambda t: ik(sh(t), hand(t), RW_UA, RW_FA, ELBOW)

    sc = Scene("划船機動畫（側面）：坐在滑座上，拉 2 秒先用腿推、再把上身往後帶、最後手臂把握把拉到肋骨下緣；"
               "慢慢回 4 秒，手先伸直、上身往前，手過了膝蓋才彎膝", 1.9)
    rw_machine(sc, hip, hand)
    sc.dot(SKIN, lambda t: rw_head(sh(t), rw_lean(t)), RW_HEAD_R)
    sc.poly("p", lambda t: [hip(t), sh(t)])
    sc.poly("t", lambda t: [lerp2(hip(t), sh(t), 0.55), sh(t)])                          # 上背
    sc.poly("p", lambda t: [rw_knee(hip(t)), RW_ANKLE])
    rw_foot(sc)
    sc.poly("t", lambda t: glute_arc(sh(t), hip(t), rw_knee(hip(t))))
    sc.poly("t", lambda t: [hip(t), rw_knee(hip(t))])
    sc.poly("p", lambda t: [sh(t), elbow(t), hand(t)])
    sc.dot(MACHINE, lambda t: add(hand(t), (2, 0)), 5)                                    # 握把（橫桿的一端）
    sc.arrow((160, 169.5), (124, 169.5), win=RW_W_PULL)
    sc.arrow((124, 169.5), (160, 169.5), win=RW_W_BACK)
    sc.text("拉 2 秒", 22, 28, YELLOW, win=RW_W_PULL)
    sc.text("慢慢回 4 秒", 22, 28, YELLOW, win=RW_W_BACK)
    sc.marker(1, lambda t: rw_knee(hip(t)), "先用腿推", 214, 62)
    sc.marker(2, hand, "手先過膝蓋", 214, 84)
    correct = sc
    return correct, rw_wrong_lean(), rw_wrong_rush(hip, sh)


def rw_wrong_lean():
    """錯誤①：腿幾乎還彎著，上身就先往後仰很多；腿晚了才推。回程照正確的順序。"""
    leg = lambda t: key(t, (0.0, 0.0), (0.7, 0.10), (1.6, 0.14), (2.4, 1.0), (4.2, 1.0), (DUR, 0.0))
    lean = lambda t: key(t, (0.0, RW_LEAN0), (0.75, -38.0), (3.1, -38.0), (4.3, RW_LEAN0))
    arm = lambda t: key(t, (2.0, 0.0), (2.6, 1.0), (3.4, 0.0))
    lift = lambda t: key(t, (0.05, 0.0), (0.55, 23.0), (1.7, 23.0), (2.3, 0.0))            # 膝蓋還彎著，握把只好抬高繞過去
    hip = lambda t: rw_hip(leg(t))
    sh = lambda t: add(hip(t), up_dir(lean(t)), RW_TORSO)
    hand = lambda t: rw_hand(sh(t), arm(t), RW_HAND_Y - lift(t))
    ok = lambda t: add(hip(t), up_dir(RW_LEAN0), RW_TORSO)
    win = [(0.3, 2.0)]

    sc = Scene("錯誤示範（側面）：划船機腿還彎著、還在推，身體就先往後倒，下背受力過大", 1.2)
    rw_machine(sc, hip, hand)
    sc.poly("g", lambda t: [hip(t), ok(t)], win=win)
    sc.poly("g", lambda t: circle_pts(rw_head(ok(t), RW_LEAN0), RW_HEAD_R), win=win)
    sc.dot(SKIN, lambda t: rw_head(sh(t), lean(t)), RW_HEAD_R)
    sc.poly("p", lambda t: [hip(t), rw_knee(hip(t)), RW_ANKLE])
    rw_foot(sc)
    sc.poly("r", lambda t: [hip(t), sh(t)])
    sc.poly("p", lambda t: [sh(t), ik(sh(t), hand(t), RW_UA, RW_FA, ELBOW), hand(t)])
    sc.dot(MACHINE, lambda t: add(hand(t), (2, 0)), 5)
    sc.cross()
    top_label(sc, "太早往後倒")
    sc.text("腿還彎著", 212, 80, RED, size=14, win=win)
    ghost_caption(sc, "灰色虛線＝這時候上身應該還往前傾")
    return sc


def rw_wrong_rush(ok_hip, ok_sh):
    """錯誤②：拉的 2 秒跟正確的一樣；回程 0.8 秒就衝到最前面，上身撲過頭、頓一下，剩下的時間停在前面。"""
    leg = lambda t: rw_leg(t) if t <= 2 else key(t, (2.15, 1.0), (2.8, 0.0))
    arm = lambda t: rw_arm(t) if t <= 2 else key(t, (2.0, 1.0), (2.4, 0.0))
    # 撲過頭：上身彎過膝蓋上面（下段 low、上段 top 的前傾角度），5 秒後才慢慢回到起點姿勢
    low = lambda t: rw_lean(t) if t <= 2 else key(t, (2.0, RW_LEAN1), (2.8, -10.0), (3.05, -5.0), (4.9, -5.0), (DUR, RW_LEAN0))
    top = lambda t: rw_lean(t) if t <= 2 else key(t, (2.0, RW_LEAN1), (2.8, 82.0), (3.05, 72.0), (4.9, 72.0), (DUR, RW_LEAN0))
    hip = lambda t: rw_hip(leg(t))
    spine = lambda t: rw_spine(hip(t), low(t), top(t))
    sh = lambda t: spine(t)[-1]
    hand = lambda t: rw_hand(sh(t), arm(t))
    ghost = [(2.4, 4.7)]

    sc = Scene("錯誤示範（側面）：划船機回程不到 1 秒就往前衝到底，上身撲過頭，沒有慢慢回", 2.7)
    rw_machine(sc, hip, hand, seats=(("m", RW_W_PULL), ("r", RW_W_BACK)))
    sc.poly("g", lambda t: [ok_hip(t), ok_sh(t)], win=ghost)
    sc.poly("g", lambda t: circle_pts(rw_head(ok_sh(t), rw_lean(t)), RW_HEAD_R), win=ghost)
    sc.dot(SKIN, lambda t: rw_head(sh(t), top(t)), RW_HEAD_R)
    sc.poly("p", spine)
    sc.poly("p", lambda t: [hip(t), rw_knee(hip(t)), RW_ANKLE])
    rw_foot(sc)
    sc.poly("p", lambda t: [sh(t), ik(sh(t), hand(t), RW_UA, RW_FA, ELBOW), hand(t)])
    sc.dot(MACHINE, lambda t: add(hand(t), (2, 0)), 5)
    sc.arrow((112, 169.5), (166, 169.5), win=[(2.0, 4.7)], sty="r", head=RED)
    sc.text("拉 2 秒", 22, 28, YELLOW, win=RW_W_PULL)
    sc.text("0.8 秒就衝回去", 22, 28, RED, win=RW_W_BACK)
    sc.cross()
    top_label(sc, "回程太急")
    ghost_caption(sc, "灰色虛線＝正確：這時候應該還在慢慢回")
    return sc


# ───────────────────────── 站著的兩台共用的人體尺寸（比坐著的小一點，頭頂才不會碰到上面的字） ─────────────────────────
SHIN, THIGH, TORSO, UA, FA = 34.5, 36.0, 44.5, 27.5, 26.0
HEAD_R, HEAD_OFF = 11.5, 19.5


def knee_of(hip, ankle):
    return ik(hip, ankle, THIGH, SHIN, KNEE)


def elbow_of(sh, hand):
    return ik(sh, hand, UA, FA, ELBOW)


# ───────────────────────── 橢圓機 ─────────────────────────
EL_N = 3                                       # 6 秒 3 圈
EL_C, EL_CR = (80.0, 149.0), 20.5              # 飛輪中心、曲柄長
EL_P, EL_LOW = (201.0, 111.0), 58.0            # 活動把手的轉軸、轉軸到下端
EL_BAR = math.hypot(EL_P[0] - EL_C[0], EL_P[1] + EL_LOW - EL_C[1])    # 踏板連桿長
EL_F = 0.58                                    # 踏板在連桿上的位置（從後端算）
EL_GRIP = (-25.0, -32.0)                       # 把手握的地方（把手在中間位置時，從轉軸算）
EL_HIP, EL_LEAN = (149.0, 92.0), 3.0
EL_FIX, EL_FAR = (197.0, 90.0), (6.0, -7.0)    # 固定扶手（近的那支）、遠的那支差多少


def el_side(t, off):
    """某一側的連桿：回傳 (曲柄銷, 把手下端, 握把, 踏板中心, 連桿方向)。off＝0 近的那邊、0.5 遠的那邊。"""
    a = 2 * math.pi * phase(t, EL_N, off)                       # 畫面上順時針：踏板在上面時往前、在下面時往後
    pin = (EL_C[0] + EL_CR * math.cos(a), EL_C[1] + EL_CR * math.sin(a))
    low = ik(pin, EL_P, EL_BAR, EL_LOW, +1)                      # 連桿前端＝把手下端
    dev = math.degrees(math.atan2(low[0] - EL_P[0], low[1] - EL_P[1]))
    grip = rot(add(EL_P, EL_GRIP), EL_P, -dev)                   # 把手是一整根：下端往前、上面就往後
    return pin, low, grip, lerp2(pin, low, EL_F), unit((low[0] - pin[0], low[1] - pin[1]))


def el_ankle(t, off):
    *_, q, u = el_side(t, off)
    return add(add(q, u, -6.0), (u[1], -u[0]), 11.0)              # 踩在踏板上面


def el_foot(t, off):
    *_, u = el_side(t, off)
    return foot_pts(el_ankle(t, off), math.degrees(math.atan2(u[1], u[0])), toe=16.0)


def el_hip(t):
    return add(EL_HIP, (0.0, -1.0 * math.cos(4 * math.pi * phase(t, EL_N))))      # 上下只差 2 px


def el_frame(sc):
    sc.poly("f", lambda t: [(25, 183), (300, 183)])
    sc.poly("f", lambda t: [(232, 183), (218, 60)])                                # 前面的立柱
    sc.poly("f", lambda t: [EL_P, (223, 111)])
    sc.poly("m", lambda t: [(209, 66), (223, 56)])                                 # 面板
    for dx, dy in (EL_FAR, (0.0, 0.0)):                                            # 固定扶手（遠的、近的各一支）
        sc.poly("f", lambda t, dx=dx, dy=dy: [(221, EL_FIX[1] + dy), (EL_FIX[0] + dx, EL_FIX[1] + dy)])
    sc.poly("m", lambda t: circle_pts(EL_C, 29.5))                                 # 飛輪機殼


def el_link(sc, off):
    sc.poly("f", lambda t: [EL_C, el_side(t, off)[0]])
    sc.poly("m", lambda t: el_side(t, off)[:2])
    sc.poly("f", lambda t: [el_side(t, off)[1], EL_P, el_side(t, off)[2]])
    sc.poly("m", lambda t: [lerp2(EL_P, el_side(t, off)[2], 0.72), el_side(t, off)[2]])


def el_leg(sc, hip, off, sty="p"):
    sc.poly("p", lambda t: el_foot(t, off))
    sc.poly(sty, lambda t: [hip(t), knee_of(hip(t), el_ankle(t, off)), el_ankle(t, off)])


def elliptical():
    sh = lambda t: add(el_hip(t), up_dir(EL_LEAN), TORSO)

    def arm(t, off):
        h = el_side(t, off)[2]
        return [sh(t), elbow_of(sh(t), h), h]

    sc = Scene("橢圓機動畫（側面）：上身直立、手握活動把手，手腳一起出力，雙腳踩著踏板畫橢圓，同一側的腳往前時手往後",
               1.0)
    el_frame(sc)
    el_link(sc, 0.5)
    el_leg(sc, el_hip, 0.5)
    sc.poly("p", lambda t: arm(t, 0.5))
    sc.dot(SKIN, lambda t: add(sh(t), up_dir(EL_LEAN), HEAD_OFF), HEAD_R)
    sc.poly("p", lambda t: [el_hip(t), sh(t)])
    el_link(sc, 0.0)
    sc.dot(MACHINE, lambda t: EL_P, 6)
    el_leg(sc, el_hip, 0.0, "t")
    sc.poly("t", lambda t: arm(t, 0.0))
    arc = [add(EL_C, (41 * math.cos(math.radians(d)), 41 * math.sin(math.radians(d)))) for d in range(-140, -51, 8)]
    sc.poly("a", lambda t: arc[:-1])
    sc.arrow(arc[-2], arc[-1])
    slow_label(sc)
    sc.marker(2, lambda t: knee_of(el_hip(t), el_ankle(t, 0.0)), "自己出力踩", 236, 138)
    return sc, None, el_wrong_prop()


def el_wrong_prop():
    """錯誤②：雙手打直撐在固定扶手上、肩膀聳起、身體往前趴，腿軟軟的跟著踏板轉。"""
    LEAN = 21.0
    hip = lambda t: add(EL_HIP, (-7.0, 6.0))                          # 身體趴著不動，只有腿被踏板帶著轉
    sh = lambda t: add(hip(t), up_dir(LEAN), TORSO)
    top = lambda t: add(EL_FIX, unit((-41.0, -36.0)), UA + FA - 0.1)  # 肩膀聳起來：手臂從比較高的地方接出去、完全打直
    ok = lambda t: add(hip(t), up_dir(EL_LEAN), TORSO)

    def arm(t, off):
        s, h = add(top(t), off), add(EL_FIX, off)
        return [s, elbow_of(s, h), h]

    sc = Scene("錯誤示範（側面）：橢圓機雙手打直撐在固定扶手上、身體趴在手上，腿沒出力只是跟著踏板轉", 1.0)
    el_frame(sc)
    el_link(sc, 0.5)
    el_leg(sc, hip, 0.5)
    sc.poly("r", lambda t: arm(t, EL_FAR))
    sc.poly("g", lambda t: [hip(t), ok(t)])
    sc.poly("g", lambda t: circle_pts(add(ok(t), up_dir(EL_LEAN), HEAD_OFF), HEAD_R))
    sc.dot(SKIN, lambda t: add(sh(t), up_dir(LEAN + 14), HEAD_OFF - 1.5), HEAD_R)
    sc.poly("p", lambda t: [hip(t), sh(t)])
    el_link(sc, 0.0)
    sc.dot(MACHINE, lambda t: EL_P, 6)
    el_leg(sc, hip, 0.0)
    sc.poly("r", lambda t: arm(t, (0.0, 0.0)))
    sc.cross()
    top_label(sc, "撐在扶手上")
    sc.text("腿沒出力", 104, 104, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：上身站直，自己出力踩")
    return sc


# ───────────────────────── 登階機 ─────────────────────────
ST_RUN, ST_RISE, ST_K = 24.0, 17.0, 4          # 一階的深度、高度；6 秒 4 階
ST_HOLD = 2.0 / 3.0                            # 一輪 3 秒裡踩著的比例（2 秒）
ST_LIFT = 24.0                                 # 抬腳時多抬高多少
ST_HIP, ST_LEAN = (127.0, 97.0), 3.0
ST_LAND = (149.0, 142.0)                       # 腳踩上去那一刻的腳踝
ST_XR, ST_YB = 208.0, 178.5                    # 階梯右端（進機殼）、下端（進底座）
ST_RAIL0, ST_RAIL1 = (150.0, 86.0), (218.0, 72.0)   # 扶手


def st_step(u, tread):
    """第 u 階（階梯座標，愈大愈下面）的踩面（tread=True）或立面；超出去的部分收進右邊機殼、底座裡藏起來。"""
    x = ST_LAND[0] - 5.0 - ST_RUN * (u - 5.0)
    y = ST_LAND[1] + 10.0 + ST_RISE * (u - 5.0)
    if x >= ST_XR - 4:                         # 還在右上的機殼裡
        return [(ST_XR + 6, 110.0)] * 2
    if y >= ST_YB:                             # 已經進底座
        return [(max(x, 96.0) + 4, ST_YB)] * 2
    if tread:
        return [(x + 3, y), (min(x + ST_RUN - 3, ST_XR + 6), y)]
    return [(x, min(y + ST_RISE, ST_YB)), (x, y + 2)]


def hermite(p0, v0, p1, v1, s):
    """從 p0（速度 v0）平順接到 p1（速度 v1）。"""
    return ((2 * s ** 3 - 3 * s * s + 1) * p0 + (s ** 3 - 2 * s * s + s) * v0
            + (3 * s * s - 2 * s ** 3) * p1 + (s ** 3 - s * s) * v1)


def st_ankle(t, off):
    """一輪：前 2/3 踩在階梯上，跟階梯同速往左下；後 1/3 先往上抬、再往前跨，踩到上面兩階。"""
    f = phase(t, 2, off)
    v = (-ST_RUN * 2, ST_RISE * 2)                               # 一輪走兩階
    if f <= ST_HOLD:
        return add(ST_LAND, v, f)
    s = (f - ST_HOLD) / (1 - ST_HOLD)
    p, w = add(ST_LAND, v, ST_HOLD), 1 - ST_HOLD                 # 離開、踩上時的速度都接著階梯的速度，才不會一頓
    x = hermite(p[0], v[0] * w, ST_LAND[0], v[0] * w, s)
    y = hermite(p[1], v[1] * w, ST_LAND[1], v[1] * w, s) - ST_LIFT * math.sin(math.pi * s ** 0.68) ** 1.3
    return (x, y)


def st_foot(t, off):
    f = phase(t, 2, off)
    s = max(0.0, (f - ST_HOLD) / (1 - ST_HOLD))
    return foot_pts(st_ankle(t, off), 8.0 * math.sin(2 * math.pi * s), toe=15.0)


def st_hip(t):
    return add(ST_HIP, (0.0, 1.0 * math.cos(4 * math.pi * phase(t, 2))))


def st_rail(x, up=0.0):
    s = (x - ST_RAIL0[0]) / (ST_RAIL1[0] - ST_RAIL0[0])
    return add(lerp2(ST_RAIL0, ST_RAIL1, s), (0.0, -up))


def st_machine(sc):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    conveyor(sc, "f", lambda u: st_step(u, False), 9, 1, ST_K)                     # 立面
    conveyor(sc, "m", lambda u: st_step(u, True), 9, 1, ST_K)                      # 踩面
    sc.poly("m", lambda t: [(90, ST_YB), (234, ST_YB)])                            # 底座
    sc.poly("m", lambda t: [(212, ST_YB), (212, 100), (226, 100), (226, ST_YB)])   # 右邊機殼（中間補一條，填成一塊）
    sc.poly("m", lambda t: [(219, 102), (219, ST_YB)])
    sc.poly("f", lambda t: [(222, 100), (222, 58)])
    sc.poly("m", lambda t: [(214, 60), (228, 50)])                                 # 面板


def st_front_rail(sc):
    sc.poly("m", lambda t: [ST_RAIL0, ST_RAIL1])


def st_leg(sc, hip, off, sty="p"):
    sc.poly("p", lambda t: st_foot(t, off))
    sc.poly(sty, lambda t: [hip(t), knee_of(hip(t), st_ankle(t, off)), st_ankle(t, off)])


def stair():
    sh = lambda t: add(st_hip(t), up_dir(ST_LEAN), TORSO)
    near, far = st_rail(163, 5), st_rail(171, 5)

    sc = Scene("登階機動畫（側面）：階梯往左下轉，身體站直、手輕放扶手，用踩上去那隻腳的腳跟往下推，一階一階往上踩", 0.4)
    st_machine(sc)
    st_leg(sc, st_hip, 0.5)
    sc.poly("p", lambda t: [sh(t), elbow_of(sh(t), far), far])
    sc.dot(SKIN, lambda t: add(sh(t), up_dir(ST_LEAN), HEAD_OFF), HEAD_R)
    sc.poly("p", lambda t: [st_hip(t), sh(t)])
    st_leg(sc, st_hip, 0.0, "t")
    sc.poly("t", lambda t: glute_arc(sh(t), st_hip(t), knee_of(st_hip(t), st_ankle(t, 0.0)), 0.92))
    st_front_rail(sc)
    sc.poly("p", lambda t: [sh(t), elbow_of(sh(t), near), near])
    sc.arrow((197, 143), (176, 158))
    slow_label(sc)
    sc.marker(1, lambda t: lerp2(st_hip(t), sh(t), 0.6), "身體站直", 106, 78, anchor="end")
    sc.marker(2, lambda t: add(st_ankle(t, 0.0), (-1, 0)), "用腳跟往下推", 104, 146, anchor="end")
    return sc, st_wrong_lean(), st_wrong_pull()


def st_wrong_lean():
    """錯誤①：上身往前倒，手肘和前臂壓在扶手上，頭低低的；腿照樣踩。"""
    LEAN = 43.0
    hip = lambda t: add(st_hip(t), (-4.0, 1.0))
    sh = lambda t: add(hip(t), up_dir(LEAN), TORSO)
    ok = lambda t: add(hip(t), up_dir(ST_LEAN), TORSO)
    rail_u = unit((ST_RAIL1[0] - ST_RAIL0[0], ST_RAIL1[1] - ST_RAIL0[1]))

    def arm(t, off):
        """手肘在扶手上面（離肩膀剛好一個上臂長），前臂順著扶手壓著。"""
        s = add(sh(t), (off, 0.0))
        lo, hi = s[0], 215.0
        for _ in range(40):                                       # 沿著扶手找距離剛好＝上臂長的那一點
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if math.dist(s, st_rail(mid, 6)) < UA else (lo, mid)
        e = st_rail(lo, 6)
        return [s, e, add(e, rail_u, FA)]

    sc = Scene("錯誤示範（側面）：登階機整個人趴在扶手上，上身往前倒、手肘和前臂壓著扶手、頭低低的", 0.4)
    st_machine(sc)
    st_leg(sc, hip, 0.5)
    sc.poly("g", lambda t: [hip(t), ok(t)])
    sc.poly("g", lambda t: circle_pts(add(ok(t), up_dir(ST_LEAN), HEAD_OFF), HEAD_R))
    sc.poly("r", lambda t: arm(t, 6.0))
    sc.dot(SKIN, lambda t: add(sh(t), up_dir(LEAN + 25), HEAD_OFF - 1.0), HEAD_R)
    st_leg(sc, hip, 0.0)
    sc.poly("r", lambda t: [hip(t), sh(t)])
    st_front_rail(sc)
    sc.poly("r", lambda t: arm(t, 0.0))
    sc.cross()
    top_label(sc, "趴在扶手上")
    ghost_caption(sc, "灰色虛線＝正確：身體站直、手輕放扶手")
    return sc


def st_wrong_pull():
    """錯誤②：身體往後仰，雙手抓著扶手一拉一放（每踩一階拉一次），腿軟軟的。"""
    pull = lambda t: 0.5 - 0.5 * math.cos(2 * math.pi * phase(t, 4))
    hip = lambda t: add(st_hip(t), (lerp(-4.0, 1.0, pull(t)), lerp(5.0, 1.0, pull(t))))
    lean = lambda t: lerp(-25.0, -9.0, pull(t))
    sh = lambda t: add(hip(t), up_dir(lean(t)), TORSO)
    ok = lambda t: add(hip(t), up_dir(ST_LEAN), TORSO)
    near, far = st_rail(153, 1), st_rail(158, 1)

    sc = Scene("錯誤示範（側面）：登階機身體往後仰，雙手抓著扶手一拉一放把自己帶上去，腿沒出力", 1.5)
    st_machine(sc)
    st_leg(sc, hip, 0.5)
    sc.poly("r", lambda t: [add(sh(t), (5, 0)), elbow_of(add(sh(t), (5, 0)), far), far])
    sc.poly("g", lambda t: [hip(t), ok(t)])
    sc.poly("g", lambda t: circle_pts(add(ok(t), up_dir(ST_LEAN), HEAD_OFF), HEAD_R))
    sc.dot(SKIN, lambda t: add(sh(t), up_dir(lean(t) * 0.6), HEAD_OFF), HEAD_R)
    sc.poly("p", lambda t: [hip(t), sh(t)])
    st_leg(sc, hip, 0.0)
    st_front_rail(sc)
    sc.poly("r", lambda t: [sh(t), elbow_of(sh(t), near), near])
    sc.cross()
    top_label(sc, "用手拉上去")
    sc.text("腿沒出力", 96, 140, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：身體站直，用腳跟往下推")
    return sc


BUILDERS = {"rower": rower, "elliptical": elliptical, "stair": stair}
