"""坐姿腿彎舉、俯臥腿彎舉、臀部後推的動畫（seated_leg_curl、prone_leg_curl、glute_kickback；12-22）。

人和機台的位置、比例、面向、黃色沿用 v1.3.0 的靜態圖；大腿、小腿、上身長度全程固定。
機台的轉軸和人的關節不在同一點時，槓桿長度固定、墊子貼著腿走（會沿著腿滑一點），跟真的機台一樣。
和原圖不同的地方：臀部後推原圖的轉軸在 (176,140)、離髖關節太遠，腿一轉槓桿長度會從 8 變到 50，
所以轉軸改成對齊髖關節（真的機台也是這樣對齊），墊子改貼在大腿後側；推的那隻腳改成和支撐腳一樣長。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, ghost_caption, ik, lerp, lerp2,
                   phase_labels, prog, tempo_prog, top_label)


# ───────────────────────── 共用小工具 ─────────────────────────
def unit(deg):
    """畫面角度（度；0＝往右、90＝往下）的單位向量。"""
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))


def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def arc(c, r, a0, a1, n=18):
    """以 c 為圓心、半徑 r，從畫面角度 a0 到 a1 的折線點。"""
    return [add(c, unit(lerp(a0, a1, i / n)), r) for i in range(n + 1)]


def arc_arrow(sc, ps, win):
    """彎的黃色箭頭：折線＋最後一小段畫成箭頭（只用 Scene 的 poly、arrow）。"""
    sc.poly("a", lambda t, ps=ps: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


def pad_slide(piv, lever, base, u, n, off, s_guess):
    """墊子貼著腿：腿從 base 往 u 方向，墊子在 n 那側、離腿的中線 off；
    槓桿從轉軸 piv 到墊子中心長度固定為 lever，回傳墊子沿腿的位置 s（最接近 s_guess 的解）。"""
    q = (base[0] + off * n[0] - piv[0], base[1] + off * n[1] - piv[1])
    qu = q[0] * u[0] + q[1] * u[1]
    disc = qu * qu - (q[0] ** 2 + q[1] ** 2) + lever * lever
    if disc < 0:
        return s_guess
    r = math.sqrt(disc)
    return min((-qu + r, -qu - r), key=lambda s: abs(s - s_guess))


def bent(p, q, length, side, n=14):
    """從 p 到 q、總長固定為 length 的圓弧折線（上身拱起、腰往下凹用）；side=+1 往 p→q 的順時針那側凸。"""
    c = dist(p, q)
    if c >= length - 0.05:
        return [lerp2(p, q, i / n) for i in range(n + 1)]
    lo, hi = 1e-6, 2 * math.pi - 1e-6          # 找圓心角 th：sin(th/2)/(th/2) = c/length
    for _ in range(60):
        mid = (lo + hi) / 2
        if math.sin(mid / 2) / (mid / 2) > c / length:
            lo = mid
        else:
            hi = mid
    th = (lo + hi) / 2
    r = length / th
    e = ((q[0] - p[0]) / c, (q[1] - p[1]) / c)
    nn = (-e[1] * side, e[0] * side)
    m = lerp2(p, q, 0.5)
    ctr = add(m, nn, -r * math.cos(th / 2))
    a0 = math.atan2(p[1] - ctr[1], p[0] - ctr[0])
    a1 = math.atan2(q[1] - ctr[1], q[0] - ctr[0])
    sweep = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    if abs(abs(sweep) - th) > 1e-3:
        sweep = math.copysign(2 * math.pi - abs(sweep), -sweep)
    return [add(ctr, (math.cos(a0 + sweep * i / n), math.sin(a0 + sweep * i / n)), r) for i in range(n + 1)]


def part(ps, s0, s1):
    """折線上從總長比例 s0 到 s1 的那一段。"""
    segs = [dist(a, b) for a, b in zip(ps, ps[1:])]
    total = sum(segs)
    out, acc = [], 0.0
    for (a, b), L in zip(zip(ps, ps[1:]), segs):
        lo, hi = acc / total, (acc + L) / total
        if hi >= s0 and lo <= s1 and L > 0:
            u0 = max(0.0, (s0 - lo) / (hi - lo))
            u1 = min(1.0, (s1 - lo) / (hi - lo))
            pa, pb = lerp2(a, b, u0), lerp2(a, b, u1)
            if not out:
                out.append(pa)
            out.append(pb)
        acc += L
    return out


def bezier(p0, p1, p2, n=10):
    return [(lerp(lerp(p0[0], p1[0], s), lerp(p1[0], p2[0], s), s),
             lerp(lerp(p0[1], p1[1], s), lerp(p1[1], p2[1], s), s)) for s in (i / n for i in range(n + 1))]


# ───────────────────────── 坐姿腿彎舉（側面，人面向右） ─────────────────────────
SL_KNEE = (150.0, 100.0)
SL_HIP = (82.0, 100.0)
SL_SH = (67.0, 42.0)
SL_HEAD = (63.0, 24.0)
SL_ARM = [(69.0, 46.0), (80.0, 80.0), (100.0, 96.0)]   # 手握座椅兩側的握把
SL_THIGH = dist(SL_HIP, SL_KNEE)                       # 68
SL_TORSO = dist(SL_HIP, SL_SH)                         # 約 60
SL_SHIN = math.hypot(54, 16)                           # 約 56
SL_PHI0 = math.degrees(math.atan2(16, 54))             # 起點：小腿往前伸（原圖的角度）
SL_PHI1 = 115.0                                         # 勾到底：膝蓋彎約 115 度，腳跟到座椅下
SL_PIV = (154.0, 112.0)                                 # 轉軸（原圖位置，在膝蓋下方）
SL_PAD_OFF, SL_PAD_HALF = 8.0, 8.5
SL_PAD_OK = 0.72                                        # 墊子在小腿下 1/3（從膝蓋算 72%）
SL_PAD_HEEL = 0.98                                      # 錯誤②：墊子壓在腳跟
SL_LIFT = 8.0                                           # 錯誤①：大腿翹起的角度（屁股抬起約 8 px）
SL_SLIDE = 2.0                                          # 錯誤①：肩膀沿椅背往上滑的距離


def sl_u(phi):
    return unit(phi)


def sl_n(phi):
    """小腿後側（墊子那側）。"""
    u = sl_u(phi)
    return (-u[1], u[0])


def sl_ankle(phi, knee=SL_KNEE):
    return add(knee, sl_u(phi), SL_SHIN)


def sl_toe(phi, knee=SL_KNEE):
    return add(sl_ankle(phi, knee), unit(phi - 89.4), 13.6)


def sl_pad(phi, frac, knee=SL_KNEE):
    """回傳 (墊子中心, 小腿方向)。槓桿長度用起點姿勢定下來，之後固定。"""
    u0, n0 = sl_u(SL_PHI0), sl_n(SL_PHI0)
    c0 = add(add(SL_KNEE, u0, frac * SL_SHIN), n0, SL_PAD_OFF)
    lever = dist(SL_PIV, c0)
    u, n = sl_u(phi), sl_n(phi)
    s = pad_slide(SL_PIV, lever, knee, u, n, SL_PAD_OFF, frac * SL_SHIN)
    return add(add(knee, u, s), n, SL_PAD_OFF), u


def sl_pad_line(phi, frac, knee=SL_KNEE):
    c, u = sl_pad(phi, frac, knee)
    return [add(c, u, -SL_PAD_HALF), add(c, u, SL_PAD_HALF)]


def sl_machine(sc, phi_fn, frac=SL_PAD_OK, pad_sty="m", knee_fn=None):
    knee_fn = knee_fn or (lambda t: SL_KNEE)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(106, 116), (106, 182)])
    sc.poly("m", lambda t: [(72, 112), (142, 112)])          # 座椅
    sc.poly("m", lambda t: [(72, 106), (56, 46)])            # 椅背
    sc.poly("m", lambda t: [(126, 91), (148, 91)])           # 大腿壓墊
    sc.poly("f", lambda t: [SL_PIV, sl_pad(phi_fn(t), frac, knee_fn(t))[0]])   # 槓桿
    sc.dot("#5b6470", lambda t: SL_PIV, 6)                   # 轉軸
    sc.poly(pad_sty, lambda t: sl_pad_line(phi_fn(t), frac, knee_fn(t)))  # 小腿墊（跟著小腿走）


def sl_leg(sc, phi_fn, thigh_sty="t"):
    sc.poly(thigh_sty, lambda t: [SL_HIP, SL_KNEE])
    sc.poly("p", lambda t: [SL_KNEE, sl_ankle(phi_fn(t)), sl_toe(phi_fn(t))])


SL_UA, SL_FA = dist(SL_ARM[0], SL_ARM[1]), dist(SL_ARM[1], SL_ARM[2])


def sl_elbow(sh, hand):
    """手握握把、肩膀移動時的手肘（選和原圖同一側的解）。"""
    return min((ik(sh, hand, SL_UA, SL_FA, s) for s in (1, -1)), key=lambda e: dist(e, SL_ARM[1]))


SL_PRESS = (137.0, 100.0)    # 大腿壓墊正下方：屁股抬起來時，大腿繞這點翹起


def seated_leg_curl():
    phi = lambda t: lerp(SL_PHI0, SL_PHI1, prog(t))

    # 正確
    sc = Scene("坐姿腿彎舉動畫：屁股坐穩、大腿被壓墊固定，墊子在小腿下段，小腿往下往後勾 2 秒、停 1 秒、慢慢放回 3 秒", still=2.5)
    sl_machine(sc, phi)
    sc.dot("#eef0f3", lambda t: SL_HEAD, 13)
    sc.poly("p", lambda t: [SL_HIP, SL_SH])
    sc.poly("p", lambda t: SL_ARM)
    sl_leg(sc, phi)
    arc_arrow(sc, arc(SL_KNEE, 70, 25, 95), W_PUSH)
    arc_arrow(sc, arc(SL_KNEE, 70, 95, 25), W_BACK)
    phase_labels(sc, 212, 160, "往下勾 2 秒", "慢慢放回 3 秒")
    mark = [(1.0, PUSH + HOLD)]
    sc.marker(1, lambda t: (84, 105), "屁股坐穩", 98, 134, anchor="end", win=mark)
    sc.marker(2, lambda t: sl_pad(phi(t), SL_PAD_OK)[0], "墊在小腿下段", 98, 160, anchor="end", win=mark)
    correct = sc

    # 錯誤 ①：勾的時候屁股抬離座墊、下背拱起來幫忙（大腿被壓墊壓住，繞壓墊下方翹起；肩膀還靠著椅背）
    lift = lambda t: SL_LIFT * prog(t)
    back = dist(SL_PRESS, SL_HIP)
    hip1 = lambda t: add(SL_PRESS, unit(180 + lift(t)), back)
    knee1 = lambda t: add(SL_PRESS, unit(lift(t)), SL_THIGH - back)
    up = unit(math.degrees(math.atan2(46 - 106, 56 - 72)))      # 沿椅背往上
    sh1 = lambda t: add(SL_SH, up, SL_SLIDE * prog(t))
    spine = lambda t: bent(hip1(t), sh1(t), SL_TORSO, +1)

    def arm1(t):
        s0 = add(SL_ARM[0], up, SL_SLIDE * prog(t))
        return [s0, sl_elbow(s0, SL_ARM[2]), SL_ARM[2]]

    sc = Scene("錯誤示範：坐姿腿彎舉勾的時候屁股抬離座墊、下背拱起來幫忙", still=2.5)
    sl_machine(sc, phi, knee_fn=knee1)
    sc.poly("g", lambda t: [SL_SH, SL_HIP, (124, 100)])
    sc.dot("#eef0f3", lambda t: add(SL_HEAD, up, SL_SLIDE * prog(t)), 13)
    sc.poly("p", arm1)
    sc.poly("p", lambda t: part(spine(t), 0.45, 1.0))
    sc.poly("p", lambda t: [hip1(t), knee1(t)])
    sc.poly("p", lambda t: [knee1(t), sl_ankle(phi(t), knee1(t)), sl_toe(phi(t), knee1(t))])
    sc.poly("r", lambda t: [add(hip1(t), unit(lift(t)), 16)] + part(spine(t), 0.0, 0.45))
    sc.cross()
    top_label(sc, "屁股離開椅子")
    sc.text("下背拱起", 98, 134, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：屁股坐穩，控制不住就減重")
    wrong1 = sc

    # 錯誤 ②：墊子壓在腳跟（照正常節奏動）
    sc = Scene("錯誤示範：坐姿腿彎舉的小腿墊壓在腳跟上", still=1.0)
    sl_machine(sc, phi, frac=SL_PAD_HEEL, pad_sty="r")
    sc.poly("g", lambda t: sl_pad_line(phi(t), SL_PAD_OK))
    sc.dot("#eef0f3", lambda t: SL_HEAD, 13)
    sc.poly("p", lambda t: [SL_HIP, SL_SH])
    sc.poly("p", lambda t: SL_ARM)
    sl_leg(sc, phi, thigh_sty="p")
    sc.poly("r", lambda t: [add(SL_KNEE, sl_u(phi(t)), SL_SHIN * 0.86), sl_ankle(phi(t)),
                            add(sl_ankle(phi(t)), sl_n(phi(t)), 5)])
    sc.cross()
    top_label(sc, "墊子壓在腳跟")
    ghost_caption(sc, "灰色虛線＝正確：墊子在小腿下段、避開腳跟")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 俯臥腿彎舉（側面，人面向左趴著） ─────────────────────────
PL_KNEE = (198.0, 119.0)
PL_HIP = (140.0, 119.0)
PL_SH = (64.0, 119.0)
PL_HEAD = (46.0, 108.0)
PL_ARM_SH, PL_ARM_EL, PL_HAND = (66.0, 121.0), (68.0, 146.0), (50.0, 154.0)
PL_UA, PL_FA = dist(PL_ARM_SH, PL_ARM_EL), dist(PL_ARM_EL, PL_HAND)
PL_THIGH = dist(PL_HIP, PL_KNEE)                       # 58
PL_SHIN = math.hypot(34, 43)                           # 約 55
PL_PSI0, PL_PSI1 = 8.0, 110.0                          # 小腿往上抬的角度（0＝伸直貼平）
PL_PIV = (196.0, 131.0)                                # 轉軸（原圖 (202,132)，往膝蓋挪近一點，墊子才不會滑太多）
PL_PAD_OFF, PL_PAD_HALF = 8.5, 8.0
PL_PAD_OK = 0.8                                        # 滾筒墊在小腿下段（從膝蓋算 80%）
PL_PAD_HEEL = 1.06                                     # 錯誤②：滾筒墊壓在腳跟


def pl_u(psi):
    return unit(-psi)


def pl_n(psi):
    """小腿後側（滾筒墊那側）。"""
    u = pl_u(psi)
    return (u[1], -u[0])


def pl_ankle(psi):
    return add(PL_KNEE, pl_u(psi), PL_SHIN)


def pl_toe(psi):
    return add(pl_ankle(psi), unit(-psi + 90), 11.4)


def pl_pad(psi, frac):
    u0, n0 = pl_u(PL_PSI0), pl_n(PL_PSI0)
    c0 = add(add(PL_KNEE, u0, frac * PL_SHIN), n0, PL_PAD_OFF)
    lever = dist(PL_PIV, c0)
    u, n = pl_u(psi), pl_n(psi)
    s = pad_slide(PL_PIV, lever, PL_KNEE, u, n, PL_PAD_OFF, frac * PL_SHIN)
    return add(add(PL_KNEE, u, s), n, PL_PAD_OFF), u


def pl_pad_line(psi, frac):
    c, u = pl_pad(psi, frac)
    return [add(c, u, -PL_PAD_HALF), add(c, u, PL_PAD_HALF)]


def pl_machine(sc, psi_fn, frac=PL_PAD_OK, pad_sty="m"):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(80, 132), (80, 182)])
    sc.poly("f", lambda t: [(170, 132), (170, 182)])
    sc.poly("m", lambda t: [(44, 128), (196, 128)])          # 趴墊
    sc.poly("m", lambda t: [(46, 146), (46, 162)])           # 握把
    sc.poly("f", lambda t: [PL_PIV, pl_pad(psi_fn(t), frac)[0]])   # 槓桿
    sc.dot("#5b6470", lambda t: PL_PIV, 6)
    sc.poly(pad_sty, lambda t: pl_pad_line(psi_fn(t), frac))  # 滾筒墊（跟著小腿走）


def pl_body(sc, slide_fn=None):
    """頭、上身、手（手握前面的握把）；slide_fn(t)＝上身往腳那邊滑了多少。"""
    sl = slide_fn or (lambda t: 0.0)
    sc.dot("#eef0f3", lambda t: add(PL_HEAD, (sl(t), 0)), 13)
    sc.poly("p", lambda t: [add(PL_ARM_SH, (sl(t), 0)),
                            ik(add(PL_ARM_SH, (sl(t), 0)), PL_HAND, PL_UA, PL_FA, -1), PL_HAND])


def pl_shin(sc, psi_fn, sty="p"):
    sc.poly(sty, lambda t: [PL_KNEE, pl_ankle(psi_fn(t)), pl_toe(psi_fn(t))])


def prone_leg_curl():
    psi = lambda t: lerp(PL_PSI0, PL_PSI1, prog(t))

    # 正確
    sc = Scene("俯臥腿彎舉動畫：髖部貼住趴墊，滾筒墊在小腿下段，小腿往上勾 2 秒、停 1 秒、慢慢放下 3 秒", still=2.5)
    pl_machine(sc, psi)
    pl_body(sc)
    sc.poly("p", lambda t: [PL_SH, PL_HIP])
    sc.poly("t", lambda t: [PL_HIP, PL_KNEE])
    pl_shin(sc, psi)
    arc_arrow(sc, arc(PL_KNEE, 78, -20, -100), W_PUSH)
    arc_arrow(sc, arc(PL_KNEE, 78, -100, -20), W_BACK)
    phase_labels(sc, 214, 30, "往上勾 2 秒", "慢慢放下 3 秒")
    mark = [(1.0, PUSH + HOLD)]
    sc.marker(1, lambda t: PL_HIP, "髖貼墊", 104, 152, win=mark)
    sc.marker(2, lambda t: pl_pad(psi(t), PL_PAD_OK)[0], "墊在小腿下段", 160, 72, anchor="end", win=mark)
    correct = sc

    # 錯誤 ①：勾的時候屁股往上翹、腰拱起（膝蓋留在墊子上，上身被拉著往腳那邊滑一點）
    h = lambda t: 15.0 * prog(t)
    hip1 = lambda t: add(PL_KNEE, unit(180 + math.degrees(math.asin(h(t) / PL_THIGH))), PL_THIGH)
    chest_len = 44.0
    low_len = dist(PL_SH, PL_HIP) - chest_len

    def waist(t):
        hp = hip1(t)
        dy = PL_KNEE[1] - hp[1]
        return (hp[0] - math.sqrt(low_len ** 2 - dy ** 2), PL_SH[1])

    slide = lambda t: waist(t)[0] - chest_len - PL_SH[0]
    sh1 = lambda t: add(PL_SH, (slide(t), 0))

    sc = Scene("錯誤示範：俯臥腿彎舉勾的時候屁股往上翹、腰拱起", still=2.5)
    pl_machine(sc, psi)
    sc.poly("g", lambda t: [(104, 119), PL_HIP, (162, 119)])
    pl_body(sc, slide)
    sc.poly("p", lambda t: [sh1(t), waist(t), hip1(t), PL_KNEE])
    pl_shin(sc, psi)
    sc.poly("r", lambda t: [lerp2(waist(t), hip1(t), 0.15), hip1(t), lerp2(hip1(t), PL_KNEE, 0.28)])
    sc.cross()
    top_label(sc, "屁股翹起、腰拱起")
    ghost_caption(sc, "灰色虛線＝正確：髖部貼墊，控制不住就減重")
    wrong1 = sc

    # 錯誤 ②：滾筒墊壓在腳跟（照正常節奏動）
    sc = Scene("錯誤示範：俯臥腿彎舉的滾筒墊壓在腳跟上", still=1.0)
    pl_machine(sc, psi, frac=PL_PAD_HEEL, pad_sty="r")
    sc.poly("g", lambda t: pl_pad_line(psi(t), PL_PAD_OK))
    pl_body(sc)
    sc.poly("p", lambda t: [PL_SH, PL_HIP, PL_KNEE])
    pl_shin(sc, psi)
    sc.poly("r", lambda t: [add(PL_KNEE, pl_u(psi(t)), PL_SHIN * 0.86), pl_ankle(psi(t)),
                            add(pl_ankle(psi(t)), pl_n(psi(t)), 5)])
    sc.cross()
    top_label(sc, "墊子壓在腳跟")
    ghost_caption(sc, "灰色虛線＝正確：墊子在小腿下段、避開腳跟")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 臀部後推（側面，人面向左，上身趴在靠墊） ─────────────────────────
GK_HIP = (152.0, 98.0)
GK_SH = (66.0, 82.0)
GK_HEAD = (48.0, 70.0)
GK_ARM = [(70.0, 84.0), (84.0, 94.0), (50.0, 94.0)]   # 前臂靠在胸墊上
GK_TORSO = dist(GK_HIP, GK_SH)
GK_THIGH, GK_SHIN = 40.0, 36.0                        # 兩腳一樣長（原圖支撐腳的長度）
GK_FLEX = 78.0                                        # 推的那隻腳膝蓋彎的角度（原圖）
GK_STAND_ANKLE = (154.0, 172.0)
GK_A0, GK_A1 = 60.0, -5.0                             # 大腿的畫面角度：起點往後下、推到大約和上身成一直線
GK_A_HIGH = -36.0                                     # 錯誤①：踢太高
GK_FLEX_HIGH = 90.0                                   # 錯誤①：膝蓋彎的角度（腳才不會碰到上面的標題）
GK_PAD_S, GK_PAD_OFF, GK_PAD_HALF = 25.0, 8.0, 7.0
GK_GLUTE = [(-12.0, -8.0), (0.0, -18.0), (12.0, -6.0)]  # 臀部的黃色弧（相對髖）


def gk_u(a):
    return unit(a)


def gk_n(a):
    """大腿後側（墊子那側）。"""
    u = gk_u(a)
    return (u[1], -u[0])


def gk_knee(a, hip=GK_HIP):
    return add(hip, gk_u(a), GK_THIGH)


def gk_foot(a, hip=GK_HIP, flex=GK_FLEX):
    return add(gk_knee(a, hip), unit(a - flex), GK_SHIN)


def gk_pad(a, hip=GK_HIP):
    """槓桿轉軸對齊髖關節（GK_HIP）；髖移動時墊子沿大腿滑一點。"""
    c0 = add(add(GK_HIP, gk_u(GK_A0), GK_PAD_S), gk_n(GK_A0), GK_PAD_OFF)
    lever = dist(GK_HIP, c0)
    u, n = gk_u(a), gk_n(a)
    s = pad_slide(GK_HIP, lever, hip, u, n, GK_PAD_OFF, GK_PAD_S)
    return add(add(hip, u, s), n, GK_PAD_OFF), u


def gk_machine(sc, a_fn, hip_fn=None):
    hip_fn = hip_fn or (lambda t: GK_HIP)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(58, 104), (58, 182)])
    sc.poly("m", lambda t: [(34, 100), (112, 100)])          # 胸墊
    sc.poly("m", lambda t: [(120, 176), (200, 176)])         # 踏台
    sc.dot("#5b6470", lambda t: GK_HIP, 7)                   # 轉軸（對齊髖關節）
    sc.poly("f", lambda t: [GK_HIP, gk_pad(a_fn(t), hip_fn(t))[0]])   # 槓桿
    sc.poly("m", lambda t: (lambda c, u: [add(c, u, -GK_PAD_HALF), add(c, u, GK_PAD_HALF)])(
        *gk_pad(a_fn(t), hip_fn(t))))                        # 大腿後側的墊子


def gk_stand_leg(sc, hip_fn=None):
    hip_fn = hip_fn or (lambda t: GK_HIP)
    sc.poly("p", lambda t: [hip_fn(t), ik(hip_fn(t), GK_STAND_ANKLE, GK_THIGH, GK_SHIN, +1), GK_STAND_ANKLE])


def gk_upper(sc):
    sc.dot("#eef0f3", lambda t: GK_HEAD, 13)
    sc.poly("p", lambda t: GK_ARM)


def glute_kickback():
    a = lambda t: lerp(GK_A0, GK_A1, prog(t))
    glute = bezier(*[add(GK_HIP, d) for d in GK_GLUTE])

    # 正確
    sc = Scene("臀部後推動畫：上身趴穩、腰不往下凹，一腳往後上推 2 秒到大約和上身成一直線、停 1 秒、慢慢放回 3 秒", still=1.6)
    gk_machine(sc, a)
    gk_upper(sc)
    sc.poly("p", lambda t: [GK_SH, GK_HIP])
    gk_stand_leg(sc)
    sc.poly("t", lambda t: [GK_HIP, gk_knee(a(t))])
    sc.poly("p", lambda t: [gk_knee(a(t)), gk_foot(a(t))])
    sc.poly("t", lambda t: glute)
    arc_arrow(sc, arc(GK_HIP, 80, 35, -25), W_PUSH)
    arc_arrow(sc, arc(GK_HIP, 80, -25, 35), W_BACK)
    phase_labels(sc, 76, 36, "往後上推 2 秒", "慢慢放回 3 秒")
    sc.marker(1, lambda t: lerp2(GK_HIP, GK_SH, 0.33), "腰不往下凹", 84, 62, win=[(1.0, PUSH + HOLD)])
    sc.marker(2, lambda t: add(GK_HIP, gk_u(a(t)), GK_THIGH * 0.5), "慢慢推", 160, 165, win=[(0.4, PUSH)])
    correct = sc

    # 錯誤 ①：踢太高、腰往下凹（骨盆被腿帶著往上翻，下背往地板那側凹下去；上身總長不變）
    a1 = lambda t: lerp(GK_A0, GK_A_HIGH, prog(t))
    flex1 = lambda t: lerp(GK_FLEX, GK_FLEX_HIGH, prog(t))
    hip1 = lambda t: add(GK_HIP, (-2.0, -4.0), prog(t))
    spine = lambda t: bent(GK_SH, hip1(t), GK_TORSO, +1)

    sc = Scene("錯誤示範：臀部後推腿踢太高、腰往下凹", still=2.5)
    gk_machine(sc, a1, hip1)
    sc.poly("g", lambda t: [GK_SH, GK_HIP, gk_knee(GK_A1), gk_foot(GK_A1)])
    gk_upper(sc)
    sc.poly("p", lambda t: part(spine(t), 0.0, 0.45))
    gk_stand_leg(sc, hip1)
    sc.poly("r", lambda t: part(spine(t), 0.45, 1.0) + [gk_knee(a1(t), hip1(t))])
    sc.poly("p", lambda t: [gk_knee(a1(t), hip1(t)), gk_foot(a1(t), hip1(t), flex1(t))])
    sc.cross()
    top_label(sc, "踢太高、腰往下凹")
    ghost_caption(sc, "灰色虛線＝正確：抬到腰還維持得住的高度")
    wrong1 = sc

    # 錯誤 ②：用甩的踢（0.4 秒甩上去、很快掉下來，連做兩下）
    k1 = tempo_prog(0.4, 0.3, 0.4, start=0.4)
    k2 = tempo_prog(0.4, 0.3, 0.4, start=3.4)
    fast = lambda t: max(k1(t), k2(t))
    a2 = lambda t: lerp(GK_A0, GK_A1, fast(t))
    sc = Scene("錯誤示範：臀部後推用甩的踢，約 0.4 秒就甩上去", still=0.9)
    gk_machine(sc, a2)
    sc.poly("g", lambda t: [GK_HIP, gk_knee(a(t)), gk_foot(a(t))])
    gk_upper(sc)
    sc.poly("p", lambda t: [GK_SH, GK_HIP])
    gk_stand_leg(sc)
    sc.poly("r", lambda t: [GK_HIP, gk_knee(a2(t)), gk_foot(a2(t))])
    sc.cross()
    top_label(sc, "用甩的踢")
    sc.text("0.4 秒甩上去", 252, 150, RED, size=14, anchor="middle", win=[(0.4, 1.6), (3.4, 4.6)])
    ghost_caption(sc, "灰色虛線＝正確：用 2 秒推、3 秒慢慢放回")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"seated_leg_curl": seated_leg_curl, "prone_leg_curl": prone_leg_curl, "glute_kickback": glute_kickback}
