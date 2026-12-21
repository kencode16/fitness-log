"""機械式深蹲、腿伸展、小腿提踵的動畫（squat_machine、leg_ext、calf）。

人和機台的位置、比例、面向、黃色（練到的肌肉）沿用 v1.3.0 的靜態圖；
大腿、小腿長度全程固定，膝蓋用 ik() 反算；滑座、肩墊、滾筒墊、壓膝墊、手都跟著人動。
"""
import math

from .core import (DUR, GRAY_TEXT, PUSH, RED, W_BACK, W_PUSH, Scene, add, ghost_caption, ik, lerp, phase_labels,
                   prog, tempo_prog, top_label, view_label)

MACHINE = "#5b6470"
SKIN = "#eef0f3"


def rot(v, deg):
    """向量 v 轉 deg 度（畫面座標 y 往下，正的是順時針）。"""
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def arc_pts(c, r, a0, a1, n=16):
    """以 c 為圓心、半徑 r，從角度 a0 畫到 a1（度；0＝正下方，正的往右轉上來）。"""
    out = []
    for i in range(n + 1):
        a = math.radians(lerp(a0, a1, i / n))
        out.append((c[0] + r * math.sin(a), c[1] + r * math.cos(a)))
    return out


def arc_arrow(sc, c, r, a0, a1, win):
    """彎的箭頭（沿圓弧）：弧線用 poly、最後一小段用 arrow 畫出箭頭。"""
    ps = arc_pts(c, r, a0, a1)
    sc.poly("a", lambda t, ps=ps: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


# ───────────────────────── 機械式深蹲（側面，背靠 45 度斜板，人面向右） ─────────────────────────
SQ_HIP = (152.0, 140.0)             # 原圖的髖（以這裡為基準，滑座沿 45 度滑軌往左上移 u：x、y 各減 u）
SQ_THIGH = math.hypot(64, 38)       # 原圖大腿 74.4
SQ_SHIN = math.hypot(8, 52)         # 原圖小腿 52.6
SQ_ANKLE = (208.0, 160.0)           # 腳踩在踏板上不動（比原圖往左下移，蹲到大腿水平時膝蓋才會約 100 度）
SQ_TOE = add(SQ_ANKLE, (22, -7))    # 腳掌方向沿用原圖
SQ_PLATE = [(200.0, 173.6), (248.0, 158.3)]   # 踏板（和腳掌平行）
SQ_BOTTOM, SQ_TOP = 100.0, 160.0    # 膝蓋角度：蹲到大腿約水平、站到膝蓋快伸直（不鎖死）
SQ_SHALLOW = 138.0                  # 錯誤②：只蹲到這裡


def sq_u(kappa):
    """膝蓋角度 kappa（180＝打直）時，滑座從原圖位置往左上移了多少。"""
    d2 = SQ_THIGH ** 2 + SQ_SHIN ** 2 - 2 * SQ_THIGH * SQ_SHIN * math.cos(math.radians(kappa))
    vx, vy = SQ_HIP[0] - SQ_ANKLE[0], SQ_HIP[1] - SQ_ANKLE[1]
    s = vx + vy
    return (s + math.sqrt(s * s - 2 * (vx * vx + vy * vy - d2))) / 2


def sq_off(kappa):
    u = sq_u(kappa)
    return (-u, -u)


def sq_hip(kappa):
    return add(SQ_HIP, sq_off(kappa))


def sq_knee(kappa):
    return ik(sq_hip(kappa), SQ_ANKLE, SQ_THIGH, SQ_SHIN, -1)


def sq_shoulder(kappa):
    return add((104.0, 94.0), sq_off(kappa))


def sq_head(kappa):
    return add((90.0, 80.0), sq_off(kappa))


def sq_scene(label, still, kappa_fn):
    """側面：地板、滑軌、踏板、滑座（背墊＋肩墊）、頭、上身、手；腿由各張自己畫。"""
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(166, 182), (44, 60)])                 # 45 度滑軌（往上加長，滑座到頂也還在軌上）
    sc.poly("f", lambda t: [(226, 169), (226, 182)])               # 踏板支架
    sc.poly("m", lambda t: SQ_PLATE)                               # 踏板
    off = lambda t: sq_off(kappa_fn(t))
    sc.poly("m", lambda t: [add((150, 152), off(t)), add((102, 104), off(t))])   # 背墊（滑座）
    sc.poly("m", lambda t: [add((102, 92), off(t)), add((118, 76), off(t))])     # 肩墊
    sc.dot(SKIN, lambda t: sq_head(kappa_fn(t)), 13)
    sc.poly("p", lambda t: [sq_shoulder(kappa_fn(t)), sq_hip(kappa_fn(t))])     # 上身貼著背墊
    sc.poly("p", lambda t: [add(p, off(t)) for p in ((108, 98), (128, 100), (120, 80))])   # 手握肩墊把手
    return sc


# 正面看（錯誤①用）：高度沿用側面的髖、膝蓋高度，左右位置另外定
SQF_C = 160.0
SQF_HIP_W = 14.0       # 髖關節離中線
SQF_FOOT_W = 26.0      # 腳（第二根腳趾）離中線
SQF_ANKLE_Y = 162.0


def sqf_y(kappa):
    return sq_hip(kappa)[1], sq_knee(kappa)[1]


def sqf_scene(label, still, kappa_fn):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 175), (160, 182)])
    sc.poly("m", lambda t: [(110, 171), (210, 171)])               # 踏板
    for s in (-1, 1):
        fx = SQF_C + s * SQF_FOOT_W
        sc.poly("p", lambda t, fx=fx, s=s: [(fx - s * 3, 166), (fx + s * 8, 166)])   # 腳掌（腳尖微微朝外）
    hy = lambda t: sqf_y(kappa_fn(t))[0]
    for s in (-1, 1):
        # 肩墊壓在肩膀上、手握肩墊前端的把手，跟著身體上下
        sc.poly("m", lambda t, s=s: [(SQF_C + s * 10, hy(t) - 50), (SQF_C + s * 26, hy(t) - 50)])
        sc.poly("p", lambda t, s=s: [(SQF_C + s * 22, hy(t) - 42), (SQF_C + s * 36, hy(t) - 28),
                                     (SQF_C + s * 30, hy(t) - 50)])
    sc.dot(SKIN, lambda t: (SQF_C, hy(t) - 63), 13)
    sc.poly("p", lambda t: [(SQF_C, hy(t) - 47), (SQF_C, hy(t) - 3)])
    sc.poly("p", lambda t: [(SQF_C - 22, hy(t) - 42), (SQF_C + 22, hy(t) - 42)])
    sc.poly("p", lambda t: [(SQF_C - SQF_HIP_W, hy(t)), (SQF_C + SQF_HIP_W, hy(t))])
    return sc


def squat_machine():
    kap = lambda t: lerp(SQ_BOTTOM, SQ_TOP, prog(t))
    hip = lambda t: sq_hip(kap(t))
    knee = lambda t: sq_knee(kap(t))

    # 正確：起點是蹲到大腿約水平，往上站到膝蓋快伸直
    sc = sq_scene("機械式深蹲動畫：背貼斜板、肩膀頂住肩墊，從大腿約水平的蹲姿往上站 2 秒到膝蓋快伸直（不鎖死）、"
                  "停 1 秒、慢慢蹲下 3 秒", 0.0, kap)
    sc.poly("t", lambda t: [hip(t), knee(t)])
    sc.poly("p", lambda t: [knee(t), SQ_ANKLE, SQ_TOE])
    sc.arrow((172, 68), (142, 38), win=W_PUSH)
    sc.arrow((142, 38), (172, 68), win=W_BACK)
    phase_labels(sc, 182, 46, "往上站 2 秒", "慢慢蹲下 3 秒")
    bottom = [(0.0, 0.5), (5.2, DUR + 1)]
    sc.marker(1, knee, "膝蓋對準腳尖", 214, 132, win=[(0.0, PUSH), (5.2, DUR + 1)])
    sc.marker(2, lambda t: add(hip(t), (knee(t)[0] - hip(t)[0], knee(t)[1] - hip(t)[1]), 0.5),
              "蹲到大腿水平", 118, 92, win=bottom)
    correct = sc

    # 錯誤 ①：站起來時兩膝往內夾（正面看；高度跟正確動畫同步，膝蓋越站越往中線靠，最多 15）
    sc = sqf_scene("錯誤示範（正面）：機械式深蹲站起來時兩個膝蓋往內夾，沒有對準腳尖", 2.5, kap)
    for s in (-1, 1):
        hipx = SQF_C + s * SQF_HIP_W
        footx = SQF_C + s * SQF_FOOT_W
        hp = lambda t, hx=hipx: (hx, sqf_y(kap(t))[0])
        k_ok = lambda t, fx=footx: (fx, sqf_y(kap(t))[1])                       # 正確：膝蓋在腳尖正上方
        k_bad = lambda t, s=s, fx=footx: (fx - s * 15 * prog(t), sqf_y(kap(t))[1])
        near_knee = lambda t, hp=hp, k=k_bad: add(hp(t), (k(t)[0] - hp(t)[0], k(t)[1] - hp(t)[1]), 0.7)
        sc.poly("g", lambda t, hp=hp, k=k_ok, fx=footx: [hp(t), k(t), (fx, SQF_ANKLE_Y)])
        sc.poly("p", lambda t, hp=hp, nk=near_knee: [hp(t), nk(t)])           # 大腿上段白色
        sc.poly("r", lambda t, nk=near_knee, k=k_bad, fx=footx: [nk(t), k(t), (fx, SQF_ANKLE_Y)])   # 膝蓋＋小腿紅色
    sc.cross()
    view_label(sc, "正面看")
    top_label(sc, "膝蓋往內夾")
    sc.text("沒對準腳尖", 198, 128, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確：膝蓋對準第二根腳趾")
    wrong1 = sc

    # 錯誤 ②：只蹲一點點
    kap2 = lambda t: lerp(SQ_SHALLOW, SQ_TOP, prog(t))
    sc = sq_scene("錯誤示範：機械式深蹲只蹲一點點，蹲太淺", 0.0, kap2)
    g_hip, g_knee = sq_hip(SQ_BOTTOM), sq_knee(SQ_BOTTOM)
    sc.poly("g", lambda t: [g_hip, g_knee, SQ_ANKLE])
    sc.poly("r", lambda t: [sq_hip(kap2(t)), sq_knee(kap2(t)), SQ_ANKLE])
    sc.poly("p", lambda t: [SQ_ANKLE, SQ_TOE])
    sc.cross()
    top_label(sc, "蹲太淺")
    ghost_caption(sc, "灰色虛線＝應該蹲到大腿約與地面平行")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 腿伸展（側面，坐著，人面向右） ─────────────────────────
LE_HIP = (78.0, 120.0)
LE_KNEE = (150.0, 120.0)            # 膝蓋不動；機台轉軸對準膝蓋
LE_SHIN = math.hypot(36, 38)        # 原圖小腿 52.3
LE_FOOT = math.hypot(10, 10)        # 原圖腳掌 14.1
LE_FOOT_TURN = -91.5                # 腳掌和小腿的夾角（原圖）
LE_PAD_AT, LE_PAD_OUT = 36.5, 9.4   # 滾筒墊在小腿往下 36.5、往前 9.4 的地方（原圖）


def le_dir(phi):
    """小腿方向：phi＝從垂直往前抬幾度（0＝膝蓋 90 度，90＝打直）。"""
    r = math.radians(phi)
    return (math.sin(r), math.cos(r))


def le_ankle(phi):
    return add(LE_KNEE, le_dir(phi), LE_SHIN)


def le_toe(phi):
    return add(le_ankle(phi), rot(le_dir(phi), LE_FOOT_TURN), LE_FOOT)


def le_pad_c(phi):
    u = le_dir(phi)
    return add(add(LE_KNEE, u, LE_PAD_AT), rot(u, -90), LE_PAD_OUT)


def le_pad(phi):
    c, u = le_pad_c(phi), le_dir(phi)
    return [add(c, u, -7), add(c, u, 7)]


def le_scene(label, still, phi_fn, shin_sty="p", thigh_sty="t"):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(106, 136), (106, 182)])
    sc.poly("m", lambda t: [(66, 132), (146, 132)])                # 椅墊
    sc.poly("m", lambda t: [(66, 124), (56, 54)])                  # 椅背
    sc.dot(MACHINE, lambda t: LE_KNEE, 6)                          # 轉軸（對準膝蓋）
    sc.poly("f", lambda t: [LE_KNEE, le_pad_c(phi_fn(t))])         # 擺臂
    sc.poly("m", lambda t: le_pad(phi_fn(t)))                      # 滾筒墊（跟著小腿）
    sc.dot(SKIN, lambda t: (66, 38), 13)
    sc.poly("p", lambda t: [(78, 120), (68, 56)])
    sc.poly("p", lambda t: [(70, 60), (80, 96), (98, 116)])        # 手握椅子旁的把手
    sc.poly(thigh_sty, lambda t: [LE_HIP, LE_KNEE])
    sc.poly(shin_sty, lambda t: [LE_KNEE, le_ankle(phi_fn(t))])
    sc.poly("p", lambda t: [le_ankle(phi_fn(t)), le_toe(phi_fn(t))])
    return sc


def leg_ext():
    p0, p1 = 0.0, 80.0     # 膝蓋 90 度 → 170 度（快伸直、不鎖死）
    phi = lambda t: lerp(p0, p1, prog(t))
    sc = le_scene("腿伸展機動畫：小腿頂住滾筒墊，往上踢直 2 秒到膝蓋快伸直（不甩、不猛力鎖死）、停 1 秒、"
                  "慢慢放下 3 秒到膝蓋約 90 度", 1.6, phi)
    # 彎箭頭在腳掌掃過的範圍外面（半徑 70），下端離地板留空
    arc_arrow(sc, LE_KNEE, 70, 48, 66, W_PUSH)
    arc_arrow(sc, LE_KNEE, 70, 66, 48, W_BACK)
    phase_labels(sc, 200, 56, "往上踢直 2 秒", "慢慢放下 3 秒")
    sc.marker(1, lambda t: LE_KNEE, "不甩、不鎖死", 154, 100, win=[(1.2, PUSH + 1.0)])
    sc.marker(2, lambda t: LE_KNEE, "放到約 90°", 158, 100, win=[(0.0, 0.5), (5.2, DUR + 1)])
    correct = sc

    # 錯誤 ①：0.4 秒甩上去、膝蓋猛力打直鎖死
    f1 = tempo_prog(0.4, 1.2, 3.0, start=0.4)
    phi1 = lambda t: lerp(p0, 90.0, f1(t))
    sc = le_scene("錯誤示範：腿伸展用甩的，約 0.4 秒就踢到完全打直、膝蓋猛力鎖死", 1.2, phi1,
                  shin_sty="r", thigh_sty="p")
    sc.ring(RED, lambda t: LE_KNEE, 11, win=[(0.8, 2.0)])
    sc.cross()
    top_label(sc, "甩上去、猛力鎖死")
    sc.text("0.4 秒甩上去", 214, 112, RED, size=14)
    ghost_caption(sc, "正確：用 2 秒慢慢伸，最高點不猛力鎖死")
    wrong1 = sc

    # 錯誤 ②：只在中間一小段動
    phi2 = lambda t: lerp(30.0, 55.0, prog(t))
    sc = le_scene("錯誤示範：腿伸展只在中間一小段動，沒有放到膝蓋約 90 度", 0.0, phi2,
                  shin_sty="r", thigh_sty="p")
    sc.poly("g", lambda t: [LE_KNEE, le_ankle(p0), le_toe(p0)])
    sc.cross()
    top_label(sc, "只做一半")
    ghost_caption(sc, "灰色虛線＝應該放到的位置（膝蓋約 90 度）")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 小腿提踵（坐姿，側面，人面向右） ─────────────────────────
CF_HIP = (96.0, 108.0)
CF_THIGH = 66.0                     # 原圖大腿
CF_SHIN = math.hypot(4, 44)         # 原圖小腿 44.2
CF_BALL = (180.0, 164.0)            # 前腳掌踩在踏板邊緣（腳跟繞這裡上下）
CF_TOE = (191.0, 164.0)             # 腳趾平貼踏板
CF_SHOULDER = (104.0, 52.0)
CF_UA, CF_FA = 35.0, 25.0          # 上臂、前臂（原圖 31＋22 在腳跟放到最低時手搆不到壓墊，加長約一成，跟腿伸展那張的手臂差不多長）
CF_LOW, CF_HIGH = -12.0, 32.0       # 腳跟角度：放到低於踏板、踮到最高
CF_HALF = 10.0                      # 錯誤②：只踮到這裡


def cf_ankle(alpha):
    """alpha＝腳跟抬起的角度（0＝腳掌水平，負的＝腳跟低於踏板）。"""
    r = math.radians(alpha)
    e, n = (-math.cos(r), -math.sin(r)), (math.sin(r), -math.cos(r))
    return add(add(CF_BALL, e, 20), n, 7)


def cf_heel(alpha):
    r = math.radians(alpha)
    return add(CF_BALL, (-math.cos(r), -math.sin(r)), 27)


def cf_knee(alpha):
    return ik(CF_HIP, cf_ankle(alpha), CF_THIGH, CF_SHIN, -1)


def cf_on_thigh(alpha, p):
    """大腿上的點（p＝沿大腿、往上的距離），壓膝墊和手跟著大腿轉。"""
    k = cf_knee(alpha)
    beta = math.degrees(math.atan2(k[1] - CF_HIP[1], k[0] - CF_HIP[0]))
    return add(CF_HIP, rot(p, beta))


def cf_scene(label, still, alpha_fn, shin_sty="t", foot_sty="p"):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(88, 124), (88, 182)])
    sc.poly("m", lambda t: [(80, 120), (146, 120)])                # 椅墊
    sc.poly("f", lambda t: [(214, 98), (214, 182)])                # 機架
    sc.poly("f", lambda t: [cf_on_thigh(alpha_fn(t), (68, -10)), (214, 98)])   # 擺臂
    sc.dot(MACHINE, lambda t: (214, 98), 6)                        # 轉軸
    sc.poly("m", lambda t: [cf_on_thigh(alpha_fn(t), (44, -10)), cf_on_thigh(alpha_fn(t), (70, -10))])   # 壓膝墊
    sc.poly("m", lambda t: [(180, 172), (208, 172)])               # 踏板
    sc.poly("f", lambda t: [(194, 176), (194, 182)])
    sc.dot(SKIN, lambda t: (108, 30), 13)
    sc.poly("p", lambda t: [CF_HIP, (104, 48)])
    hand = lambda t: cf_on_thigh(alpha_fn(t), (40, -16))
    sc.poly("p", lambda t: [(104, 52), ik(CF_SHOULDER, hand(t), CF_UA, CF_FA, 1), hand(t)])
    sc.poly("p", lambda t: [CF_HIP, cf_knee(alpha_fn(t))])
    sc.poly(shin_sty, lambda t: [cf_knee(alpha_fn(t)), cf_ankle(alpha_fn(t))])
    sc.poly(foot_sty, lambda t: [cf_heel(alpha_fn(t)), CF_BALL, CF_TOE])
    return sc


# 從上往下看腳掌的小圖（錯誤②用）：腳尖朝上，繞前腳掌轉
CFI_BOX = (230.0, 52.0, 306.0, 174.0)
CFI_BALLS = ((250.0, 120.0), (286.0, 120.0))


def cfi_foot(sc, ball, side, gamma_fn):
    """side=-1 左腳、+1 右腳；gamma_fn(t)＝腳尖往外轉幾度。腳印用圓點拼：腳跟、前腳掌、5 根腳趾。"""
    # 第一個是大拇趾（在內側，靠身體中線）
    toes = [(x * side, y) for x, y in ((-7.0, -13.0), (-3.5, -15.5), (0.0, -16.0), (3.5, -15.0), (6.5, -12.5))]

    def at(p, t):
        return add(ball, rot(p, side * gamma_fn(t)))   # 右腳順時針、左腳逆時針＝腳尖往外

    sc.poly("r", lambda t: [at((0, 20), t), at((0, -2), t)])
    sc.dot(RED, lambda t: at((0, 20), t), 5.5)
    sc.dot(RED, lambda t: at((0, -2), t), 7.5)
    for i, p in enumerate(toes):
        sc.dot(RED, lambda t, p=p: at(p, t), 2.8 if i == 0 else 2.2)


def calf():
    alpha = lambda t: lerp(CF_LOW, CF_HIGH, prog(t))
    sc = cf_scene("小腿提踵機動畫（坐姿）：膝蓋頂住壓墊、前腳掌踩在踏板邊緣，腳跟往上踮 2 秒到最高、停 1 秒、"
                  "慢慢放下 3 秒到腳跟低於踏板", 1.6, alpha)
    sc.arrow((130, 172), (130, 146), win=W_PUSH)
    sc.arrow((130, 140), (130, 166), win=W_BACK)
    phase_labels(sc, 186, 40, "往上踮 2 秒", "慢慢放下 3 秒")
    sc.marker(2, lambda t: cf_heel(alpha(t)), "踮到最高", 80, 150, anchor="end", win=[(1.2, PUSH + 1.0)])
    correct = sc

    # 錯誤 ①：找不到權威來源，不畫

    # 錯誤 ②：只踮一半，腳掌還往外轉
    alpha2 = lambda t: lerp(CF_LOW, CF_HALF, prog(t))
    sc = cf_scene("錯誤示範：小腿提踵只踮一半，而且腳尖往外轉（右邊小圖是從上往下看腳掌）", 2.5, alpha2,
                  shin_sty="r", foot_sty="r")
    hh = cf_heel(CF_HIGH)
    sc.poly("g", lambda t: [(hh[0] - 44, hh[1]), hh, CF_BALL])      # 最高點：腳跟該到的高度（水平虛線）＋腳掌
    x0, y0, x1, y1 = CFI_BOX
    sc.poly("c", lambda t: [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
    sc.text("從上面看", (x0 + x1) / 2, y0 + 17, GRAY_TEXT, size=12, anchor="middle", weight=600)
    gamma = lambda t: 20.0 * prog(t)
    for side, ball in zip((-1, 1), CFI_BALLS):
        sc.poly("g", lambda t, b=ball: [add(b, (0, 22)), add(b, (0, -20))])
        cfi_foot(sc, ball, side, gamma)
    sc.text("腳尖外轉", (x0 + x1) / 2, y1 - 10, RED, size=13, anchor="middle")
    sc.cross()
    top_label(sc, "踮一半、腳掌轉動")
    ghost_caption(sc, "灰色虛線＝應該踮到的最高點、腳尖朝前")
    wrong2 = sc
    return correct, None, wrong2


BUILDERS = {"squat_machine": squat_machine, "leg_ext": leg_ext, "calf": calf}
