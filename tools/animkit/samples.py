"""樣張 3 種（12-21 做的）：坐姿划船、腿推機、內收機。"""
import math

from .core import (BACK, DUR, GRAY_TEXT, HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ghost_caption,
                   ik, lerp, lerp2, phase_labels, prog, top_label)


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


BUILDERS = {"seated_row": seated_row, "leg_press": leg_press, "adductor": adductor}
