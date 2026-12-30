"""槓鈴臥推、啞鈴臥推、槓鈴深蹲的動畫（barbell_bench、dumbbell_bench、barbell_squat），12-31 畫（v1.7.0）。

臥推的躺姿、比例、黃色（只塗胸肌、上臂留白）沿用 push.py 的 bench_press；槓桿換成自由重量，所以手走的是
「胸口中段 → 肩膀正上方」的路線。深蹲用小腿、大腿的傾斜角度算姿勢（長度自然固定），
上身的傾斜再反算成「槓一直在腳掌中間的正上方」。

側面看時，槓片畫在人的後面（實際上靠近看的人那片會擋住手），這樣才看得到手臂和胸口；
啞鈴用「短槓兩端各一塊」的樣子畫，小圖才認得出是啞鈴。
透視縮短、長度不固定的只有兩張：槓鈴臥推錯誤②（從上面看）的手臂、槓鈴深蹲錯誤②（正面看）的上身和腿。
"""
import math

from .core import (DUR, HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp, lerp2,
                   phase_labels, prog, tempo_prog, top_label, view_label)

BODY = "#eef0f3"
METAL = "#5b6470"       # 跟機台同色
PLATE = "#262b33"       # 槓片、啞鈴的底色（比背景亮一點）
MARK_TOP = (1.2, PUSH + HOLD)
MARK_BOT = [(0.0, 0.4), (5.0, DUR + 1)]


# ───────────────────────── 小工具 ─────────────────────────
def qbez(p0, p1, p2, n=10):
    """二次貝茲曲線取點。"""
    out = []
    for i in range(n + 1):
        s = i / n
        out.append(((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
                    (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]))
    return out


def norm(v):
    d = math.hypot(*v)
    return (v[0] / d, v[1] / d)


def polygon(sc, fill, ps):
    """不動的實心多邊形。"""
    sc.items.append(("polygon", (fill, ps), None))


def red_arrow(sc, p, q, win=None):
    sc.arrow(p, q, win=win, sty="x", head=RED)


def plate(sc, c_fn, r):
    """從側面看的槓片：厚厚的圓環（外緣半徑 r，中間是底色）。"""
    sc.dot(PLATE, c_fn, r - 6)
    sc.poly("m", lambda t: circle_pts(c_fn(t), r - 4.5))


# ───────────────────────── 臥推（側面，頭在左、臉朝上） ─────────────────────────
BN_NECK = (86.0, 119.0)       # 上身線的起點（脖子根）
BN_TORSO = 74.0               # 上身線長度（到髖）
BN_SH = (98.0, 119.0)         # 肩關節（在上身線上，手臂橫著時才不會凸出一塊）
BN_UA, BN_FA = 36.0, 35.0     # 上臂、前臂（跟 bench_press 一樣）
BN_THIGH, BN_SHIN = 54.0, 48.5
BN_ANKLE, BN_TOE = (206.0, 176.5), (225.0, 176.5)
BN_TOP = (98.5, 48.2)         # 推到頂：手在肩膀正上方、手肘伸直
BN_BAR_BOT = (126.0, 98.0)    # 槓輕碰胸口中段
BN_DB_BOT = (125.0, 102.0)    # 啞鈴放到胸口中段兩側（在身體旁邊，可以比槓低一點）
BN_LEGS = (64.0, 164.0)       # 長椅的腳
BN_PLATE = 19.0
BN_ARCH = 66.0                # 啞鈴臥推錯誤①：上身線最斜拱到幾度


def bn_theta(s, arch):
    """上身線在 s（0 脖子根～1 髖）的方向角（度，負的＝往上斜）；arch＝拱起幾度。
    上背（前一成多）留在椅面上，後面整段像拱橋彎起來，最高點在下背，屁股也跟著離開椅面。"""
    x = (s - 0.12) / 0.88
    if x <= 0:
        return 0.0
    return arch * lerp(-1.0, 0.55, x) * min(1.0, x / 0.12)


def bn_torso(arch, n=24):
    """上身線：從脖子根開始一小段一小段接出去，所以總長不變（拱起來時屁股會往頭那邊縮、離開椅面）。"""
    ps = [BN_NECK]
    for i in range(n):
        a = math.radians(bn_theta((i + 0.5) / n, arch))
        ps.append(add(ps[-1], (math.cos(a), math.sin(a)), BN_TORSO / n))
    return ps


def bn_on(arch, u, up, n=24):
    """上身線上離脖子根 u、往上（垂直身體）up 的點：肩關節、胸肌跟著上身走。"""
    ps = bn_torso(arch, n)
    x = u / BN_TORSO * n
    i = min(int(x), n - 1)
    d = norm((ps[i + 1][0] - ps[i][0], ps[i + 1][1] - ps[i][1]))
    return add(lerp2(ps[i], ps[i + 1], x - i), (d[1], -d[0]), up)


def bn_shoulder(arch=0.0):
    return bn_on(arch, BN_SH[0] - BN_NECK[0], BN_NECK[1] - BN_SH[1])


def bn_chest(arch=0.0, dip=0.0):
    """胸肌弧線（bench_press 同一條，中間高點往下壓 dip）。"""
    return qbez(bn_on(arch, 26, 6), bn_on(arch, 41, 19 - dip), bn_on(arch, 56, 6))


def bn_hand(p, bot):
    """p＝0 在胸口、1 推到頂；p<0＝壓進胸口。"""
    return lerp2(bot, BN_TOP, p)


def bn_leg(arch=0.0):
    hip = bn_torso(arch)[-1]
    return [hip, ik(hip, BN_ANKLE, BN_THIGH, BN_SHIN, -1), BN_ANKLE, BN_TOE]


def bn_bench(sc):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    for x in BN_LEGS:
        sc.poly("f", lambda t, x=x: [(x, 132), (x, 182)])
    sc.poly("m", lambda t: [(54, 128), (174, 128)])


def bn_rack(sc):
    """槓鈴架（頭那邊）：立柱＋掛勾。"""
    sc.poly("f", lambda t: [(38, 44), (38, 182)])
    sc.poly("f", lambda t: [(38, 66), (52, 66), (52, 57)])


DB_OUT, DB_HALF = 13.0, 5.0      # 啞鈴兩端離手多遠、兩端的半高（再加線的粗細）


def dumbbell(sc, c_fn):
    """啞鈴：短槓兩端各一塊（靠近看的人這一個，畫在身體前面）；手（白點）握在短槓中間。"""
    sc.poly("f", lambda t: [add(c_fn(t), (-DB_OUT, 0)), add(c_fn(t), (DB_OUT, 0))])
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: [add(c_fn(t), (s * DB_OUT, -DB_HALF)), add(c_fn(t), (s * DB_OUT, DB_HALF))])


def bn_scene(label, still, p_fn, tool, arch_fn=lambda t: 0.0, chest="t", torso="p", arm="p", dip_fn=lambda t: 0.0,
             under=None):
    """tool＝"bar"（槓鈴＋架子）或 "db"（啞鈴）；under＝畫在人下面的東西（灰色虛線）。"""
    bot = BN_BAR_BOT if tool == "bar" else BN_DB_BOT
    # 背拱起來時胸口變高，啞鈴的最低點跟著高一點（最多 16）
    hand = lambda t: add(bn_hand(p_fn(t), bot), (0, -16.0 * (1 - p_fn(t)) * arch_fn(t) / BN_ARCH))

    def arm_pts(t):
        sh = bn_shoulder(arch_fn(t))
        return [sh, ik(sh, hand(t), BN_UA, BN_FA, +1), hand(t)]

    sc = Scene(label, still)
    if tool == "bar":
        bn_rack(sc)
    bn_bench(sc)
    if tool == "bar":
        plate(sc, hand, BN_PLATE)
    if under:
        under(sc)
    sc.dot(BODY, lambda t: (66, 110), 13)
    sc.poly("p", lambda t: bn_leg(arch_fn(t)))
    sc.poly(torso, lambda t: bn_torso(arch_fn(t)))
    if tool == "db":
        dumbbell(sc, hand)
    if chest:
        sc.poly(chest, lambda t: bn_chest(arch_fn(t), dip_fn(t)))
    sc.poly(arm, arm_pts)
    if tool == "bar":
        sc.dot(METAL, hand, 5)          # 槓（從側面看是一個小圓），握在手裡
    return sc


# 從頭那端看（槓鈴臥推錯誤①）：兩手握在同一根槓上
BW_SH = {-1: (136.0, 119.0), 1: (184.0, 119.0)}
BW_OK, BW_BAD = 33.0, 80.0          # 手離身體中線多遠：比肩膀（24）略寬、太寬
BW_BOT, BW_TOP = 99.0, 77.0         # 槓的高度：碰到胸口、握太寬時最多只推得到這裡
BW_OK_TOP = 49.0                    # 正確握距推到頂的高度


def bw_arm(w, side, y):
    sh = BW_SH[side]
    hand = (160 + side * w, y)
    return [sh, ik(sh, hand, BN_UA, BN_FA, side), hand]


# 從上面看（槓鈴臥推錯誤②）：頭朝上；手臂往看的人伸，所以上臂、前臂看起來變短（透視縮短，長度不固定）
BU_C = 160.0
BU_CHEST = (BU_C, 93.0)             # 兩條鎖骨的交點（胸骨上端，不動）
BU_CLAV = 27.0                      # 中間到肩關節的長度（固定）
BU_UP = 44.0                        # 聳肩：肩膀往頭那邊轉幾度


def bu_shoulder(side, up):
    a = math.radians(up)
    return add(BU_CHEST, (side * BU_CLAV * math.cos(a), -BU_CLAV * math.sin(a)))


def barbell_bench():
    # 正確
    sc = bn_scene("槓鈴臥推動畫：躺在長椅上、雙腳踩地，把槓從胸口中段往上推 2 秒到肩膀正上方、停 1 秒、"
                  "慢慢放下 3 秒回到胸口中段", 1.5, prog, "bar")
    sc.arrow((162, 98), (162, 66), win=W_PUSH)
    sc.arrow((162, 56), (162, 88), win=W_BACK)
    phase_labels(sc, 180, 72, "往上推 2 秒", "慢慢放下 3 秒")
    sc.marker(1, lambda t: bn_hand(prog(t), BN_BAR_BOT), "比肩膀略寬", 128, 36, win=[MARK_TOP])
    sc.marker(2, lambda t: BN_SH, "肩膀別往上縮", 114, 156, anchor="middle", win=[MARK_TOP])
    correct = sc

    # 錯誤①：握得太寬（從頭那端看）
    bar_y = lambda t: lerp(BW_BOT, BW_TOP, prog(t))
    sc = Scene("錯誤示範（從頭那端看）：槓鈴臥推兩手握得比肩膀寬很多，手臂整個往外張開", 2.5)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    for s in (-1, 1):
        sc.poly("f", lambda t, s=s: [(160 + s * 98, 64), (160 + s * 98, 182)])       # 槓鈴架的兩根立柱
    sc.poly("f", lambda t: [(160, 134), (160, 182)])
    sc.poly("m", lambda t: [(134, 130), (186, 130)])                                 # 長椅
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: bw_arm(BW_OK, s, BW_OK_TOP))
    sc.poly("f", lambda t: [(36, bar_y(t)), (284, bar_y(t))])                        # 槓
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: [(160 + s * 113, bar_y(t) - 15), (160 + s * 113, bar_y(t) + 15)])   # 槓片（從這頭看是窄的）
    sc.poly("p", lambda t: [BW_SH[-1], BW_SH[1]])
    sc.dot(BODY, lambda t: (160, 110), 13)
    for s in (-1, 1):
        sc.poly("r", lambda t, s=s: bw_arm(BW_BAD, s, bar_y(t)))
    sc.cross()
    view_label(sc, "從頭那端看")
    top_label(sc, "握得太寬")
    ghost_caption(sc, "灰色虛線＝正確：握距比肩膀略寬就好")
    wrong1 = sc

    # 錯誤②：聳肩（從上面看；越往上推，肩膀越往耳朵縮）
    up = lambda t: BU_UP * prog(t)
    by = lambda t: lerp(132.0, 118.0, prog(t))          # 槓：從胸口中段往肩膀那邊移一點
    sc = Scene("錯誤示範（從上面看）：槓鈴臥推時聳肩，兩邊肩膀往耳朵的方向縮，脖子變短", 2.5)
    polygon(sc, PLATE, [(138, 36), (182, 36), (182, 172), (138, 172)])               # 長椅
    sc.poly("p", lambda t: [(BU_C - 13, 178), (BU_C - 13, 164), (BU_C + 13, 164), (BU_C + 13, 178)])   # 髖和大腿
    sc.poly("p", lambda t: [(BU_C, 72), BU_CHEST, (BU_C, 164)])
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: [BU_CHEST, bu_shoulder(s, 0)])
    sc.dot(BODY, lambda t: (BU_C, 58), 13)
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: [(BU_C + s * 88, by(t) - 15), (BU_C + s * 88, by(t) + 15)])
    sc.poly("f", lambda t: [(BU_C - 100, by(t)), (BU_C + 100, by(t))])
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [bu_shoulder(s, up(t)), (BU_C + s * 48, lerp(120.0, 104.0, prog(t))),
                                     (BU_C + s * 38, by(t))])
        sc.poly("r", lambda t, s=s: [BU_CHEST, bu_shoulder(s, up(t))])
        red_arrow(sc, (BU_C + s * 40, 82), (BU_C + s * 40, 68), win=[(0.6, PUSH + HOLD)])
    sc.text("肩膀往耳朵縮", 214, 78, RED, size=14)
    sc.cross()
    view_label(sc, "從上面看")
    top_label(sc, "聳肩")
    ghost_caption(sc, "灰色虛線＝正確：肩膀往下收，遠離耳朵")
    wrong2 = sc
    return correct, wrong1, wrong2


def dumbbell_bench():
    # 正確
    sc = bn_scene("啞鈴臥推動畫：躺在長椅上、雙腳踩地，把啞鈴從胸口中段兩側往上推 2 秒到手肘伸直、停 1 秒、"
                  "慢慢放下 3 秒", 1.5, prog, "db")
    sc.arrow((162, 98), (162, 66), win=W_PUSH)
    sc.arrow((162, 56), (162, 88), win=W_BACK)
    phase_labels(sc, 180, 72, "往上推 2 秒", "慢慢放下 3 秒")
    sc.marker(1, lambda t: (150, 119), "背貼平椅面", 114, 156, anchor="middle", win=[(1.2, DUR + 1)])
    sc.marker(2, lambda t: bn_hand(prog(t), BN_DB_BOT), "慢放不反彈", 180, 104, win=MARK_BOT)
    correct = sc

    # 錯誤①：放下時下背拱起、身體離開椅面（推上去時才慢慢躺平；錯在放下那一步）
    def arch(t):
        if t <= PUSH:
            return BN_ARCH * (1 - ease(t / PUSH))
        if t <= PUSH + HOLD:
            return 0.0
        return BN_ARCH * ease((t - PUSH - HOLD) / 2.2)

    sc = bn_scene("錯誤示範：啞鈴臥推放下時下背拱起、屁股和背離開椅面", 5.4, prog, "db", arch_fn=arch, chest=None,
                  torso="r", under=lambda sc: sc.poly("g", lambda t: [BN_NECK, add(BN_NECK, (BN_TORSO, 0))]))
    sc.text("放下時背拱起", 114, 156, RED, size=14, anchor="middle", win=W_BACK)
    sc.cross()
    top_label(sc, "背離開椅面")
    ghost_caption(sc, "灰色虛線＝正確：背和屁股全程貼平椅面")
    wrong1 = sc

    # 錯誤②：很快放下、碰到胸口就反彈上去（6 秒做 2 下）。落下越來越快、彈起一開始最快，tempo_prog 是頭尾都慢，所以自己寫
    reps, deep = (0.5, 3.5), 0.1

    def bounce(t):
        for s in reps:
            u = t - s
            if 0 <= u < 0.4:
                return 1.0 - (1.0 + deep) * (u / 0.4) ** 2
            if 0.4 <= u < 0.9:
                return -deep + (1.0 + deep) * (1 - (1 - (u - 0.4) / 0.5) ** 2)
        return 1.0

    # 灰色虛線：同一時間用正確的速度做一下（3 秒慢慢放下、2 秒推上去），看得出差多少
    ok = lambda t: 1.0 - tempo_prog(3.0, 0.2, 2.0, start=0.5)(t)

    def ghost(sc):
        hand = lambda t: bn_hand(ok(t), BN_DB_BOT)
        w, h = DB_OUT + 5, DB_HALF + 5
        sc.poly("g", lambda t: [BN_SH, ik(BN_SH, hand(t), BN_UA, BN_FA, +1), hand(t)])
        sc.poly("g", lambda t: [add(hand(t), d) for d in ((-w, -h), (w, -h), (w, h), (-w, h), (-w, -h))])

    sc = bn_scene("錯誤示範：啞鈴臥推很快放下，讓啞鈴撞到胸口反彈再推上去", 0.9, bounce, "db", chest="p", arm="r",
                  dip_fn=lambda t: 7.0 * max(0.0, -bounce(t)) / deep, under=ghost)
    for s in reps:
        sc.ring(RED, lambda t: bn_hand(-deep, BN_DB_BOT), 14, win=[(s + 0.35, s + 0.65)])
        sc.text("0.4 秒摔到胸口", 180, 96, RED, size=14, win=[(s, s + 0.95)])
    sc.cross()
    top_label(sc, "在胸口反彈")
    ghost_caption(sc, "灰色虛線＝正確：用 3 秒慢慢放下，輕碰胸再推")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 槓鈴深蹲（側面，人面向右） ─────────────────────────
BS_ANKLE = (128.0, 172.0)
BS_FOOT = [(121.0, 176.5), (150.0, 176.5)]     # 腳跟、腳尖（全腳掌踩地）
BS_SHIN, BS_THIGH, BS_TORSO = 43.0, 45.0, 48.0
BS_BAR_X = 134.0                               # 槓一直在腳掌中間的正上方
BS_BAR_U, BS_BAR_BACK = 43.0, 6.5              # 槓在上背：沿上身離髖 43、往背後 6.5
BS_UA, BS_FA = 23.0, 22.0                      # 手肘往外張，側面看比臥推的手臂短一點（全程固定）
BS_PLATE = 18.0
BS_DEEP = -1.0                                 # 錯誤①蹲到這裡（0＝該停的深度）


def bs_leg(q):
    """q＝1 站直（膝蓋留一點彎）、0 蹲到大腿接近平行、-1 蹲太深。回傳 (髖, 膝)。"""
    a = lerp(36, 6, q) if q >= 0 else lerp(36, 41, -q)          # 小腿往前斜幾度
    b = lerp(82, 0, q) if q >= 0 else lerp(82, 109, -q)         # 大腿往後倒幾度（90＝水平、超過 90＝髖比膝蓋低）
    a, b = math.radians(a), math.radians(b)
    knee = add(BS_ANKLE, (math.sin(a), -math.cos(a)), BS_SHIN)
    return add(knee, (-math.sin(b), -math.cos(b)), BS_THIGH), knee


def bs_spine(hip, lean, curl, n=24):
    """上身線（總長固定）：lean＝往前傾幾度；curl＝骨盆往下捲、下背彎幾度（下面六成彎成弧形，往背後凸）。"""
    ps = [hip]
    for i in range(n):
        s = (i + 0.5) / n
        a = math.radians(lean + curl * (2 * min(s / 0.6, 1.0) - 1))
        ps.append(add(ps[-1], (math.sin(a), -math.cos(a)), BS_TORSO / n))
    return ps


def bs_on(ps, u, back):
    """上身線上離髖 u、往背後 back 的點。"""
    n = len(ps) - 1
    x = u / BS_TORSO * n
    i = min(int(x), n - 1)
    d = norm((ps[i + 1][0] - ps[i][0], ps[i + 1][1] - ps[i][1]))
    return add(lerp2(ps[i], ps[i + 1], x - i), (d[1], -d[0]), back)


def bs_pose(q, curl=0.0):
    """一個姿勢的所有點；上身傾斜角用二分法找，讓槓剛好在腳掌中間正上方。"""
    hip, knee = bs_leg(q)
    lo, hi = -20.0, 85.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if bs_on(bs_spine(hip, mid, curl), BS_BAR_U, BS_BAR_BACK)[0] < BS_BAR_X:
            lo = mid
        else:
            hi = mid
    sp = bs_spine(hip, lo, curl)
    bar = bs_on(sp, BS_BAR_U, BS_BAR_BACK)
    sh = bs_on(sp, 38.0, -1.0)
    a = math.radians((lo + curl) * 0.55)                          # 頭：脖子比上身直一點，眼睛看前面
    head = add(sp[-1], (math.sin(a), -math.cos(a)), 17.0)
    k = norm((knee[0] - hip[0], knee[1] - hip[1]))
    u = norm((sp[1][0] - hip[0], sp[1][1] - hip[1]))
    v = norm((u[0] - k[0], u[1] - k[1]))
    out = (v[1], -v[0])                                           # 屁股朝外（背後）的方向
    glute = qbez(add(add(hip, u, 13), out, 2), add(hip, out, 13), add(add(hip, k, 15), out, 2))
    return {"hip": hip, "knee": knee, "spine": sp, "bar": bar, "sh": sh, "head": head, "glute": glute,
            "elbow": ik(sh, bar, BS_UA, BS_FA, -1), "lean": lo}


def bs_scene(label, still, pose_fn, thigh="t", glute="t", low_back="p", under=None):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    plate(sc, lambda t: pose_fn(t)["bar"], BS_PLATE)
    if under:
        under(sc)
    sc.dot(BODY, lambda t: pose_fn(t)["head"], 12)
    if glute:
        sc.poly(glute, lambda t: pose_fn(t)["glute"])
    sc.poly("p", lambda t: [pose_fn(t)["knee"], BS_ANKLE])
    sc.poly("p", lambda t: BS_FOOT)
    sc.poly(thigh, lambda t: [pose_fn(t)["hip"], pose_fn(t)["knee"]])
    sc.poly("p", lambda t: pose_fn(t)["spine"][14:])
    sc.poly(low_back, lambda t: pose_fn(t)["spine"][:15])
    sc.poly("p", lambda t: [pose_fn(t)["sh"], pose_fn(t)["elbow"], pose_fn(t)["bar"]])
    sc.dot(METAL, lambda t: pose_fn(t)["bar"], 5)
    return sc


# 正面看（錯誤②）：高度沿用側面算出來的髖、膝、槓、頭，左右位置另外定（大腿往看的人伸，看起來會變短）
BF_C, BF_HIP, BF_FOOT, BF_SH, BF_HAND, BF_PLATE = 134.0, 13.0, 30.0, 21.0, 35.0, 60.0


def barbell_squat():
    pose = lambda t: bs_pose(prog(t))
    # 正確
    sc = bs_scene("槓鈴深蹲動畫：槓放在上背，從大腿接近平行的蹲姿往上站 2 秒、停 1 秒、屁股往後坐慢慢蹲下 3 秒", 0.0, pose)
    sc.arrow((184, 100), (184, 68), win=W_PUSH)
    sc.arrow((184, 58), (184, 90), win=W_BACK)
    phase_labels(sc, 202, 74, "往上站 2 秒", "慢慢蹲下 3 秒")
    sc.marker(1, lambda t: pose(t)["hip"], "腰快彎就停", 62, 164, anchor="middle", win=[(0.0, 0.6), (4.8, DUR + 1)])
    sc.marker(2, lambda t: pose(t)["knee"], "膝蓋對準腳尖", 170, 142, win=[(0.0, 1.0), (4.8, DUR + 1)])
    correct = sc

    # 錯誤①：蹲太深，骨盆往下捲、下背彎成圓的（在最低點多停一下，看得清楚）
    f = tempo_prog(1.7, 0.6, 2.3, start=0.7)
    q1 = lambda t: lerp(BS_DEEP, 1.0, f(t))
    curl = lambda t: 55.0 * max(0.0, -q1(t))
    pose1 = lambda t: bs_pose(q1(t), curl(t))
    ok = bs_pose(0.0)

    sc = bs_scene("錯誤示範：槓鈴深蹲蹲太深，骨盆往下捲、下背跟著彎成圓的", 5.6, pose1, thigh="p", glute=None, low_back="r")
    sc.poly("g", lambda t: [(56, ok["hip"][1]), ok["hip"], ok["knee"]])        # 髖該停的高度＋那時的大腿
    sc.text("腰彎成圓的", 22, 164, RED, size=14, win=[(0.0, 1.1), (4.7, DUR + 1)])
    sc.cross()
    top_label(sc, "蹲太深")
    ghost_caption(sc, "灰色虛線＝該停的深度（骨盆快要往下捲之前）")
    wrong1 = sc

    # 錯誤②：站起來（和蹲下）的中途兩膝往內夾（正面看）
    def knee_in(q):
        """站到四成高時夾得最多，站直後剩一半。"""
        return 20.0 * (ease(q / 0.4) if q < 0.4 else lerp(1.0, 0.5, ease((q - 0.4) / 0.6)))

    y = lambda t, k: pose(t)[k][1]
    sc = Scene("錯誤示範（正面看）：槓鈴深蹲站起來時兩個膝蓋往內夾，沒有對準腳尖", 1.0)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(BF_C - 69, y(t, "bar")), (BF_C + 69, y(t, "bar"))])
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: [(BF_C + s * BF_PLATE, y(t, "bar") - 14), (BF_C + s * BF_PLATE, y(t, "bar") + 14)])
    sc.poly("p", lambda t: [(BF_C, y(t, "sh")), (BF_C, y(t, "hip"))])
    sc.poly("p", lambda t: [(BF_C - BF_SH, y(t, "sh")), (BF_C + BF_SH, y(t, "sh"))])
    sc.poly("p", lambda t: [(BF_C - BF_HIP, y(t, "hip")), (BF_C + BF_HIP, y(t, "hip"))])
    for s in (-1, 1):
        shp = lambda t, s=s: (BF_C + s * BF_SH, y(t, "sh"))
        hnd = lambda t, s=s: (BF_C + s * BF_HAND, y(t, "bar"))
        sc.poly("p", lambda t, a=shp, b=hnd, s=s: [a(t), ik(a(t), b(t), BS_UA, BS_FA, s), b(t)])
    sc.dot(BODY, lambda t: (BF_C, y(t, "head")), 12)
    for s in (-1, 1):
        fx = BF_C + s * BF_FOOT
        hp = lambda t, s=s: (BF_C + s * BF_HIP, y(t, "hip"))
        k_ok = lambda t, fx=fx: (fx, y(t, "knee"))
        k_bad = lambda t, s=s, fx=fx: (fx - s * knee_in(prog(t)), y(t, "knee"))
        sc.poly("g", lambda t, hp=hp, k=k_ok, fx=fx: [hp(t), k(t), (fx, 172)])
        sc.poly("p", lambda t, fx=fx, s=s: [(fx - s * 4, 176.5), (fx + s * 8, 176.5)])
        sc.poly("r", lambda t, hp=hp, k=k_bad, fx=fx: [hp(t), k(t), (fx, 172)])
    sc.text("沒對準腳尖", 190, 140, RED, size=14)
    sc.cross()
    view_label(sc, "正面看")
    top_label(sc, "膝蓋內夾")
    ghost_caption(sc, "灰色虛線＝正確：膝蓋對準腳尖")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"barbell_bench": barbell_bench, "dumbbell_bench": dumbbell_bench, "barbell_squat": barbell_squat}
