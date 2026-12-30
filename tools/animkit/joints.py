"""脛前肌訓練機（勾腳尖）、髖部旋轉訓練機（單腳往後推）、四向頸部訓練機的動畫（tibia、rotary_hip、neck4；12-31）。

三張都是側面、人面向右。手腳、上身、脖子每一節長度全程固定；駝背、下背凹用總長固定的弧線畫。
機台的轉軸都對齊會動的那個關節（腳踝、髖、頸部底端），所以墊子跟著人走、不會離開。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp, lerp2,
                   phase_labels, prog, tempo_prog, top_label)

MACHINE = "#5b6470"
FRAME = "#3a414b"
SKIN = "#eef0f3"


# ───────────────────────── 共用小工具 ─────────────────────────
def unit(deg):
    """畫面角度（度；0＝往右、90＝往下）的單位向量。"""
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))


def rot(v, deg):
    """向量 v 轉 deg 度（畫面座標 y 往下，正的是順時針）。"""
    c, s = unit(deg)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def arc_arrow(sc, c, r, a0, a1, win, n=18):
    """彎的黃色箭頭：以 c 為圓心、半徑 r，從畫面角度 a0 到 a1；最後一小段畫成箭頭。"""
    ps = [add(c, unit(lerp(a0, a1, i / n)), r) for i in range(n + 1)]
    sc.poly("a", lambda t: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


def bent(p, q, length, side, n=14):
    """從 p 到 q、總長固定為 length 的圓弧折線（駝背、下背凹用）；side=+1 往 p→q 的順時針那側凸。"""
    c = dist(p, q)
    if c >= length - 0.05:
        return [lerp2(p, q, i / n) for i in range(n + 1)]
    lo, hi = 1e-6, math.pi                       # 半個圓心角 h：sin(h)/h = c/length
    for _ in range(60):
        h = (lo + hi) / 2
        if math.sin(h) / h > c / length:
            lo = h
        else:
            hi = h
    r = length / (2 * h)
    e = ((q[0] - p[0]) / c, (q[1] - p[1]) / c)
    nn = (-e[1] * side, e[0] * side)             # 凸出去的方向
    ctr = add(lerp2(p, q, 0.5), nn, -r * math.cos(h))
    out = []
    for i in range(n + 1):
        a = lerp(-h, h, i / n)
        out.append(add(add(ctr, nn, r * math.cos(a)), e, r * math.sin(a)))
    return out


def solve(f, lo, hi):
    """二分法找 f＝0（f(lo)、f(hi) 要一正一負）。"""
    pos = f(lo) > 0
    for _ in range(50):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == pos:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ───────────────────────── 脛前肌訓練機（側面，坐著，人面向右；小腿和腳畫得比其他圖大） ─────────────────────────
TB_HIP = (86.0, 116.0)
TB_SH = (83.0, 58.0)
TB_HEAD = (85.0, 38.0)
TB_TORSO = dist(TB_HIP, TB_SH)
TB_NECK = dist(TB_SH, TB_HEAD)
TB_HAND = (112.0, 117.0)            # 手握座椅旁的把手（同腿伸展那張）
TB_UA, TB_FA = 37.0, 27.0
TB_THIGH, TB_SHIN = 68.0, 62.0
TB_A, TB_S = -5.0, 27.0             # 大腿、小腿的畫面角度（膝蓋約 148 度，微彎、不打直）
TB_KNEE = add(TB_HIP, unit(TB_A), TB_THIGH)
TB_ANKLE = add(TB_KNEE, unit(TB_S), TB_SHIN)      # 機台轉軸對齊腳踝
TB_F0, TB_F1 = -20.0, -82.0         # 腳掌的畫面角度：腳尖往前壓（約 43 度）→ 往小腿勾（約 19 度）
# 腳的形狀（沿腳掌往前, 往腳背那側）：腳跟、腳尖；腳踝是 (0, 0)
TB_HEEL, TB_TOE = (-5.0, -6.0), (31.0, -6.0)
TB_PAD, TB_PAD_R = (24.0, 7.0), 8.0               # 滾輪墊：壓在腳背前段
TB_PLATE, TB_PLATE_R = 57.0, 12.0                 # 槓桿末端的配重片（離轉軸 57）


def tb_at(base, f, p):
    """腳（或槓桿）上的點：f＝方向角度，p＝(沿方向, 往腳背那側)。"""
    return add(add(base, unit(f), p[0]), unit(f - 90), p[1])


def tb_foot(ankle, f):
    return [ankle, tb_at(ankle, f, TB_HEEL), tb_at(ankle, f, TB_TOE), ankle]


def tb_lever(ankle, f):
    """腳踝離開轉軸時（錯誤②），解出滾輪墊剛好貼著腳背的槓桿角度；腳踝在轉軸上時就等於腳的角度。"""
    n = unit(f - 90 + math.degrees(math.atan2(-TB_TOE[1], TB_TOE[0])))     # 腳背那條線的法線
    gap0 = dist((0, 0), TB_PAD) * math.sin(math.atan2(TB_PAD[1], TB_PAD[0]) - math.atan2(TB_TOE[1], TB_TOE[0]))

    def off(phi):
        c = tb_at(TB_ANKLE, phi, TB_PAD)
        return (c[0] - ankle[0]) * n[0] + (c[1] - ankle[1]) * n[1] - gap0
    lo = f - 90 + math.degrees(math.atan2(-TB_TOE[1], TB_TOE[0]) + math.atan2(TB_PAD[1], TB_PAD[0]))
    return solve(off, lo, lo + 180)        # lo＝墊子離腳背最遠的角度，往前轉會越來越靠近


def tb_scene(label, still, lever_fn):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(104, 132), (104, 182)])
    sc.poly("m", lambda t: [(72, 128), (138, 128)])                                 # 座椅
    sc.poly("f", lambda t: [(TB_ANKLE[0], 156), (TB_ANKLE[0], 182)])
    sc.poly("m", lambda t: [(TB_ANKLE[0] - 9, 152.5), (TB_ANKLE[0] + 9, 152.5)])    # 腳跟的支點
    at = lambda t, p: tb_at(TB_ANKLE, lever_fn(t), p)
    sc.poly("f", lambda t: [TB_ANKLE, at(t, (TB_PLATE, 0))])                        # 槓桿
    sc.poly("f", lambda t: [at(t, (41, 0)), at(t, TB_PAD)])                         # 連到滾輪墊
    sc.dot(MACHINE, lambda t: at(t, (TB_PLATE, 0)), TB_PLATE_R)                     # 配重片
    sc.dot(FRAME, lambda t: at(t, (TB_PLATE, 0)), 3.5)
    sc.dot(MACHINE, lambda t: TB_ANKLE, 7)                                          # 轉軸
    return sc


def tb_pad(sc, lever_fn):
    sc.dot(MACHINE, lambda t: tb_at(TB_ANKLE, lever_fn(t), TB_PAD), TB_PAD_R)


def tb_arm(sh):
    s0 = add(sh, (1.0, 4.0))
    return [s0, ik(s0, TB_HAND, TB_UA, TB_FA, +1), TB_HAND]


def tibia():
    f = lambda t: lerp(TB_F0, TB_F1, prog(t))

    # 正確
    sc = tb_scene("脛前肌訓練機動畫：坐直、膝蓋微彎不動，腳背頂住滾輪墊，只動腳踝把腳尖往小腿方向勾 2 秒、停 1 秒、"
                  "慢慢放回 3 秒", 1.6, f)
    sc.dot(SKIN, lambda t: TB_HEAD, 13)
    sc.poly("p", lambda t: [TB_HIP, TB_SH])
    sc.poly("p", lambda t: [TB_HIP, TB_KNEE])
    sc.poly("p", lambda t: tb_arm(TB_SH))
    sc.poly("p", lambda t: tb_foot(TB_ANKLE, f(t)))
    sc.poly("t", lambda t: [TB_KNEE, TB_ANKLE])
    tb_pad(sc, f)
    arc_arrow(sc, TB_ANKLE, 82, -28, -66, W_PUSH)
    arc_arrow(sc, TB_ANKLE, 82, -70, -32, W_BACK)
    phase_labels(sc, 188, 40, "往小腿勾 2 秒", "慢慢放回 3 秒")
    mark = [(1.0, PUSH + HOLD)]
    sc.marker(1, lambda t: lerp2(TB_HIP, TB_SH, 0.45), "坐直", 66, 94, anchor="end", win=mark)
    sc.marker(2, lambda t: TB_KNEE, "膝蓋不動", TB_KNEE[0] - 4, 91, anchor="middle", win=mark)
    correct = sc

    # 錯誤 ①：駝背（上身總長不變，肩膀往前掉、背拱成圓弧）
    k = lambda t: lerp(0.45, 1.0, prog(t))
    sh1 = lambda t: add(TB_HIP, unit(lerp(-93, -66, k(t))), lerp(TB_TORSO, 45.0, k(t)))
    head1 = lambda t: add(sh1(t), unit(lerp(-84, -38, k(t))), TB_NECK)
    sc = tb_scene("錯誤示範：脛前肌訓練機勾腳尖時駝背，沒有坐直", 2.5, f)
    sc.poly("g", lambda t: [TB_HIP, TB_SH])
    sc.dot(SKIN, head1, 13)
    sc.poly("p", lambda t: [TB_HIP, TB_KNEE, TB_ANKLE])
    sc.poly("p", lambda t: tb_arm(sh1(t)))
    sc.poly("p", lambda t: tb_foot(TB_ANKLE, f(t)))
    sc.poly("r", lambda t: bent(TB_HIP, sh1(t), TB_TORSO, -1))
    tb_pad(sc, f)
    sc.cross()
    top_label(sc, "駝背、沒坐直")
    ghost_caption(sc, "灰色虛線＝正確：坐直，下背不拱起、不駝背")
    wrong1 = sc

    # 錯誤 ②：腿往上抬帶著腳走，腳踝幾乎沒動（腳跟離開支點，滾輪墊是被抬上去的）
    a2 = lambda t: lerp(TB_A, -24.0, prog(t))
    s2 = lambda t: lerp(TB_S, 46.0, prog(t))
    f2 = lambda t: lerp(TB_F0, -20.0, prog(t))
    knee2 = lambda t: add(TB_HIP, unit(a2(t)), TB_THIGH)
    ankle2 = lambda t: add(knee2(t), unit(s2(t)), TB_SHIN)
    lev2 = lambda t: tb_lever(ankle2(t), f2(t))
    sc = tb_scene("錯誤示範：脛前肌訓練機勾腳尖時膝蓋跟著抬起來，不是只動腳踝", 2.5, lev2)
    sc.poly("g", lambda t: [TB_HIP, TB_KNEE, TB_ANKLE])
    sc.dot(SKIN, lambda t: TB_HEAD, 13)
    sc.poly("p", lambda t: [TB_HIP, TB_SH])
    sc.poly("p", lambda t: tb_foot(ankle2(t), f2(t)))
    sc.poly("p", lambda t: [lerp2(knee2(t), ankle2(t), 0.35), ankle2(t)])
    sc.poly("r", lambda t: [TB_HIP, knee2(t), lerp2(knee2(t), ankle2(t), 0.35)])
    sc.poly("p", lambda t: tb_arm(TB_SH))
    tb_pad(sc, lev2)
    sc.cross()
    top_label(sc, "膝蓋跟著抬")
    ghost_caption(sc, "灰色虛線＝正確：膝蓋留在原位，只動腳踝")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 髖部旋轉訓練機：單腳往後推（側面，站著，人面向右） ─────────────────────────
RH_HIP = (128.0, 92.0)              # 機台轉軸對齊髖關節
RH_SH = (130.0, 46.0)
RH_HEAD = (133.0, 27.0)
RH_TORSO = dist(RH_HIP, RH_SH)
RH_THIGH, RH_SHIN, RH_FOOT = 40.0, 37.0, 14.0
RH_STAND = (124.0, 168.0)           # 支撐腳的腳踝（膝蓋微彎）
RH_FLEX = 45.0                      # 練的那條腿膝蓋固定彎這麼多（腳才不會掃到平台）
RH_T0, RH_T1 = 32.0, -13.0          # 大腿角度：從垂直往前 32 度 → 推過垂直線 13 度
RH_HAND = (176.0, 70.0)
RH_UA, RH_FA = 30.0, 29.0
RH_PAD, RH_PAD_R = (36.0, 11.0), 7.0              # 滾輪墊：沿大腿 36（膝蓋後側）、往後 11


def rh_u(th):
    """從髖往下、往前 th 度的方向（負的＝往後）。"""
    return (math.sin(math.radians(th)), math.cos(math.radians(th)))


def rh_leg(th, flex=RH_FLEX):
    """回傳 (膝, 腳踝, 腳尖)；膝蓋只往後彎，腳掌微微勾起。"""
    knee = add(RH_HIP, rh_u(th), RH_THIGH)
    ankle = add(knee, rh_u(th - flex), RH_SHIN)
    return knee, ankle, add(ankle, rot(rh_u(th - flex), -110), RH_FOOT)


def rh_pad(th):
    u = rh_u(th)
    return add(add(RH_HIP, u, RH_PAD[0]), (-u[1], u[0]), RH_PAD[1])


def rh_sh(lean, chord=RH_TORSO):
    """上身往前傾 lean 度（0＝挺直）時的肩膀。"""
    return add(RH_HIP, rot((RH_SH[0] - RH_HIP[0], RH_SH[1] - RH_HIP[1]), lean), chord / RH_TORSO)


def rh_scene(label, still, th_fn):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(200, 50), (200, 182)])                       # 立柱
    sc.poly("f", lambda t: [(200, 92), RH_HIP])                           # 轉軸的橫梁（在人的旁邊）
    sc.poly("f", lambda t: [(176, 58), (200, 58)])
    sc.poly("f", lambda t: [(176, 82), (200, 82)])
    sc.poly("m", lambda t: [(176, 56), (176, 84)])                        # 直立把手
    sc.poly("m", lambda t: [(106, 176), (156, 176)])                      # 站的平台
    sc.dot(MACHINE, lambda t: RH_HIP, 9.5)                                # 轉軸
    sc.poly("f", lambda t: [RH_HIP, rh_pad(th_fn(t))])                    # 槓桿臂
    sc.dot(MACHINE, lambda t: rh_pad(th_fn(t)), RH_PAD_R)                 # 滾輪墊（膝蓋後側）
    return sc


def rh_stand_leg(sc):
    sc.poly("p", lambda t: [RH_HIP, ik(RH_HIP, RH_STAND, RH_THIGH, RH_SHIN, -1), RH_STAND, add(RH_STAND, (14, 0))])


def rh_arm(sh, lean=0.0):
    s0 = add(sh, rot((1.0, 4.0), lean))
    return [s0, ik(s0, RH_HAND, RH_UA, RH_FA, +1), RH_HAND]


def rotary_hip():
    th = lambda t: lerp(RH_T0, RH_T1, prog(t))
    glute = [(-2.0, -13.0), (-19.0, -3.0), (-4.0, 12.0)]
    glute = [add(RH_HIP, lerp2(lerp2(glute[0], glute[1], i / 10), lerp2(glute[1], glute[2], i / 10), i / 10))
             for i in range(11)]

    # 正確
    sc = rh_scene("髖部旋轉訓練機動畫（往後推）：站直扶住把手，墊子在膝蓋後側，單腳往後推 2 秒到髖部伸直、停 1 秒、"
                  "慢慢放回 3 秒", 1.6, th)
    rh_stand_leg(sc)
    sc.dot(SKIN, lambda t: RH_HEAD, 12.5)
    sc.poly("p", lambda t: [RH_HIP, RH_SH])
    sc.poly("p", lambda t: rh_arm(RH_SH))
    sc.poly("p", lambda t: list(rh_leg(th(t))))
    sc.poly("t", lambda t: glute)
    sc.poly("t", lambda t: [RH_HIP, rh_leg(th(t))[0]])
    arc_arrow(sc, RH_HIP, 92, 121, 152, W_PUSH)
    arc_arrow(sc, RH_HIP, 92, 158, 127, W_BACK)
    phase_labels(sc, 200, 34, "往後推 2 秒", "慢慢放回 3 秒")
    mark = [(1.0, PUSH + HOLD)]
    sc.marker(1, lambda t: lerp2(RH_HIP, RH_SH, 0.36), "下背不凹", 112, 80, anchor="end", win=mark)
    sc.marker(2, lambda t: lerp2(RH_HIP, RH_SH, 0.9), "上身挺直", 112, 55, anchor="end", win=mark)
    correct = sc

    # 錯誤 ①：腿抬太高，骨盆往前翻、下背凹下去，上身往前倒（上身總長不變：下面 6 成是彎的、上面是直的）
    def spine(t):
        k = prog(t)
        rest = math.degrees(math.atan2(RH_SH[0] - RH_HIP[0], RH_HIP[1] - RH_SH[1]))
        low, up = lerp(rest, 84.0, k), lerp(rest, 14.0, k)          # 骨盆那端、胸口那端從垂直往前倒幾度
        n, ps = 20, [RH_HIP]
        for i in range(n):
            x = min(1.0, (i + 0.5) / n / 0.6)
            ps.append(add(ps[-1], rot((0.0, -1.0), lerp(low, up, x)), RH_TORSO / n))
        return ps

    th1 = lambda t: lerp(RH_T0, -56.0, prog(t))
    sh1 = lambda t: spine(t)[-1]
    head1 = lambda t: add(sh1(t), rot((RH_HEAD[0] - RH_SH[0], RH_HEAD[1] - RH_SH[1]), 10.0 * prog(t)))
    sc = rh_scene("錯誤示範：髖部旋轉訓練機往後推時腿抬太高，下背跟著凹下去", 2.5, th1)
    sc.poly("g", lambda t: [RH_SH, RH_HIP, *rh_leg(RH_T1)[:2]])
    rh_stand_leg(sc)
    sc.dot(SKIN, head1, 12.5)
    sc.poly("p", lambda t: list(rh_leg(th1(t))))
    sc.poly("p", lambda t: spine(t)[12:])
    sc.poly("p", lambda t: rh_arm(sh1(t), 14.0 * prog(t)))
    sc.poly("r", lambda t: [rh_leg(th1(t))[0]] + spine(t)[:13])
    sc.cross()
    top_label(sc, "腿抬太高")
    sc.text("下背跟著凹", 104, 70, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：推到髖部伸直就好")
    wrong1 = sc

    # 錯誤 ②：用甩的（腿 0.4 秒甩到後面、很快掉回來，上身前後晃；背是直的，跟錯誤①分開）
    def fling(t):
        """1＝腿甩到最後面、上身往前倒；負的＝腿甩回前面、上身往後仰。每 1.5 秒甩一下。"""
        u = t % 1.5
        wind = ease(1 - u / 0.3) + ease((u - 1.2) / 0.3)
        return tempo_prog(0.4, 0.15, 0.35, start=0.3)(u) - wind
    th2 = lambda t: lerp(24.0, -28.0, fling(t)) if fling(t) >= 0 else lerp(24.0, 38.0, -fling(t))
    lean2 = lambda t: 24.0 * fling(t) if fling(t) >= 0 else 12.0 * fling(t)
    sh2 = lambda t: rh_sh(lean2(t))
    head2 = lambda t: add(RH_HIP, rot((RH_HEAD[0] - RH_HIP[0], RH_HEAD[1] - RH_HIP[1]), lean2(t)))
    sc = rh_scene("錯誤示範：髖部旋轉訓練機用甩的往後踢，上身跟著前後晃", 0.8, th2)
    sc.poly("g", lambda t: [RH_HIP, RH_SH])
    sc.poly("g", lambda t: circle_pts(RH_HEAD, 12.5))
    rh_stand_leg(sc)
    sc.dot(SKIN, head2, 12.5)
    sc.poly("p", lambda t: [RH_HIP, *rh_leg(th2(t))])
    sc.poly("r", lambda t: [RH_HIP, sh2(t)])
    sc.poly("p", lambda t: rh_arm(sh2(t), lean2(t)))
    sc.cross()
    top_label(sc, "用甩的")
    sc.text("上身前後晃", 98, 52, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：上身全程挺直，慢慢推")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 四向頸部訓練機：往前推（側面，坐著，人面向右；脖子畫得比其他圖長） ─────────────────────────
NK_HIP = (106.0, 128.0)
NK_BASE = (103.0, 76.0)             # 頸部底端（機台轉軸對齊這裡）
NK_KNEE, NK_ANKLE, NK_TOE = (162.0, 128.0), (164.0, 176.0), (180.0, 176.0)
NK_HEAD = (3.0, 31.0)               # 頭的位置（往前, 往上），從頸部底端算；跟著脖子轉
NK_EYE = (10.0, 34.0)               # 眼睛（看得出臉朝哪邊、頭有沒有轉）
NK_PAD_X, NK_PAD_Y, NK_PAD_HALF = 20.4, 33.0, 9.0     # 墊子貼著額頭
NK_HAND = (156.0, 104.0)
NK_UA, NK_FA = 32.0, 30.0
NK_A1 = 26.0                        # 往前推的角度（幅度小、溫和）


def nk_at(base, a, p):
    """繞 base 往前轉 a 度後的點；p＝(往前, 往上)。"""
    return add(base, rot((p[0], -p[1]), a))


def nk_scene(label, still, lever_fn):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(118, 144), (118, 182)])
    sc.poly("f", lambda t: [(64, 182), (64, 76), NK_BASE])                        # 椅子後面的立柱、橫梁
    sc.poly("m", lambda t: [(88, 140), (148, 140)])                               # 椅墊
    sc.poly("m", lambda t: [(94, 132), (90, 92)])                                 # 椅背
    sc.poly("f", lambda t: [(146, 140), (156, 112)])
    sc.poly("m", lambda t: [(156, 98), (156, 111)])                               # 把手
    at = lambda t, p: nk_at(NK_BASE, lever_fn(t), p)
    sc.poly("f", lambda t: [NK_BASE, at(t, (31, 6)), at(t, (31, NK_PAD_Y)), at(t, (NK_PAD_X, NK_PAD_Y))])   # 槓桿
    sc.poly("m", lambda t: [at(t, (NK_PAD_X, NK_PAD_Y - NK_PAD_HALF)), at(t, (NK_PAD_X, NK_PAD_Y + NK_PAD_HALF))])
    sc.dot(MACHINE, lambda t: NK_BASE, 8)                                         # 轉軸
    return sc


def nk_body(sc, base_fn, a_fn, neck_sty):
    """base_fn(t)＝頸部底端的位置，a_fn(t)＝脖子（和頭）往前的角度。"""
    sc.poly("p", lambda t: [NK_HIP, NK_KNEE, NK_ANKLE, NK_TOE])
    sc.poly("p", lambda t: [NK_HIP, base_fn(t)])

    def arm(t):
        s0 = lerp2(base_fn(t), NK_HIP, 0.1)
        return [s0, ik(s0, NK_HAND, NK_UA, NK_FA, +1), NK_HAND]
    sc.poly("p", arm)
    sc.poly(neck_sty, lambda t: [base_fn(t), nk_at(base_fn(t), a_fn(t), NK_HEAD)])
    sc.dot(SKIN, lambda t: nk_at(base_fn(t), a_fn(t), NK_HEAD), 13)
    sc.dot(MACHINE, lambda t: nk_at(base_fn(t), a_fn(t), NK_EYE), 2.4)


def neck4():
    a = lambda t: NK_A1 * prog(t)

    # 正確（錯誤①找不到權威來源，只標②）
    sc = nk_scene("四向頸部訓練機動畫（往前推）：坐直、肩膀放鬆不動，額頭貼著墊子慢慢往前推 2 秒、停 1 秒、慢慢放回 3 秒",
                  1.6, a)
    nk_body(sc, lambda t: NK_BASE, a, "t")
    arc_arrow(sc, NK_BASE, 62, -62, -36, W_PUSH)
    arc_arrow(sc, NK_BASE, 62, -34, -60, W_BACK)
    phase_labels(sc, 188, 40, "往前推 2 秒", "慢慢放回 3 秒")
    sc.marker(2, lambda t: nk_at(NK_BASE, a(t), (31, 7)), "慢慢推", 172, 84, win=[(0.4, PUSH)])
    correct = sc

    # 錯誤 ②：用甩的（每 1.5 秒來回甩一下，上身也跟著往前晃）
    def fling(t):
        return tempo_prog(0.4, 0.15, 0.4, start=0.35)(t % 1.5)
    lean = lambda t: 11.0 * fling(t)
    base2 = lambda t: add(NK_HIP, rot((NK_BASE[0] - NK_HIP[0], NK_BASE[1] - NK_HIP[1]), lean(t)))
    a2 = lambda t: lerp(-14.0, 44.0, fling(t))

    def lev2(t):
        """上身晃動時頸部底端離開轉軸，解出墊子剛好貼著頭的槓桿角度。"""
        h = nk_at(base2(t), a2(t), NK_HEAD)
        gap = dist(NK_HEAD, (NK_PAD_X, NK_PAD_Y))
        return solve(lambda phi: dist(nk_at(NK_BASE, phi, (NK_PAD_X, NK_PAD_Y)), h) - gap, a2(t) - 8, a2(t) + 90)
    sc = nk_scene("錯誤示範：四向頸部訓練機動太快、頭用甩的，上身也跟著晃", 0.8, lev2)
    sc.poly("g", lambda t: [NK_HIP, NK_BASE, nk_at(NK_BASE, a(t), NK_HEAD)])
    sc.poly("g", lambda t: circle_pts(nk_at(NK_BASE, a(t), NK_HEAD), 13))
    nk_body(sc, base2, a2, "r")
    sc.cross()
    top_label(sc, "用甩的")
    sc.text("0.4 秒甩一下", 196, 84, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確：慢慢推，肩膀和上身不動")
    wrong2 = sc
    return correct, None, wrong2


BUILDERS = {"tibia": tibia, "rotary_hip": rotary_hip, "neck4": neck4}
