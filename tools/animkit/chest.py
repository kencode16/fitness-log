"""胸推三種的動畫（12-22）：坐姿胸推 chest_press、上斜胸推 incline_press、下斜胸推 decline_press。

都是側面、人面向右；人、椅墊、靠墊的位置和比例、黃色（胸肌和上臂）沿用 v1.3.0 的靜態圖。
握把裝在繞固定軸轉的槓桿上（槓桿長度固定），手的路線是一段圓弧，握把一直跟著手。
- 上斜胸推：原圖的轉軸在右下方，正好和推的方向垂直，照原圖。
- 坐姿胸推、下斜胸推：原圖的槓桿接法在長度固定時推不出那個方向（手會往上或往下跑掉），
  改成從椅背上方的機架垂下來的槓桿，轉軸放在手的路線正上方（胸推）或右上方（下斜）。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik,
                   lerp, phase_labels, prog, tempo_prog, top_label)


# ───────────────────────── 共用小工具 ─────────────────────────
def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def bez(p0, c, p1, n=8):
    """二次貝茲曲線取點（原圖的胸肌弧線是 path Q）。"""
    out = []
    for i in range(n + 1):
        k = i / n
        out.append(((1 - k) ** 2 * p0[0] + 2 * (1 - k) * k * c[0] + k * k * p1[0],
                    (1 - k) ** 2 * p0[1] + 2 * (1 - k) * k * c[1] + k * k * p1[1]))
    return out


def clamp01(x):
    return max(0.0, min(1.0, x))


class Body:
    """坐著的人的上身：從髖 hip 往上到脖子 neck，長度固定。
    座標 (s, f)：s＝沿上身往上的距離，f＝往胸口那側的距離。
    bend＝上背往前圓的角度（弧度），平均彎在 s0～s1 這段，再往上（肩、脖子、頭）整段跟著轉。"""

    def __init__(self, hip, neck, s0, s1):
        self.hip = hip
        self.L = dist(hip, neck)
        self.u = ((neck[0] - hip[0]) / self.L, (neck[1] - hip[1]) / self.L)
        self.n = (-self.u[1], self.u[0])
        self.s0, self.s1 = s0, s1

    def local(self, p):
        dx, dy = p[0] - self.hip[0], p[1] - self.hip[1]
        return (dx * self.u[0] + dy * self.u[1], dx * self.n[0] + dy * self.n[1])

    def pt(self, s, f=0.0, bend=0.0):
        u, n = self.u, self.n
        if abs(bend) < 1e-9 or s <= self.s0:
            along, side, a = s, 0.0, 0.0
        else:
            k = bend / (self.s1 - self.s0)
            a = k * (min(s, self.s1) - self.s0)
            along = self.s0 + math.sin(a) / k
            side = (1 - math.cos(a)) / k
            if s > self.s1:
                along += (s - self.s1) * math.cos(bend)
                side += (s - self.s1) * math.sin(bend)
                a = bend
        nx = n[0] * math.cos(a) - u[0] * math.sin(a)
        ny = n[1] * math.cos(a) - u[1] * math.sin(a)
        return (self.hip[0] + u[0] * along + n[0] * side + nx * f,
                self.hip[1] + u[1] * along + n[1] * side + ny * f)

    def lp(self, sf, bend=0.0):
        return self.pt(sf[0], sf[1], bend)

    def spine(self, s_from, s_to, bend=0.0, step=5.0):
        """上身中線（彎的時候分成好幾小段，長度不變）。"""
        m = max(1, int(math.ceil((s_to - s_from) / step)))
        return [self.pt(lerp(s_from, s_to, i / m), 0.0, bend) for i in range(m + 1)]


class Lever:
    """繞轉軸 P 轉的槓桿：手握在離轉軸 R 的地方；k=0 起點、k=1 推到底（可以超過 1）。
    畫法：轉軸→握把前端是細的槓桿（f），握把（m）從 R-near 到 R+far。"""

    def __init__(self, pivot, S, E, near=14.0, far=6.0):
        self.P = pivot
        self.R = dist(pivot, S)
        self.a0 = math.atan2(S[1] - pivot[1], S[0] - pivot[0])
        self.a1 = math.atan2(E[1] - pivot[1], E[0] - pivot[0])
        self.near, self.far = near, far

    def at(self, k, r):
        a = lerp(self.a0, self.a1, k)
        return (self.P[0] + r * math.cos(a), self.P[1] + r * math.sin(a))

    def hand(self, k):
        return self.at(k, self.R)

    def draw(self, sc, kfn):
        sc.poly("f", lambda t: [self.P, self.at(kfn(t), self.R - self.near)])
        sc.poly("m", lambda t: [self.at(kfn(t), self.R - self.near), self.at(kfn(t), self.R + self.far)])
        sc.dot("#5b6470", lambda t: self.P, 5)

    def k_for_reach(self, shoulder, d):
        """找 k，讓手到肩膀的距離＝d（推到底附近，距離隨 k 變大）。"""
        lo, hi = 0.3, 3.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if dist(self.hand(mid), shoulder) < d:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2


def arc_between(p, q, length, toward, n=6):
    """p→q 之間長度固定（length）的一段圓弧，往 toward 那側凸；p、q 離得夠遠時就是直線。"""
    c = dist(p, q)
    if c >= length - 1e-6:
        return [lerp2_(p, q, i / n) for i in range(n + 1)]
    lo, hi, r = 1e-6, math.pi - 1e-6, c / length
    for _ in range(60):          # 解 sin(x)/x = 弦長/弧長，x＝半個圓心角
        mid = (lo + hi) / 2
        if math.sin(mid) / mid > r:
            lo = mid
        else:
            hi = mid
    x = (lo + hi) / 2
    R = length / (2 * x)
    ux, uy = (q[0] - p[0]) / c, (q[1] - p[1]) / c
    bx, by = -uy, ux
    if bx * toward[0] + by * toward[1] < 0:
        bx, by = -bx, -by
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    cx, cy = mx - bx * R * math.cos(x), my - by * R * math.cos(x)
    out = []
    for i in range(n + 1):
        th = -x + 2 * x * i / n
        out.append((cx + R * (bx * math.cos(th) + ux * math.sin(th)),
                    cy + R * (by * math.cos(th) + uy * math.sin(th))))
    return out


def lerp2_(p, q, s):
    return (lerp(p[0], q[0], s), lerp(p[1], q[1], s))


def pivot_on_bisector(S, E, y):
    """S、E 兩點的垂直平分線上、高度是 y 的點（轉軸放這裡，手才會從 S 走到 E）。"""
    mx, my = (S[0] + E[0]) / 2, (S[1] + E[1]) / 2
    dx, dy = E[0] - S[0], E[1] - S[1]
    # 垂直平分線：(x-mx)*dx + (y-my)*dy = 0
    return (mx - (y - my) * dy / dx, y)


def arm(sc, sh_fn, hand_fn, ua, fa, ua_sty="p", fa_sty="p"):
    elbow = lambda t: ik(sh_fn(t), hand_fn(t), ua, fa, +1)
    sc.poly(ua_sty, lambda t: [sh_fn(t), elbow(t)])
    sc.poly(fa_sty, lambda t: [elbow(t), hand_fn(t)])
    return elbow


def round_w(t):
    """錯誤示範「肩往前圓」：推到後段才開始圓背、頂肩（0～1）。"""
    return ease(clamp01((prog(t) - 0.3) / 0.7))


# ───────────────────────── 坐姿胸推、下斜胸推共用的人和椅子 ─────────────────────────
CD = Body((100.0, 136.0), (103.0, 64.0), s0=30.0, s1=60.0)
CD_SH = CD.local((103.0, 73.0))
CD_HEAD = CD.local((104.0, 44.0))
CD_NECK_S = CD.L
CD_LEGS = [(100, 136), (154, 136), (158, 180)]
CD_FRAME_X, CD_FRAME_Y = 84.0, 16.0
BLADE = (50.0, -6.0)          # 肩胛（上背靠椅背的地方）
ROUND_BEND = math.radians(24)  # 圓背的角度
PROTRACT = 8.0                 # 肩膀往前頂的距離


def cd_seat(sc, lever, kfn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(112, 146), (112, 182)])
    sc.poly("f", lambda t: [(CD_FRAME_X, 60), (CD_FRAME_X, CD_FRAME_Y), (lever.P[0], CD_FRAME_Y)])  # 椅背上方的機架
    sc.poly("m", lambda t: [(82, 142), (146, 142)])     # 椅墊
    sc.poly("m", lambda t: [(83, 62), (84, 136)])       # 椅背
    lever.draw(sc, kfn)


def cd_person(sc, bend_fn=None, torso_sty="p"):
    """畫頭、上身、腿；bend_fn 給的話上背會往前圓（錯誤示範）。"""
    if bend_fn is None:
        sc.dot("#eef0f3", lambda t: CD.lp(CD_HEAD), 13)
        sc.poly(torso_sty, lambda t: [CD.pt(0), CD.pt(CD_NECK_S)])
    else:
        sc.dot("#eef0f3", lambda t: CD.lp(CD_HEAD, bend_fn(t)), 13)
        sc.poly("p", lambda t: CD.spine(0, CD.s0))
    sc.poly("p", lambda t: CD_LEGS)


def cd_round_error(label, lever, ok_k, sh_ok, ua, fa, top, caption, still=2.5):
    """錯誤示範：上背往前圓、肩膀往前頂（坐姿胸推、下斜胸推共用）。"""
    bend = lambda t: ROUND_BEND * round_w(t)
    prot = lambda t: PROTRACT * round_w(t)
    sh_bad = lambda t: CD.pt(CD_SH[0], CD_SH[1] + prot(t), bend(t))
    # 肩膀往前，手跟著再往前推一點：推到底時手到肩的距離跟正確的一樣
    d_end = dist(lever.hand(1.0), sh_ok)
    k_extra = lever.k_for_reach(CD.pt(CD_SH[0], CD_SH[1] + PROTRACT, ROUND_BEND), d_end) - 1.0
    kfn = lambda t: ok_k(t) + k_extra * round_w(t)
    hand = lambda t: lever.hand(kfn(t))

    sc = Scene(label, still=still)
    cd_seat(sc, lever, kfn)
    # 灰色虛線：正確的上身、頭、手臂
    sc.poly("g", lambda t: [CD.pt(0), CD.pt(CD_NECK_S)])
    sc.poly("g", lambda t: circle_pts(CD.lp(CD_HEAD), 13))
    sc.poly("g", lambda t: [sh_ok, ik(sh_ok, lever.hand(ok_k(t)), ua, fa, +1), lever.hand(ok_k(t))])
    cd_person(sc, bend_fn=bend)
    # 紅色：圓起來的上背＋往前頂的肩膀
    sc.poly("r", lambda t: CD.spine(CD.s0, CD_NECK_S, bend(t)) )
    sc.poly("r", lambda t: [CD.pt(CD_SH[0], 0, bend(t)), sh_bad(t)])
    arm(sc, sh_bad, hand, ua, fa)
    sc.cross()
    top_label(sc, top)
    sc.text("離開椅背", 74, 92, RED, size=14, anchor="end", win=[(1.4, PUSH + HOLD + 0.8)])
    ghost_caption(sc, caption)
    return sc


# ───────────────────────── 坐姿胸推（側面，人面向右） ─────────────────────────
CP_UA, CP_FA = 48.0, 47.0
CP_START, CP_END = (122.0, 90.0), (194.0, 88.0)   # 手：胸口前（起點）→ 手肘快伸直（推到底）
CP_LEVER = Lever(pivot_on_bisector(CP_START, CP_END, CD_FRAME_Y), CP_START, CP_END)
CP_PEC = [CD.local(p) for p in bez((107, 86), (121, 94), (107, 106))]


def chest_press():
    sh = CD.lp(CD_SH)
    k = prog
    hand = lambda t: CP_LEVER.hand(k(t))

    # 正確
    sc = Scene("坐姿胸推動畫：背和肩胛貼住椅背，雙手往前推 2 秒到手肘快伸直（不鎖死）、停 1 秒、慢慢收回 3 秒", still=1.8)
    cd_seat(sc, CP_LEVER, k)
    cd_person(sc)
    sc.poly("t", lambda t: [CD.lp(p) for p in CP_PEC])
    elbow = arm(sc, lambda t: sh, hand, CP_UA, CP_FA, ua_sty="t")
    sc.arrow((198, 56), (240, 56), win=W_PUSH)
    sc.arrow((240, 56), (198, 56), win=W_BACK)
    phase_labels(sc, 184, 40, "往前推 2 秒", "慢慢收回 3 秒")
    mark = [(1.6, PUSH + HOLD)]
    sc.marker(1, lambda t: CD.lp(BLADE), "肩貼椅背", 74, 92, anchor="end", win=mark)
    sc.marker(2, elbow, "推到快伸直", 128, 126, win=mark)
    correct = sc

    # 錯誤 ①：推到最後肩膀往前頂、肩胛離開椅背
    wrong1 = cd_round_error("錯誤示範：坐姿胸推推到最後肩膀往前頂、肩胛離開椅背", CP_LEVER, k, sh, CP_UA, CP_FA,
                            "肩膀往前頂", "灰色虛線＝正確：肩胛貼住椅背")

    # 錯誤 ②：只推一半，手肘一直彎著
    HALF = 0.45
    k2 = lambda t: HALF * prog(t)
    sc = Scene("錯誤示範：坐姿胸推只推一半就收回，手肘一直彎著", still=2.5)
    cd_seat(sc, CP_LEVER, k2)
    e_end = ik(sh, CP_END, CP_UA, CP_FA, +1)
    sc.poly("g", lambda t: [sh, e_end, CP_END])
    cd_person(sc)
    arm(sc, lambda t: sh, lambda t: CP_LEVER.hand(k2(t)), CP_UA, CP_FA, ua_sty="r", fa_sty="r")
    sc.cross()
    top_label(sc, "只推一半")
    ghost_caption(sc, "灰色虛線＝應該推到的位置（手肘快伸直）")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 上斜胸推（側面，人面向右，靠墊往後仰） ─────────────────────────
IP = Body((104.0, 137.0), (80.0, 64.0), s0=28.0, s1=58.0)
IP_SH = IP.local((82.0, 72.0))
IP_HEAD = IP.local((72.0, 41.0))
IP_NECK_S = IP.L
IP_FOOT = (160.0, 180.0)
IP_THIGH, IP_SHIN = 52.0, dist((156, 137), IP_FOOT)
IP_UA, IP_FA = dist((82, 72), (122, 58)), dist((122, 58), (152, 26))
IP_PIVOT = (228.0, 140.0)
IP_END = (152.0, 26.0)
IP_R = dist(IP_PIVOT, IP_END)
IP_START = (IP_PIVOT[0] + IP_R * math.cos(math.radians(-152)), IP_PIVOT[1] + IP_R * math.sin(math.radians(-152)))
IP_LEVER = Lever(IP_PIVOT, IP_START, IP_END, near=13.0, far=3.0)
IP_TOP_K = 1.138    # 槓桿最多轉到這裡，握把才不會超出畫面上緣（錯誤①用）
IP_PEC = [IP.local(p) for p in bez((91, 82), (107, 88), (97, 103))]
IP_BLADE = (52.0, -6.0)
IP_CONTACT = 50.0   # 錯誤②：上背還貼著靠墊的地方


def ip_seat(sc, kfn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(122, 148), (122, 182)])
    sc.poly("f", lambda t: [(228, 140), (228, 182)])
    sc.poly("m", lambda t: [(92, 144), (150, 144)])     # 椅墊
    sc.poly("m", lambda t: [(60, 50), (89, 132)])       # 靠墊
    IP_LEVER.draw(sc, kfn)


def ip_knee(hip):
    return ik(hip, IP_FOOT, IP_THIGH, IP_SHIN, -1)


def incline_press():
    sh = IP.lp(IP_SH)
    k = prog
    hand = lambda t: IP_LEVER.hand(k(t))

    # 正確
    sc = Scene("上斜胸推動畫：背貼靠墊、屁股坐穩，雙手往斜上推 2 秒到手肘快伸直、停 1 秒、慢慢收回 3 秒", still=1.8)
    ip_seat(sc, k)
    sc.dot("#eef0f3", lambda t: IP.lp(IP_HEAD), 13)
    sc.poly("p", lambda t: [IP.pt(0), IP.pt(IP_NECK_S)])
    sc.poly("p", lambda t: [IP.hip, ip_knee(IP.hip), IP_FOOT])
    sc.poly("t", lambda t: [IP.lp(p) for p in IP_PEC])
    elbow = arm(sc, lambda t: sh, hand, IP_UA, IP_FA, ua_sty="t")
    sc.arrow((190, 48), (214, 28), win=W_PUSH)
    sc.arrow((214, 28), (190, 48), win=W_BACK)
    phase_labels(sc, 196, 70, "往斜上推 2 秒", "慢慢收回 3 秒")
    mark = [(1.2, PUSH + HOLD)]
    sc.marker(1, lambda t: IP.lp(IP_BLADE), "背貼靠墊", 72, 120, anchor="end", win=mark)
    sc.marker(2, lambda t: (101, 139), "屁股坐穩", 112, 170, anchor="end", win=mark)
    correct = sc

    # 錯誤 ①：上背和肩胛往前圓、離開靠墊
    # 靠墊往後仰，同樣的彎法肩膀會往前跑比較多，所以角度、前頂距離比坐姿胸推小一點
    IB, IPR = math.radians(20), 6.0
    bend = lambda t: IB * round_w(t)
    prot = lambda t: IPR * round_w(t)
    sh_bad = lambda t: IP.pt(IP_SH[0], IP_SH[1] + prot(t), bend(t))
    d_end = dist(IP_LEVER.hand(1.0), sh)
    k_extra = min(IP_LEVER.k_for_reach(IP.pt(IP_SH[0], IP_SH[1] + IPR, IB), d_end), IP_TOP_K) - 1.0
    k1 = lambda t: prog(t) + k_extra * round_w(t)
    sc = Scene("錯誤示範：上斜胸推推的時候上背和肩膀往前圓、離開靠墊", still=2.5)
    ip_seat(sc, k1)
    sc.poly("g", lambda t: [IP.pt(0), IP.pt(IP_NECK_S)])
    sc.poly("g", lambda t: circle_pts(IP.lp(IP_HEAD), 13))
    sc.poly("g", lambda t: [sh, ik(sh, hand(t), IP_UA, IP_FA, +1), hand(t)])
    sc.dot("#eef0f3", lambda t: IP.lp(IP_HEAD, bend(t)), 13)
    sc.poly("p", lambda t: IP.spine(0, IP.s0))
    sc.poly("p", lambda t: [IP.hip, ip_knee(IP.hip), IP_FOOT])
    sc.poly("r", lambda t: IP.spine(IP.s0, IP_NECK_S, bend(t)))
    sc.poly("r", lambda t: [IP.pt(IP_SH[0], 0, bend(t)), sh_bad(t)])
    arm(sc, sh_bad, lambda t: IP_LEVER.hand(k1(t)), IP_UA, IP_FA)
    sc.cross()
    top_label(sc, "肩往前圓")
    sc.text("離開靠墊", 63, 93, RED, size=14, anchor="end", win=[(1.4, PUSH + HOLD + 0.8)])
    ghost_caption(sc, "灰色虛線＝正確：上背和肩胛貼住靠墊")
    wrong1 = sc

    # 錯誤 ②：屁股離開椅子、下背拱起
    # 上背還貼著靠墊（contact），屁股以那裡為中心往前上方轉、離開椅墊，下背微微往前拱
    TURN, SHRINK = math.radians(15), 0.06
    w2 = lambda t: prog(t)
    contact = IP.pt(IP_CONTACT)

    def hip2(t):
        a, k = -TURN * w2(t), 1 - SHRINK * w2(t)
        vx, vy = IP.hip[0] - contact[0], IP.hip[1] - contact[1]
        return (contact[0] + k * (vx * math.cos(a) - vy * math.sin(a)),
                contact[1] + k * (vx * math.sin(a) + vy * math.cos(a)))
    low_back = lambda t: arc_between(hip2(t), contact, IP_CONTACT, IP.n)   # 下背長度不變，拱成往前凸的弧
    sc = Scene("錯誤示範：上斜胸推推的時候屁股離開椅子、下背拱起", still=2.5)
    ip_seat(sc, k)
    sc.poly("g", lambda t: [IP.pt(0), IP.pt(IP_NECK_S)])
    sc.poly("g", lambda t: [IP.hip, ip_knee(IP.hip)])
    sc.dot("#eef0f3", lambda t: IP.lp(IP_HEAD), 13)
    sc.poly("p", lambda t: IP.spine(IP_CONTACT, IP_NECK_S))
    sc.poly("p", lambda t: [hip2(t), ip_knee(hip2(t)), IP_FOOT])
    sc.poly("r", low_back)
    arm(sc, lambda t: sh, hand, IP_UA, IP_FA)
    sc.cross()
    top_label(sc, "下背拱起")
    sc.text("屁股離開椅子", 112, 170, RED, size=14, anchor="end", win=[(0.8, PUSH + HOLD + 1.6)])
    ghost_caption(sc, "灰色虛線＝正確：屁股坐穩、背貼靠墊")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 下斜胸推（側面，人面向右） ─────────────────────────
DP_UA, DP_FA = dist((103, 73), (140, 93)), dist((140, 93), (177, 114))
DP_START = (122.0, 90.0)
_DP_SH = CD.lp(CD_SH)
DP_END = add(_DP_SH, (math.cos(math.radians(31)), math.sin(math.radians(31))), 0.97 * (DP_UA + DP_FA))
DP_LEVER = Lever(pivot_on_bisector(DP_START, DP_END, CD_FRAME_Y), DP_START, DP_END)
DP_PEC = [CD.local(p) for p in bez((107, 86), (121, 95), (107, 106))]


def decline_press():
    sh = CD.lp(CD_SH)
    k = prog
    hand = lambda t: DP_LEVER.hand(k(t))

    # 正確
    sc = Scene("下斜胸推動畫：背貼椅背，雙手往斜下慢慢推 2 秒到手肘快伸直、停 1 秒、慢慢收回 3 秒", still=1.8)
    cd_seat(sc, DP_LEVER, k)
    cd_person(sc)
    sc.poly("t", lambda t: [CD.lp(p) for p in DP_PEC])
    arm(sc, lambda t: sh, hand, DP_UA, DP_FA, ua_sty="t")
    sc.arrow((210, 60), (244, 78), win=W_PUSH)
    sc.arrow((244, 78), (210, 60), win=W_BACK)
    phase_labels(sc, 206, 44, "往斜下推 2 秒", "慢慢收回 3 秒")
    sc.marker(1, lambda t: CD.lp(BLADE), "背貼椅背", 74, 92, anchor="end", win=[(1.2, PUSH + HOLD)])
    sc.marker(2, hand, "慢慢推", 166, 144, win=[(0.2, PUSH)])
    correct = sc

    # 錯誤 ①：上背彎、肩膀往前圓
    wrong1 = cd_round_error("錯誤示範：下斜胸推推的時候上背彎、肩膀往前圓", DP_LEVER, k, sh, DP_UA, DP_FA,
                            "肩往前圓", "灰色虛線＝正確：背貼椅背、肩膀不往前")

    # 錯誤 ②：用衝的推：約 0.4 秒衝出去、手臂打到全直，再約 0.5 秒很快收回（做兩下）
    K_LOCK = DP_LEVER.k_for_reach(sh, DP_UA + DP_FA - 0.4)
    reps = [(0.5, 0.4, 0.3, 0.5), (3.3, 0.4, 0.3, 0.5)]   # (開始, 推, 停, 收)
    tps = [tempo_prog(p, h, b, s) for s, p, h, b in reps]
    k2 = lambda t: K_LOCK * max(f(t) for f in tps)
    sc = Scene("錯誤示範：下斜胸推用衝的，約 0.4 秒就衝出去、手臂打到全直，再很快收回", still=1.0)
    cd_seat(sc, DP_LEVER, k2)
    route = [DP_LEVER.hand(i / 12) for i in range(13)]
    sc.poly("g", lambda t: route)
    cd_person(sc)
    arm(sc, lambda t: sh, lambda t: DP_LEVER.hand(k2(t)), DP_UA, DP_FA, ua_sty="r", fa_sty="r")
    sc.cross()
    top_label(sc, "用衝的推")
    push_win = [(s, s + p + h) for s, p, h, b in reps]
    back_win = [(s + p + h, s + p + h + b + 0.9) for s, p, h, b in reps]
    sc.text("0.4 秒衝出去", 206, 80, RED, size=14, win=push_win)
    sc.text("0.5 秒就收回", 206, 80, RED, size=14, win=back_win)
    ghost_caption(sc, "灰色虛線＝正確路線：慢慢推、照原路收回")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"chest_press": chest_press, "incline_press": incline_press, "decline_press": decline_press}
