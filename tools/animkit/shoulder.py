"""肩膀 3 種動作的動畫：側平舉機（lateral_raise）、反向飛鳥（rear_delt）、聳肩（shrug）。

畫法照 samples.py：正確動畫照「用力 2 秒、停 1 秒、慢慢放回 3 秒」，紅點 ①② 標容易做錯的地方；
錯誤示範 -1（最容易受傷的）、-2（新手常犯、效果最差的）做錯的部位畫紅色、正確位置畫灰色虛線。
人和機台的位置、比例沿用 v1.3.0 的靜態圖：側平舉、聳肩原圖是正面；反向飛鳥原圖是側面，
但手臂是「往兩側打開」，側面看手臂會縮成一個點，所以正確動畫改從背後看（見 rear_delt 的說明）。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ghost_caption, ik, lerp, lerp2,
                   phase_labels, prog, tempo_prog, top_label, view_label)

MACHINE = "#5b6470"
SKIN = "#eef0f3"


# ───────────────────────── 小工具 ─────────────────────────
def arc_arrow(sc, c, r, a0, a1, side, win):
    """弧形箭頭：圓心 c、半徑 r，從仰角 a0 畫到 a1（度，往上為正）；side=-1 畫在圓心左邊、+1 右邊。"""
    def pt(a):
        return (c[0] + side * r * math.cos(math.radians(a)), c[1] - r * math.sin(math.radians(a)))
    step = 1 if a1 > a0 else -1
    am = a1 - step * 6               # 最後 6 度留給箭頭
    n = 12
    ps = [pt(lerp(a0, am, i / n)) for i in range(n + 1)]
    sc.poly("a", lambda t, ps=ps: ps, win=win)
    sc.arrow(pt(am - step * 3), pt(am), win=win)


def circle_cross(c1, r1, c2, r2):
    """兩個圓的兩個交點（圓不相交時取最接近的點）。"""
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    mx, my = c1[0] + a * dx / d, c1[1] + a * dy / d
    return (mx + h * dy / d, my - h * dx / d), (mx - h * dy / d, my + h * dx / d)


def lower_of(pq):
    return max(pq, key=lambda p: p[1])


def rot(v, deg):
    """把向量 v 在畫面上順時針轉 deg 度（負數＝逆時針；人面向右時，逆時針＝往後仰）。"""
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a))


def two_reps(push, hold, back, starts):
    """6 秒內做好幾下（給「用甩的」錯誤示範用）。"""
    fs = [tempo_prog(push, hold, back, s) for s in starts]
    return lambda t: max(f(t) for f in fs)


# ───────────────────────── 側平舉機（正面） ─────────────────────────
LR_SH = {-1: (138.0, 68.0), 1: (182.0, 68.0)}   # 左、右肩
LR_UA, LR_FA = 42.4, 34.2                         # 上臂、前臂（原圖長度）
LR_DOWN, LR_TOP = -62.0, 6.0                      # 手臂仰角：起點（垂在身體兩側）、抬到肩高
LR_BEND = 1.5                                     # 手肘微彎（前臂比上臂再低一點點）


def lr_arm(theta, side, fore=None):
    """side=-1 左手、+1 右手；theta＝上臂仰角（度），fore＝前臂仰角。回傳 (肩, 肘, 手)。"""
    sh = LR_SH[side]
    a = math.radians(theta)
    el = add(sh, (side * math.cos(a), -math.sin(a)), LR_UA)
    f = math.radians(theta - LR_BEND if fore is None else fore)
    return sh, el, add(el, (side * math.cos(f), -math.sin(f)), LR_FA)


def lr_pad(theta, side, a=14.0, b=40.0, off=9.0):
    """擋墊：靠在上臂外側（手臂抬起時在上面），跟著手臂轉。"""
    sh = LR_SH[side]
    r = math.radians(theta)
    u = (side * math.cos(r), -math.sin(r))
    out = (-side * math.sin(r), -math.cos(r))
    return [add(add(sh, u, a), out, off), add(add(sh, u, b), out, off)]


def lr_front(label, still, theta_fn, pad_b=40.0):
    """正面的機台和身體（手臂由呼叫的人畫）。"""
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 146), (160, 182)])
    sc.poly("m", lambda t: [(124, 142), (196, 142)])
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: lr_pad(theta_fn(t), s, b=pad_b))
    sc.dot(SKIN, lambda t: (160, 38), 13)
    sc.poly("p", lambda t: [(160, 58), (160, 130)])
    sc.poly("p", lambda t: [(138, 68), (182, 68)])
    sc.poly("p", lambda t: [(138, 180), (136, 148), (150, 130), (170, 130), (184, 148), (182, 180)])
    return sc


# 側面（錯誤②用）：人面向右坐著
LS_HIP = (140.0, 134.0)
LS_PLANE = 0.5       # 手臂在肩胛骨平面（身體前方約 30 度）抬起，側面看得到的前後分量＝cos30°的一半左右


def ls_pt(lean, dist):
    """上身往後仰 lean 度時，從髖沿著上身 dist 的位置。"""
    p = math.radians(lean)
    return (LS_HIP[0] - dist * math.sin(p), LS_HIP[1] - dist * math.cos(p))


def ls_arm(lean, theta):
    """側面看的手臂：手臂往身體兩側抬，側面只看得到上下和一點點往前的分量（透視縮短）。回傳 (肩, 肘, 手, 擋墊)。"""
    sh = ls_pt(lean, 68)
    a = math.radians(theta)
    v = (LS_PLANE * math.cos(a), -math.sin(a))
    n = math.hypot(*v)
    off = (v[1] / n * 6, -v[0] / n * 6)          # 擋墊往旁邊錯開一點，才不會整個蓋住手臂
    pad = [add(add(sh, v, 14), off), add(add(sh, v, 38), off)]
    return sh, add(sh, v, LR_UA), add(sh, v, LR_UA + LR_FA), pad


def lateral_raise():
    theta = lambda t: lerp(LR_DOWN, LR_TOP, prog(t))

    # 正確（正面）
    sc = lr_front("側平舉機動畫（正面）：上臂外側靠著擋墊，雙臂往兩側抬到約與肩同高 2 秒、停 1 秒、慢慢放下 3 秒，"
                  "上身坐直不晃", 2.5, theta)
    for s in (-1, 1):
        sc.poly("t", lambda t, s=s: list(lr_arm(theta(t), s)[:2]))
        sc.poly("p", lambda t, s=s: list(lr_arm(theta(t), s)[1:]))
        arc_arrow(sc, LR_SH[s], 97, -40, -4, s, W_PUSH)
        arc_arrow(sc, LR_SH[s], 97, -4, -40, s, W_BACK)
    phase_labels(sc, 196, 30, "往上抬 2 秒", "慢慢放下 3 秒")
    mark = [(1.2, PUSH + HOLD)]
    sc.marker(1, lambda t: lr_arm(theta(t), -1)[1], "抬到肩高", 100, 40, anchor="middle", win=mark)
    sc.marker(2, lambda t: (160, 100), "身體不晃", 174, 104, win=mark)
    correct = sc

    # 錯誤 ①：舉過肩膀、手往下轉（像倒水）
    WR_TOP, WR_FORE = 38.0, -6.0
    theta1 = lambda t: lerp(LR_DOWN, WR_TOP, prog(t))
    fore1 = lambda t: theta1(t) - LR_BEND - (WR_TOP - LR_BEND - WR_FORE) * prog(t) ** 2
    sc = lr_front("錯誤示範（正面）：側平舉機把手臂舉過肩膀，前臂和手往下轉（像倒水）", 2.5, theta1, pad_b=36.0)
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: list(lr_arm(LR_TOP, s)))
        sc.poly("r", lambda t, s=s: list(lr_arm(theta1(t), s, fore1(t))))
    sc.cross()
    top_label(sc, "舉過肩膀")
    sc.text("手往下轉", 40, 86, RED, size=14, win=[(1.6, PUSH + HOLD + 0.5)])
    ghost_caption(sc, "灰色虛線＝正確：抬到約與肩同高")
    wrong1 = sc

    # 錯誤 ②：上身往後仰、用甩的把手臂甩上去（側面）
    f2 = two_reps(0.4, 0.5, 1.2, (0.4, 3.4))
    LEAN = 20.0
    lean = lambda t: LEAN * f2(t)
    theta2 = lambda t: lerp(-52.0, 8.0, f2(t))
    sc = Scene("錯誤示範（側面）：側平舉機上身往後仰，約 0.4 秒用甩的把手臂甩上去", 1.0)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(140, 146), (140, 182)])
    sc.poly("m", lambda t: [(112, 142), (168, 142)])
    sc.poly("g", lambda t: [LS_HIP, ls_pt(0, 76)])
    sc.poly("g", lambda t: circle_pts(ls_pt(0, 96), 13))
    sc.dot(SKIN, lambda t: ls_pt(lean(t), 96), 13)
    sc.poly("r", lambda t: [LS_HIP, ls_pt(lean(t), 76)])
    sc.poly("p", lambda t: [LS_HIP, (186, 132), (186, 178)])
    sc.poly("m", lambda t: ls_arm(lean(t), theta2(t))[3])
    sc.poly("p", lambda t: list(ls_arm(lean(t), theta2(t))[:3]))
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "身體後仰甩上去")
    sc.text("0.4 秒甩上去", 300, 96, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：上身直立不動")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 反向飛鳥 ─────────────────────────
# 原圖是側面：面向機台坐著、胸口貼靠墊、雙臂往前伸直握把手。這個動作手臂是在水平面「往兩側打開」，
# 側面看手臂會直直朝著看的人、縮成一個點，看起來像在划船；所以正確動畫和錯誤②改從背後看
# （手臂打開的樣子、練到的後三角肌和上背都看得到），錯誤①（胸口離墊）才用原圖的側面。
RD_SH = {-1: (138.0, 74.0), 1: (182.0, 74.0)}
RD_UA, RD_FA = 46.0, 44.0                 # 原圖上臂、前臂長度
RD_DROP = math.radians(8)                 # 手臂微微往下斜（起點兩手在胸前，背後看才分得出是往前伸）
RD_PSI0, RD_PSI1 = -10.0, 88.0            # 手臂水平角度：0＝正前方；起點手在胸前略往內，終點打開到身體兩側
RD_PIV = {-1: (138.0, 44.0), 1: (182.0, 44.0)}   # 機台上方的轉軸（在肩膀正上方）


def rd_arm(psi, side):
    """背後看的手臂（往前伸的部分會透視縮短）。回傳 (肩, 肘, 手)。"""
    sh = RD_SH[side]
    p = math.radians(psi)
    v = (side * math.cos(RD_DROP) * math.sin(p), math.sin(RD_DROP))
    return sh, add(sh, v, RD_UA), add(sh, v, RD_UA + RD_FA)


def rd_back(label, still, hand_fn):
    """背後看的機台和身體（手臂由呼叫的人畫）；hand_fn(t, side) 給握把位置。"""
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 44), (160, 182)])                  # 機台立柱（在人前面，被身體擋住）
    sc.poly("f", lambda t: [(124, 44), (196, 44)])                   # 上方橫桿
    for s in (-1, 1):
        sc.poly("f", lambda t, s=s: [RD_PIV[s], (hand_fn(t, s)[0], 44), add(hand_fn(t, s), (0, -12))])
        sc.poly("m", lambda t, s=s: [add(hand_fn(t, s), (0, -12)), add(hand_fn(t, s), (0, 8))])
        sc.dot(MACHINE, lambda t, s=s: RD_PIV[s], 5)
    sc.poly("m", lambda t: [(144, 98), (176, 98)])                   # 胸墊（在胸口前面）
    sc.poly("m", lambda t: [(128, 148), (192, 148)])                 # 座椅
    sc.dot(SKIN, lambda t: (160, 46), 13)
    sc.poly("p", lambda t: [(160, 64), (160, 140)])
    sc.poly("p", lambda t: [(140, 180), (137, 154), (150, 140), (170, 140), (183, 154), (180, 180)])
    view_label(sc, "背後看")
    return sc


# 側面（錯誤①用，沿用原圖）
RS_HIP = (98.0, 142.0)
RS_TOP, RS_SH, RS_HEAD = (6.0, -76.0), (8.0, -68.0), (4.0, -96.0)   # 相對於髖


def rd_side_machine(sc, hand_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(94, 152), (94, 182)])
    sc.poly("f", lambda t: [(232, 44), (232, 182)])
    sc.poly("m", lambda t: [(66, 148), (126, 148)])
    sc.poly("m", lambda t: [(118, 64), (120, 122)])                  # 胸墊
    sc.poly("f", lambda t: [(120, 98), (232, 98)])
    sc.poly("f", lambda t: [(198, 44), (232, 44)])
    sc.dot(MACHINE, lambda t: (198, 44), 5)
    sc.poly("f", lambda t: [(198, 44), add(hand_fn(t), (2, -13))])
    sc.poly("m", lambda t: [add(hand_fn(t), (2, -13)), add(hand_fn(t), (2, 13))])


def rear_delt():
    psi = lambda t: lerp(RD_PSI0, RD_PSI1, prog(t))
    hand = lambda t, s: rd_arm(psi(t), s)[2]

    # 正確（背後看）
    sc = rd_back("反向飛鳥機動畫（背後看）：胸口貼住靠墊，雙臂往兩側打開 2 秒、停 1 秒、慢慢收回 3 秒", 2.5, hand)
    sc.poly("t", lambda t: [RD_SH[-1], RD_SH[1]])                    # 上背、後肩
    for s in (-1, 1):
        sc.poly("t", lambda t, s=s: list(rd_arm(psi(t), s)[:2]))
        sc.poly("p", lambda t, s=s: list(rd_arm(psi(t), s)[1:]))
    sc.arrow((124, 128), (88, 128), win=W_PUSH)
    sc.arrow((196, 128), (232, 128), win=W_PUSH)
    sc.arrow((80, 128), (116, 128), win=W_BACK)
    sc.arrow((240, 128), (204, 128), win=W_BACK)
    phase_labels(sc, 192, 30, "往後打開 2 秒", "慢慢收回 3 秒")
    sc.marker(1, lambda t: (160, 98), "胸口貼墊", 186, 114, win=[(1.0, PUSH + HOLD)])
    sc.marker(2, lambda t: hand(t, -1), "往兩側打開", 136, 62, anchor="end", win=[(1.5, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：胸口離開靠墊、下背拱起（側面，沿用原圖）
    LEAN, ARCH = 18.0, 8.0
    lean = lambda t: LEAN * prog(t)
    sh1 = lambda t: add(RS_HIP, rot(RS_SH, -lean(t)))
    hand1 = lambda t: add(sh1(t), (90, 1))

    def arch(t):
        top = rot(RS_TOP, -lean(t))
        d = math.hypot(*top)
        base = add(RS_HIP, top, 0.38)
        return add(base, (-top[1] / d, top[0] / d), ARCH * prog(t))   # 往肚子那側凸＝腰往前拱

    sc = Scene("錯誤示範（側面）：反向飛鳥打開時胸口離開靠墊、上身往後仰、下背拱起", 2.5)
    rd_side_machine(sc, hand1)
    sc.poly("g", lambda t: [RS_HIP, add(RS_HIP, RS_TOP)])
    sc.poly("g", lambda t: circle_pts(add(RS_HIP, RS_HEAD), 13))
    sc.dot(SKIN, lambda t: add(RS_HIP, rot(RS_HEAD, -lean(t))), 13)
    sc.poly("r", lambda t: [RS_HIP, arch(t), add(RS_HIP, rot(RS_TOP, -lean(t)))])
    sc.poly("p", lambda t: [RS_HIP, (146, 142), (150, 180)])
    sc.poly("p", lambda t: [sh1(t), hand1(t)])
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "背離開靠墊")
    sc.text("下背拱起", 84, 128, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：胸口貼住靠墊")
    wrong1 = sc

    # 錯誤 ②：手往頭的方向拉（手肘彎起來往上抬，手拉到頭旁邊），不是往兩側打開（背後看）
    end_el = {-1: (104.0, 48.0), 1: (216.0, 48.0)}     # 手肘抬到比肩膀高（上臂投影 43，比 46 短）
    end_hd = {-1: (132.0, 58.0), 1: (188.0, 58.0)}     # 手拉到頭的兩旁（握把頂到上方橫桿為止）
    el2 = lambda t, s: lerp2(rd_arm(RD_PSI0, s)[1], end_el[s], prog(t))
    hand2 = lambda t, s: lerp2(rd_arm(RD_PSI0, s)[2], end_hd[s], prog(t))
    sc = rd_back("錯誤示範（背後看）：反向飛鳥手肘彎起來、把手往頭的方向拉，不是往兩側打開", 2.5, hand2)
    sc.poly("p", lambda t: [RD_SH[-1], RD_SH[1]])
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: list(rd_arm(psi(t), s)))
        sc.poly("r", lambda t, s=s: [RD_SH[s], el2(t, s), hand2(t, s)])
    sc.cross()
    top_label(sc, "往頭的方向拉")
    ghost_caption(sc, "灰色虛線＝正確：手臂往兩側打開")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 聳肩（正面） ─────────────────────────
SH_S = {-1: (134.0, 62.0), 1: (186.0, 62.0)}       # 肩膀（起點）
SH_P = {-1: (96.0, 100.0), 1: (224.0, 100.0)}      # 槓桿轉軸
SH_LEVER = math.hypot(34, 28)                       # 轉軸到握把
SH_ARM = math.hypot(4, 62)                          # 肩到手（原圖）
SH_RISE = 14.0                                      # 聳肩往上的高度


def sh_shoulder(side, rise):
    return add(SH_S[side], (0, -rise))


def sh_hand_on_lever(side, shoulder, arm_len):
    """手握在槓桿末端的握把上（手在槓桿末端上方 4）；找出離肩膀 arm_len 的那一點。"""
    c = add(SH_P[side], (0, -4))
    return lower_of(circle_cross(shoulder, arm_len, c, SH_LEVER))


def sh_lever_angle_hand(side, deg):
    """槓桿往下 deg 度時的手（握把）位置。"""
    a = math.radians(deg)
    return add(add(SH_P[side], (-side * math.cos(a), math.sin(a)), SH_LEVER), (0, -4))


def sh_front(label, still, rise_fn, hand_fn, trap_sty):
    """正面的機台和身體（手臂由呼叫的人畫）。"""
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    for s in (-1, 1):
        sc.poly("f", lambda t, s=s: [(SH_P[s][0], 182), SH_P[s]])
        sc.poly("f", lambda t, s=s: [SH_P[s], add(hand_fn(t, s), (0, 4))])
        sc.dot(MACHINE, lambda t, s=s: SH_P[s], 6)
        sc.poly("m", lambda t, s=s: [add(hand_fn(t, s), (0, -8)), add(hand_fn(t, s), (0, 12))])
    sc.dot(SKIN, lambda t: (160, 30), 13)
    sc.poly("p", lambda t: [(160, 54), (160, 116)])
    sc.poly("p", lambda t: [(146, 178), (160, 116), (174, 178)])
    sc.poly(trap_sty, lambda t: [sh_shoulder(-1, rise_fn(t)), (148, 50), (172, 50), sh_shoulder(1, rise_fn(t))])
    return sc


# 側面（錯誤①用）：人面向右站著，機台立柱在前面
SS_HIP, SS_NECK, SS_S0 = (148.0, 116.0), (148.0, 54.0), (160.0, 66.0)
SS_HEAD = (148.0, 28.0)
SS_PIV = (204.0, 100.0)
SS_R = 11.0                                         # 肩膀繞圈的半徑（比實際大一點，小圖才看得出來）
SS_HAND0 = (162.0, SS_S0[1] + math.sqrt(SH_ARM ** 2 - 4))
SS_LEVER = math.hypot(SS_HAND0[0] - SS_PIV[0], SS_HAND0[1] + 4 - SS_PIV[1])


def ss_hand(shoulder):
    return lower_of(circle_cross(shoulder, SH_ARM, add(SS_PIV, (0, -4)), SS_LEVER))


def shrug():
    rise = lambda t: SH_RISE * prog(t)
    hand = lambda t, s: sh_hand_on_lever(s, sh_shoulder(s, rise(t)), SH_ARM)
    elbow = lambda t, s: lerp2(sh_shoulder(s, rise(t)), hand(t, s), 0.5)

    # 正確（正面）
    sc = sh_front("聳肩機動畫（正面）：雙手伸直握住兩側握把，肩膀直直往上聳 2 秒、停 1 秒、慢慢放下 3 秒", 2.5,
                  rise, hand, "t")
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [sh_shoulder(s, rise(t)), hand(t, s)])
    sc.arrow((112, 88), (112, 46), win=W_PUSH)
    sc.arrow((208, 88), (208, 46), win=W_PUSH)
    sc.arrow((112, 46), (112, 88), win=W_BACK)
    sc.arrow((208, 46), (208, 88), win=W_BACK)
    phase_labels(sc, 214, 30, "往上聳 2 秒", "慢慢放下 3 秒")
    mark = [(1.0, PUSH + HOLD)]
    sc.marker(1, lambda t: sh_shoulder(1, rise(t)), "直上直下", 222, 62, win=mark)
    sc.marker(2, lambda t: elbow(t, -1), "手臂伸直", 100, 80, anchor="end", win=mark)
    correct = sc

    # 錯誤 ①：肩膀往前、上、後、下繞圈（側面）
    def ang(t):
        return math.pi * prog(t) if t <= PUSH + HOLD else 2 * math.pi - math.pi * prog(t)

    centre = add(SS_S0, (0, -SS_R))
    sh1 = lambda t: add(centre, (SS_R * math.sin(ang(t)), SS_R * math.cos(ang(t))))   # 0＝最下面，往前、上、後、下
    sc = Scene("錯誤示範（側面）：聳肩時肩膀往前、往上、往後、往下繞圈", 1.0)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(SS_PIV[0], 182), SS_PIV])
    sc.poly("f", lambda t: [SS_PIV, add(ss_hand(sh1(t)), (0, 4))])
    sc.dot(MACHINE, lambda t: SS_PIV, 6)
    sc.poly("m", lambda t: [add(ss_hand(sh1(t)), (0, -8)), add(ss_hand(sh1(t)), (0, 12))])
    sc.dot(SKIN, lambda t: SS_HEAD, 13)
    sc.poly("p", lambda t: [SS_HIP, SS_NECK])
    sc.poly("p", lambda t: [SS_HIP, (150, 178)])
    sc.poly("g", lambda t: [add(SS_S0, (0, 14)), add(SS_S0, (0, -2 * SS_R - 8))])
    for i in range(18):
        a = 2 * math.pi * i / 18
        sc.dot(RED, lambda t, a=a: add(centre, (SS_R * math.sin(a), SS_R * math.cos(a))), 2.0)
    sc.poly("r", lambda t: [SS_NECK, sh1(t)])
    sc.poly("p", lambda t: [sh1(t), ss_hand(sh1(t))])
    sc.dot(RED, sh1, 5.5)                            # 肩關節（紅色圓點跟著繞圈）
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "肩膀繞圈")
    sc.text("往前、上、後、下", 184, 58, RED, size=13)
    ghost_caption(sc, "灰色虛線＝正確：肩膀直直往上、往下")
    wrong1 = sc

    # 錯誤 ②：彎手肘用手拉（正面）
    TH0 = math.degrees(math.atan2(28, 34))
    hand2 = lambda t, s: sh_lever_angle_hand(s, lerp(TH0, -2.6, prog(t)))
    UA2 = 32.0
    el2 = lambda t, s: ik(sh_shoulder(s, rise(t)), hand2(t, s), UA2, SH_ARM - UA2, -s)
    sc = sh_front("錯誤示範（正面）：聳肩時手肘彎起來、用手把握把往上拉", 2.5, rise, hand2, "p")
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: [sh_shoulder(s, rise(t)), hand(t, s)])
        sc.poly("r", lambda t, s=s: [sh_shoulder(s, rise(t)), el2(t, s), hand2(t, s)])
    sc.cross()
    top_label(sc, "彎手肘用手拉")
    ghost_caption(sc, "灰色虛線＝正確：手臂伸直，只動肩膀")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"lateral_raise": lateral_raise, "rear_delt": rear_delt, "shrug": shrug}
