"""手臂 3 種（12-22 做的）：二頭彎舉機、三頭伸展機、坐姿撐體機（都是側面，人面向右，位置沿用 v1.3.0 靜態圖）。

二頭彎舉、三頭伸展的機台轉軸對準手肘（真的機台也是這樣設計），握把裝在繞轉軸轉的槓桿上，
所以槓桿長度＝前臂長度；手肘離開轉軸的錯誤示範，用「前臂、槓桿都等長」反算手肘位置，
再反算上身要傾斜幾度才夠上臂長度，手腳和機台長度全程不變。
坐姿撐體的握把在身體前方轉軸的槓桿上，手跟著握把繞轉軸走，手肘用兩節連桿反算。
"""
import math

from .core import (DUR, HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp,
                   lerp2, phase_labels, prog, tempo_prog, top_label)

WHITE = "#eef0f3"
JOINT = "#5b6470"


# ───────────────────────── 小工具 ─────────────────────────
def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def deg_of(v):
    return math.degrees(math.atan2(v[1], v[0]))


def vdir(deg):
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))


def rot_about(p, c, deg):
    """p 繞 c 轉 deg 度（畫面座標，正的＝順時針）。"""
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def on_arm(origin, deg, u, v):
    """以 origin 為原點、u 軸朝 deg 度、v 軸是 u 順時針轉 90 度的座標 (u, v) → 畫面座標。"""
    d = vdir(deg)
    return (origin[0] + d[0] * u - d[1] * v, origin[1] + d[1] * u + d[0] * v)


def solve(f, lo, hi):
    """二分法找 f(x)=0（f(lo)、f(hi) 異號）。"""
    flo = f(lo)
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def arc_arrow(sc, c, r, a0, a1, win):
    """沿圓弧（圓心 c、半徑 r，從 a0 度到 a1 度）的黃色箭頭，箭頭尖在 a1 那頭。"""
    n = 14
    ps = [add(c, vdir(lerp(a0, a1, i / n)), r) for i in range(n + 1)]
    sc.poly("a", lambda t, ps=ps: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


def elbow_off_axle(axle, psi, fa, d, sign):
    """握把在繞 axle 轉、長度 fa 的槓桿上（角度 psi），手肘離開轉軸 d 時，
    前臂一樣長 fa 的手肘位置（sign 選手肘在哪一側）。"""
    if d < 1e-6:
        return axle
    th = psi + sign * math.degrees(math.acos(min(1.0, d / (2 * fa))))
    return add(axle, vdir(th), d)


# ───────────────────────── 二頭彎舉機（側面，人面向右） ─────────────────────────
BC_HIP = (118.0, 144.0)
BC_NECK = (122.0, 68.0)
BC_HEAD = (118.0, 50.0)
BC_SH = (128.0, 76.0)
BC_AX = (214.0, 118.0)           # 手肘＝機台轉軸（在斜墊下端）
BC_UA = dist(BC_SH, BC_AX)       # 上臂（沿著斜墊）
BC_FA = 47.5                     # 前臂＝槓桿長
BC_UA_DEG = deg_of(sub(BC_AX, BC_SH))


def bc_fore(elbow_deg):
    """手肘夾角 → 前臂（槓桿）方向角。"""
    return BC_UA_DEG - (180.0 - elbow_deg)


BC_LOW = bc_fore(162.0)    # 放到快伸直
BC_TOP = bc_fore(55.0)     # 彎到頂
BC_HALF = bc_fore(112.0)   # 只放到一半


def bc_body(lean):
    """上身繞髖往後仰 lean 度：回傳 (脖子, 頭, 肩)。"""
    return tuple(rot_about(p, BC_HIP, -lean) for p in (BC_NECK, BC_HEAD, BC_SH))


def bc_machine(sc, psi_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(120, 156), (120, 182)])
    sc.poly("f", lambda t: [(236, 140), (236, 182)])
    sc.poly("m", lambda t: [(90, 152), (150, 152)])              # 座椅
    sc.poly("m", lambda t: [(160, 86), (222, 128)])              # 斜墊
    sc.poly("f", lambda t: [BC_AX, on_arm(BC_AX, psi_fn(t), BC_FA, 9)])          # 槓桿（跟著轉）
    sc.dot(JOINT, lambda t: BC_AX, 6)                                              # 轉軸
    sc.poly("m", lambda t: [on_arm(BC_AX, psi_fn(t), BC_FA, -8), on_arm(BC_AX, psi_fn(t), BC_FA, 9)])  # 握把


def bc_legs(sc):
    sc.poly("p", lambda t: [BC_HIP, (166, 150), (168, 180)])


def biceps_curl():
    phi = lambda t: lerp(BC_LOW, BC_TOP, prog(t))
    hand = lambda t: on_arm(BC_AX, phi(t), BC_FA, 0)

    # 正確
    sc = Scene("二頭彎舉機動畫：上臂和手肘貼住斜墊、上身不動，往上彎 2 秒、停 1 秒、慢慢放下 3 秒到手臂快伸直", still=0.0)
    bc_machine(sc, phi)
    sc.dot(WHITE, lambda t: BC_HEAD, 13)
    sc.poly("p", lambda t: [BC_HIP, BC_NECK])
    bc_legs(sc)
    sc.poly("t", lambda t: [BC_SH, BC_AX])
    sc.poly("p", lambda t: [BC_AX, hand(t)])
    arc_arrow(sc, BC_AX, 72, 14, -50, W_PUSH)
    arc_arrow(sc, BC_AX, 72, -50, 14, W_BACK)
    phase_labels(sc, 310, 30, "往上彎 2 秒", "慢慢放下 3 秒", anchor="end")
    # ① 往上彎、停住時最容易甩身體；② 放回到底時最容易沒放到底（一開始那格兩個都看得到）
    sc.marker(1, lambda t: lerp2(BC_HIP, BC_NECK, 0.62), "身體不後仰", 104, 101, anchor="end", win=[(0.0, PUSH + HOLD)])
    sc.marker(2, lambda t: BC_AX, "放到快伸直", 200, 75, anchor="middle", win=[(0.0, 0.3), (5.2, DUR + 1)])
    correct = sc

    # 錯誤 ①：上身往後甩、上臂離開斜墊（上身紅）
    PSI_END, LIFT = -50.0, 28.0
    psi1 = lambda t: lerp(BC_LOW, PSI_END, prog(t))
    elbow1 = lambda t: elbow_off_axle(BC_AX, psi1(t), BC_FA, LIFT * prog(t), -1)

    def lean1(t):
        e = elbow1(t)
        return solve(lambda l: dist(bc_body(l)[2], e) - BC_UA, -5.0, 45.0)

    hand1 = lambda t: on_arm(BC_AX, psi1(t), BC_FA, 0)
    sc = Scene("錯誤示範：二頭彎舉時上身往後甩、上臂和手肘離開斜墊", still=2.5)
    bc_machine(sc, psi1)
    sc.poly("g", lambda t: [BC_HIP, BC_NECK])
    sc.poly("g", lambda t: circle_pts(BC_HEAD, 13))
    sc.poly("g", lambda t: [BC_SH, BC_AX])
    sc.dot(WHITE, lambda t: bc_body(lean1(t))[1], 13)
    sc.poly("r", lambda t: [BC_HIP, bc_body(lean1(t))[0]])
    bc_legs(sc)
    sc.poly("p", lambda t: [bc_body(lean1(t))[2], elbow1(t), hand1(t)])
    sc.cross()
    top_label(sc, "身體往後甩")
    sc.text("手肘離墊", 190, 70, RED, size=14, anchor="middle", win=[(1.2, 4.6)])
    ghost_caption(sc, "灰色虛線＝正確：上身不動、手肘貼墊")
    wrong1 = sc

    # 錯誤 ②：約 0.5 秒就放下、只放到一半又彎上來（一圈 6 秒做 2 下）
    p_a, p_b = tempo_prog(2.0, 0.5, 0.5, 0.0), tempo_prog(2.0, 0.5, 0.5, 3.0)
    p2 = lambda t: p_a(t) if t < 3.0 else p_b(t)
    phi2 = lambda t: lerp(BC_HALF, BC_TOP, p2(t))
    sc = Scene("錯誤示範：二頭彎舉約 0.5 秒就放下、只放到一半又彎上來", still=3.0)
    bc_machine(sc, phi2)
    sc.poly("g", lambda t: [BC_AX, on_arm(BC_AX, BC_LOW, BC_FA, 0)])
    sc.poly("g", lambda t: [on_arm(BC_AX, BC_LOW, BC_FA, -8), on_arm(BC_AX, BC_LOW, BC_FA, 9)])
    sc.dot(WHITE, lambda t: BC_HEAD, 13)
    sc.poly("p", lambda t: [BC_HIP, BC_NECK])
    bc_legs(sc)
    sc.poly("p", lambda t: [BC_SH, BC_AX])
    sc.poly("r", lambda t: [BC_AX, on_arm(BC_AX, phi2(t), BC_FA, 0)])
    sc.cross()
    top_label(sc, "放太快、沒放到底")
    sc.text("0.5 秒就放下", 310, 62, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝應該放到的位置（手臂快伸直）")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 三頭伸展機（側面，人面向右） ─────────────────────────
TE_HIP = (110.0, 144.0)
TE_NECK = (112.0, 74.0)
TE_HEAD = (112.0, 53.0)
TE_SH = (112.0, 76.0)
TE_AX = (166.0, 100.0)           # 手肘＝機台轉軸（在斜墊下端）
TE_UA = dist(TE_SH, TE_AX)
TE_FA = 46.4                     # 前臂＝槓桿長
TE_UA_DEG = deg_of(sub(TE_AX, TE_SH))


def te_fore(elbow_deg):
    return TE_UA_DEG - (180.0 - elbow_deg)


TE_START = te_fore(75.0)    # 起點：手肘彎、前臂朝上
TE_END = te_fore(165.0)     # 伸到快打直（不鎖死）
TE_LOCK = te_fore(180.0)    # 完全打直鎖死


def te_body(lean):
    """上身繞髖往前傾 lean 度：回傳 (脖子, 頭, 肩)。"""
    return tuple(rot_about(p, TE_HIP, lean) for p in (TE_NECK, TE_HEAD, TE_SH))


def te_machine(sc, psi_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(112, 152), (112, 182)])
    sc.poly("f", lambda t: [(160, 110), (196, 132), (196, 182)])   # 機架
    sc.poly("m", lambda t: [(84, 152), (140, 152)])               # 座椅
    sc.poly("m", lambda t: [(102, 138), (104, 86)])               # 椅背
    sc.poly("m", lambda t: [(128, 92), (163, 107)])               # 斜墊
    sc.poly("f", lambda t: [TE_AX, on_arm(TE_AX, psi_fn(t), TE_FA, 12)])          # 槓桿（跟著轉）
    sc.dot(JOINT, lambda t: TE_AX, 6)                                              # 轉軸
    sc.poly("m", lambda t: [on_arm(TE_AX, psi_fn(t), TE_FA, -8), on_arm(TE_AX, psi_fn(t), TE_FA, 12)])  # 握把


def te_legs(sc):
    sc.poly("p", lambda t: [TE_HIP, (160, 146), (164, 180)])


def triceps_ext():
    phi = lambda t: lerp(TE_START, TE_END, prog(t))
    hand = lambda t: on_arm(TE_AX, phi(t), TE_FA, 0)

    # 正確
    sc = Scene("三頭伸展機動畫：上臂貼住斜墊不動，往下伸直 2 秒到手肘快打直（不鎖死）、停 1 秒、慢慢彎回 3 秒", still=1.7)
    te_machine(sc, phi)
    sc.dot(WHITE, lambda t: TE_HEAD, 13)
    sc.poly("p", lambda t: [TE_HIP, TE_NECK])
    te_legs(sc)
    sc.poly("t", lambda t: [TE_SH, TE_AX])
    sc.poly("p", lambda t: [TE_AX, hand(t)])
    arc_arrow(sc, TE_AX, 66, -80, 4, W_PUSH)
    arc_arrow(sc, TE_AX, 66, 4, -80, W_BACK)
    phase_labels(sc, 310, 30, "往下伸直 2 秒", "慢慢彎回 3 秒", anchor="end")
    sc.marker(1, lambda t: TE_AX, "不鎖死", 147, 72, win=[(1.6, PUSH + HOLD)])
    sc.marker(2, lambda t: lerp2(TE_SH, TE_AX, 0.42), "手肘貼墊", 94, 90, anchor="end", win=[(1.4, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：約 0.4 秒猛力伸到完全打直、手肘鎖死
    p1 = tempo_prog(0.4, 1.6, 3.0, 0.5)
    phi1 = lambda t: lerp(TE_START, TE_LOCK, p1(t))
    sc = Scene("錯誤示範：三頭伸展約 0.4 秒猛力伸到完全打直，手肘鎖死", still=1.5)
    te_machine(sc, phi1)
    sc.dot(WHITE, lambda t: TE_HEAD, 13)
    sc.poly("p", lambda t: [TE_HIP, TE_NECK])
    te_legs(sc)
    sc.poly("p", lambda t: [TE_SH, TE_AX])
    sc.poly("r", lambda t: [TE_AX, on_arm(TE_AX, phi1(t), TE_FA, 0)])
    sc.ring(RED, lambda t: TE_AX, 11, win=[(0.9, 2.5)])
    sc.cross()
    top_label(sc, "猛力打直鎖死")
    sc.text("0.4 秒猛力打直", 310, 62, RED, size=14, anchor="end")
    ghost_caption(sc, "正確：慢慢伸到快打直、不鎖死")
    wrong1 = sc

    # 錯誤 ②：伸的時候手肘離開墊子往前跑。轉軸對準手肘時，手肘只能往「跟前臂垂直」的方向離開，
    # 所以前半段照正常伸，伸到後半段手肘才往前上方抬離墊子（上臂繞肩膀往上轉），握把被多推下去一點。
    PSI_END, LIFT, P0 = 20.0, 16.0, 0.5
    psi2 = lambda t: lerp(TE_START, PSI_END, prog(t))
    lift = lambda t: LIFT * ease((prog(t) - P0) / (1 - P0)) if prog(t) > P0 else 0.0
    elbow2 = lambda t: elbow_off_axle(TE_AX, psi2(t), TE_FA, lift(t), -1)

    def lean2(t):
        e = elbow2(t)
        return solve(lambda l: dist(te_body(l)[2], e) - TE_UA, -30.0, 40.0)

    hand2 = lambda t: on_arm(TE_AX, psi2(t), TE_FA, 0)
    sc = Scene("錯誤示範：三頭伸展伸的時候手肘離開墊子往前移", still=2.5)
    te_machine(sc, psi2)
    sc.poly("g", lambda t: [TE_SH, TE_AX])
    sc.dot(WHITE, lambda t: te_body(lean2(t))[1], 13)
    sc.poly("p", lambda t: [TE_HIP, te_body(lean2(t))[0]])
    te_legs(sc)
    sc.poly("r", lambda t: [te_body(lean2(t))[2], elbow2(t)])
    sc.poly("p", lambda t: [elbow2(t), hand2(t)])
    sc.cross()
    top_label(sc, "手肘往前移")
    sc.text("手肘離墊", 165, 66, RED, size=14, anchor="middle", win=[(1.3, 4.3)])
    ghost_caption(sc, "灰色虛線＝正確：上臂固定貼墊")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 坐姿撐體機（側面，人面向右） ─────────────────────────
DP_HIP = (99.0, 138.0)
DP_MID = (100.0, 104.0)          # 上背彎的地方（錯誤示範肩膀往前掉時繞這裡轉）
DP_NECK = (101.0, 64.0)
DP_HEAD = (102.0, 44.0)
DP_SH = (101.0, 72.0)
DP_PIV = (186.0, 116.0)          # 槓桿轉軸（身體前方）
DP_LEV = 62.0
DP_UA = dist(DP_SH, (88.0, 106.0))
DP_FA = dist((88.0, 106.0), (122.0, 116.0))
DP_A0 = 180.0      # 起點：槓桿水平、手肘約 90 度
DP_A1 = 160.5      # 推到底：手肘快伸直
DP_AHALF = 171.0   # 只推一半


def dp_hand(a):
    return add(DP_PIV, vdir(a), DP_LEV)


def dp_elbow(sh, a):
    return ik(sh, dp_hand(a), DP_UA, DP_FA, +1)   # 手肘在身體後側


def dp_machine(sc, a_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(110, 148), (110, 182)])
    sc.poly("f", lambda t: [DP_PIV, (186, 182)])
    sc.poly("m", lambda t: [(80, 144), (140, 144)])     # 座椅
    sc.poly("m", lambda t: [(76, 62), (77, 138)])       # 靠背
    sc.poly("f", lambda t: [DP_PIV, dp_hand(a_fn(t))])                                   # 槓桿（跟著轉）
    sc.dot(JOINT, lambda t: DP_PIV, 5)
    sc.poly("m", lambda t: [on_arm(dp_hand(a_fn(t)), a_fn(t), 0, -10),
                            on_arm(dp_hand(a_fn(t)), a_fn(t), 0, 10)])                  # 握把


def dp_legs(sc):
    sc.poly("p", lambda t: [DP_HIP, (152, 138), (156, 180)])


def seated_dip():
    a = lambda t: lerp(DP_A0, DP_A1, prog(t))

    # 正確
    sc = Scene("坐姿撐體機動畫：背貼靠墊、肩膀不往前掉，往下推 2 秒到手肘快伸直、停 1 秒、慢慢回來 3 秒到手肘約 90 度", still=1.6)
    dp_machine(sc, a)
    sc.dot(WHITE, lambda t: DP_HEAD, 13)
    sc.poly("p", lambda t: [DP_HIP, DP_NECK])
    dp_legs(sc)
    sc.poly("t", lambda t: [DP_SH, dp_elbow(DP_SH, a(t))])
    sc.poly("p", lambda t: [dp_elbow(DP_SH, a(t)), dp_hand(a(t))])
    sc.arrow((148, 76), (148, 100), win=W_PUSH)
    sc.arrow((148, 100), (148, 76), win=W_BACK)
    phase_labels(sc, 164, 84, "往下推 2 秒", "慢慢回來 3 秒")
    sc.marker(1, lambda t: DP_SH, "肩膀不往前掉", 122, 50, win=[(0.0, PUSH + HOLD), (5.2, DUR + 1)])
    sc.marker(2, lambda t: dp_elbow(DP_SH, a(t)), "推到快伸直", 164, 104, win=[(1.2, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：回來時下太深（手肘彎超過 90 度很多）、肩膀往前往下掉
    SLUMP = 22.0
    slump = lambda t: SLUMP * (1 - prog(t))
    sh1 = lambda t: rot_about(DP_SH, DP_MID, slump(t))
    # 下太深那格：手肘約 42 度（握把比正確起點高約 20）
    deep_sh = rot_about(DP_SH, DP_MID, SLUMP)

    def elbow_deg(sh, aa):
        h, e = dp_hand(aa), dp_elbow(sh, aa)
        v1, v2 = sub(sh, e), sub(h, e)
        c = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
        return math.degrees(math.acos(max(-1.0, min(1.0, c))))

    a_deep = solve(lambda aa: elbow_deg(deep_sh, aa) - 42.0, 180.0, 215.0)
    a1 = lambda t: lerp(a_deep, DP_A1, prog(t))
    sc = Scene("錯誤示範：坐姿撐體回來時下太深，手肘彎超過 90 度很多、肩膀往前往下掉", still=0.0)
    dp_machine(sc, a1)
    e0 = dp_elbow(DP_SH, DP_A0)
    sc.dot(WHITE, lambda t: rot_about(DP_HEAD, DP_MID, slump(t)), 13)
    sc.poly("p", lambda t: [DP_HIP, DP_MID])
    sc.poly("r", lambda t: [DP_MID, rot_about(DP_NECK, DP_MID, slump(t))])
    dp_legs(sc)
    # 虛線畫在身體上面、手臂下面，才不會被身體蓋住
    sc.poly("g", lambda t: [DP_MID, DP_NECK])
    sc.poly("g", lambda t: circle_pts(DP_HEAD, 13))
    sc.poly("g", lambda t: [DP_SH, e0, dp_hand(DP_A0)])
    sc.poly("r", lambda t: [sh1(t), dp_elbow(sh1(t), a1(t))])
    sc.poly("p", lambda t: [dp_elbow(sh1(t), a1(t)), dp_hand(a1(t))])
    sc.cross()
    top_label(sc, "下太深、肩往前掉")
    ghost_caption(sc, "灰色虛線＝正確：回到手肘約 90 度就好")
    wrong1 = sc

    # 錯誤 ②：只推一半
    a2 = lambda t: lerp(DP_A0, DP_AHALF, prog(t))
    sc = Scene("錯誤示範：坐姿撐體只推到一半，手肘一直彎著", still=2.5)
    dp_machine(sc, a2)
    sc.dot(WHITE, lambda t: DP_HEAD, 13)
    sc.poly("p", lambda t: [DP_HIP, DP_NECK])
    dp_legs(sc)
    sc.poly("g", lambda t: [DP_SH, dp_elbow(DP_SH, DP_A1), dp_hand(DP_A1)])   # 畫在身體上面才看得到
    sc.poly("r", lambda t: [DP_SH, dp_elbow(DP_SH, a2(t)), dp_hand(a2(t))])
    sc.cross()
    top_label(sc, "只推一半")
    ghost_caption(sc, "灰色虛線＝應該推到的位置（手肘快伸直）")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"biceps_curl": biceps_curl, "triceps_ext": triceps_ext, "seated_dip": seated_dip}
