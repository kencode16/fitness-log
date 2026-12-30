"""臥推、蝴蝶機、肩推的動畫（bench_press、pec_fly、shoulder_press），12-22 畫。

照 samples.py 的畫法；人和機台的位置、比例、面向、黃色（練到的肌肉）沿用 v1.3.0 的靜態圖。
槓桿式機台（臥推、肩推）的握把繞著轉軸走圓弧：轉軸放在「握把起點和終點的垂直平分線」上，
這樣槓桿長度全程固定，握把又剛好跟著手。
"""
import math

from .core import (DUR, GRAY_TEXT, HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp,
                   lerp2, phase_labels, prog, tempo_prog, top_label, view_label)

BODY = "#eef0f3"
JOINT = "#5b6470"


# ───────────────────────── 小工具 ─────────────────────────
def rot(p, c, a):
    """p 繞 c 轉 a 弧度（畫面座標 y 往下，正值＝看起來順時針）。"""
    dx, dy = p[0] - c[0], p[1] - c[1]
    ca, sa = math.cos(a), math.sin(a)
    return (c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca)


def ang(c, p):
    return math.atan2(p[1] - c[1], p[0] - c[0])


def pivot_on_x(a, b, x):
    """在直線 x 上找一點，到 a、b 一樣遠（槓桿轉軸：握把從 a 轉到 b，槓桿長度不變）。"""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    return (x, my - dx * (x - mx) / dy)


def qbez(p0, p1, p2, n=10):
    """二次貝茲曲線（原圖胸肌那條弧線）取點。"""
    out = []
    for i in range(n + 1):
        s = i / n
        out.append(((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
                    (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]))
    return out


def handle(h, half=12.0, dy=-1.0):
    """握把：以手為中心的一小段橫桿（原圖的畫法）。"""
    return [add(h, (-half, dy)), add(h, (half, dy))]


# ───────────────────────── 躺姿臥推（側面，頭在左、臉朝上） ─────────────────────────
BP_SH = (98.0, 117.0)
BP_UA, BP_FA = 36.0, 35.0
BP_TOP = (102.0, 47.0)        # 推到頂：手肘留一點彎（原圖的手）
BP_BOT = (124.0, 97.0)        # 放到底：握把停在胸口上方，前臂直立
BP_PIV = pivot_on_x(BP_TOP, BP_BOT, 36.0)
BP_SWING = ang(BP_PIV, BP_BOT) - ang(BP_PIV, BP_TOP)
BP_KNUCKLE = (60.0, 70.0)     # 槓桿轉折點（放到底時的位置）：讓槓桿從頭的上方繞過去


def bp_hand(p):
    """p＝0 放到底、1 推到頂；p<0＝比該停的位置更低（壓進胸口）。"""
    return rot(BP_BOT, BP_PIV, -p * BP_SWING)


def bp_knuckle(p):
    return rot(BP_KNUCKLE, BP_PIV, -p * BP_SWING)


def bp_elbow(p):
    return ik(BP_SH, bp_hand(p), BP_UA, BP_FA, +1)


def bp_chest(dip=0.0):
    return qbez((112, 113), (127, 100 + dip), (142, 113))


def bp_scene(label, still, p_fn, chest_sty="t", chest_dip=None, arm=("t", "p"), under=None, ua_over=False):
    """arm＝(上臂樣式, 前臂樣式)；None＝不畫手臂。under＝畫在人下面的東西（灰色虛線）。
    ua_over＝上臂畫在上身線和胸肌上面（上臂白色時用，手臂整條連續、和黃色胸肌分得開）。"""
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(74, 132), (74, 182)])
    sc.poly("f", lambda t: [(156, 132), (156, 182)])
    sc.poly("f", lambda t: [BP_PIV, (36, 182)])
    sc.poly("m", lambda t: [(54, 128), (176, 128)])                              # 椅墊
    sc.poly("f", lambda t: [BP_PIV, bp_knuckle(p_fn(t)), bp_hand(p_fn(t))])     # 槓桿
    sc.dot(JOINT, lambda t: BP_PIV, 5)
    sc.poly("m", lambda t: handle(bp_hand(p_fn(t))))                             # 握把
    if under:
        under(sc)
    sc.dot(BODY, lambda t: (66, 110), 13)
    if arm and not ua_over:
        sc.poly(arm[0], lambda t: [BP_SH, bp_elbow(p_fn(t))])     # 上臂先畫，壓在上身線底下
    sc.poly("p", lambda t: [(86, 119), (166, 119)])
    sc.poly("p", lambda t: [(166, 119), (214, 128), (208, 180)])
    if chest_dip is None:
        sc.poly(chest_sty, lambda t: bp_chest())
    else:
        sc.poly(chest_sty, lambda t: bp_chest(chest_dip(t)))
    if arm and ua_over:
        sc.poly(arm[0], lambda t: [BP_SH, bp_elbow(p_fn(t))])
    if arm:
        sc.poly(arm[1], lambda t: [bp_elbow(p_fn(t)), bp_hand(p_fn(t))])
    return sc


# 從頭那端看（錯誤①）：兩手握在同一根橫桿上
BE_SH = {-1: (136.0, 119.0), 1: (184.0, 119.0)}
BE_W_OK, BE_W_BAD = 32.0, 62.0      # 手離身體中線多遠：正確（比肩膀稍寬）、太寬
BE_Y_BOT, BE_Y_TOP = 90.0, 62.0     # 橫桿高度：放到底、推到頂（握太寬時手臂伸不高）
BE_Y_OK_TOP = 50.0                  # 正確握距推到頂時手的高度（虛線）
BE_POST = 92.0                      # 兩側槓桿離中線多遠


def be_bar_y(p):
    return lerp(BE_Y_BOT, BE_Y_TOP, p)


def be_arm(p, w, side, y=None):
    sh = BE_SH[side]
    hand = (160 + side * w, be_bar_y(p) if y is None else y)
    el = ik(sh, hand, BP_UA, BP_FA, side)   # 右手 +1、左手 -1：手肘往外
    return [sh, el, hand]


def bench_press():
    # 正確
    sc = bp_scene("躺姿臥推機動畫：躺在椅墊上、握距比肩膀稍寬，往上推 2 秒到手肘快伸直、停 1 秒、"
                  "慢慢放下 3 秒到胸口上方（不在胸口反彈）", 1.5, prog,
                  arm=("p", "p"), ua_over=True)   # 上臂白色：黃色只留胸肌，放到底時才不會和胸肌疊成一團（12-22 使用者同意）
    sc.arrow((160, 96), (160, 62), win=W_PUSH)
    sc.arrow((160, 52), (160, 86), win=W_BACK)
    phase_labels(sc, 178, 62, "往上推 2 秒", "慢慢放下 3 秒")
    sc.marker(1, lambda t: bp_hand(prog(t)), "握距別太寬", 114, 28, win=[(1.2, PUSH + HOLD)])
    sc.marker(2, lambda t: bp_hand(prog(t)), "慢慢放、不反彈", 170, 104, win=[(0.0, 0.3), (5.2, DUR + 1)])
    correct = sc

    # 錯誤 ①：握把握太寬（從頭那端看）
    sc = Scene("錯誤示範（從頭那端看）：躺姿臥推兩手握得比肩膀寬很多", still=1.5)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 134), (160, 182)])
    for s in (-1, 1):
        x = 160 + s * BE_POST
        sc.poly("f", lambda t, x=x: [(x, BP_PIV[1]), (x, 182)])
        sc.poly("f", lambda t, x=x: [(x, BP_PIV[1]), (x, be_bar_y(prog(t)))])   # 槓桿（從這頭看是直的）
        sc.dot(JOINT, lambda t, x=x: (x, BP_PIV[1]), 5)
    sc.poly("m", lambda t: [(160 - BE_POST, be_bar_y(prog(t))), (160 + BE_POST, be_bar_y(prog(t)))])  # 握把橫桿
    sc.poly("m", lambda t: [(134, 130), (186, 130)])                              # 椅墊
    sc.poly("p", lambda t: [BE_SH[-1], BE_SH[1]])
    sc.dot(BODY, lambda t: (160, 110), 13)
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: be_arm(1.0, BE_W_OK, s, BE_Y_OK_TOP))
    for s in (-1, 1):
        sc.poly("r", lambda t, s=s: be_arm(prog(t), BE_W_BAD, s))
    sc.cross()
    view_label(sc, "從頭那端看")
    top_label(sc, "握把握太寬")
    ghost_caption(sc, "灰色虛線＝正確：握距比肩膀稍寬就好")
    wrong1 = sc

    # 錯誤 ②：很快放下、在胸口反彈（6 秒做 2 下）
    reps = (0.5, 3.5)
    deep = 0.12

    def bounce(t):
        for s in reps:
            u = t - s
            if 0 <= u < 0.4:
                return 1.0 - (1.0 + deep) * (u / 0.4) ** 2               # 越掉越快
            if 0.4 <= u < 0.9:
                return -deep + (1.0 + deep) * (1 - (1 - (u - 0.4) / 0.5) ** 2)   # 撞到胸口彈上去
        return 1.0

    def ghost(sc):
        sc.poly("g", lambda t: handle(bp_hand(0)))
        sc.poly("g", lambda t: [BP_SH, bp_elbow(0), bp_hand(0)])

    sc = bp_scene("錯誤示範：躺姿臥推很快放下、讓握把在胸口反彈就推上去", 0.9, bounce, chest_sty="p",
                  chest_dip=lambda t: 6.0 * max(0.0, -bounce(t)) / deep, arm=("r", "r"), under=ghost)
    for s in reps:
        sc.ring(RED, lambda t: bp_hand(-deep), 13, win=[(s + 0.35, s + 0.65)])
        sc.text("0.4 秒摔到胸口", 176, 90, RED, size=14, win=[(s, s + 0.95)])
    sc.cross()
    top_label(sc, "在胸口反彈")
    ghost_caption(sc, "灰色虛線＝正確：慢慢放到胸口上方再推")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 蝴蝶機（正面；手臂往前轉時往下偏一點，表示朝向看的人） ─────────────────────────
PF_SH = {-1: (136.0, 66.0), 1: (184.0, 66.0)}
PF_UA, PF_FA = 42.0, 40.0
PF_K = 0.75                      # 往前（朝看的人）的距離畫成往下偏多少
PF_PAD = 12.0                    # 擋墊在前臂內側多遠（原圖 94→106）
PF_TH_END = math.degrees(math.acos((136.0 - 148.0) / PF_UA))   # 夾到底：兩邊擋墊在身體前方中間碰到


def pf_arm(th, side, tilt=0.0):
    """th＝上臂往前轉幾度（0＝平舉在兩側）；side -1 左手、+1 右手；tilt＝前臂往內倒幾度。回傳 (肩, 肘, 手)。"""
    sh = PF_SH[side]
    r = math.radians(th)
    el = (sh[0] + side * PF_UA * math.cos(r), sh[1] + PF_K * PF_UA * math.sin(r))
    b = math.radians(tilt)
    hand = (el[0] - side * PF_FA * math.sin(b), el[1] - PF_FA * math.cos(b))
    return sh, el, hand


def pf_pad(th, side):
    _, el, _ = pf_arm(th, side)
    x = el[0] - side * PF_PAD
    return [(x, el[1] - PF_FA - 2), (x, el[1] - 4)]


def pf_scene(label, still, th_fn, chest="t"):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 146), (160, 182)])
    sc.poly("m", lambda t: [(124, 142), (196, 142)])
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: pf_pad(th_fn(t), s))       # 擋墊（跟著前臂；畫在人後面）
    sc.dot(BODY, lambda t: (160, 36), 13)
    sc.poly("p", lambda t: [(160, 56), (160, 130)])
    sc.poly("p", lambda t: [(136, 66), (184, 66)])
    sc.poly("p", lambda t: [(138, 180), (136, 148), (150, 130), (170, 130), (184, 148), (182, 180)])
    if chest:
        sc.poly(chest, lambda t: qbez((139, 77), (146, 91), (155, 86)))
        sc.poly(chest, lambda t: qbez((181, 77), (174, 91), (165, 86)))
    return sc


# 側面看（錯誤①）：坐姿、背靠椅背，人面向右（和肩推原圖同一個坐姿）
PS_HIP = (97.0, 144.0)


def ps_dir(lean):
    phi = math.radians(1.6 + lean)
    return (math.sin(phi), -math.cos(phi))


def ps_pt(lean, k):
    """上身方向上離髖 k 的點（64＝肩關節、72＝脖子、92＝頭中心）。"""
    return add(PS_HIP, ps_dir(lean), k)


# 從上面看（錯誤②）：頭朝上方＝往前；上臂平舉、前臂直立，所以只看得到上臂
PT_Y, PT_SH, PT_UA = 118.0, 32.0, 58.0
PT_OVER = 30.0                                                   # 打開過頭：往後超過身體幾度
PT_TH_END = math.degrees(math.acos((14.0 - PT_SH) / PT_UA))      # 夾到底：兩邊擋墊在身體前方中間碰到


def pt_elbow(th, side):
    """th＝上臂往前幾度（0＝跟身體齊平、負的＝往後超過身體）。"""
    r = math.radians(th)
    return (160 + side * (PT_SH + PT_UA * math.cos(r)), PT_Y - PT_UA * math.sin(r))


def pt_pad(th, side):
    """擋墊：貼在前臂的前側，順著上臂的方向。"""
    r = math.radians(th)
    u, n = (side * math.cos(r), -math.sin(r)), (-side * math.sin(r), -math.cos(r))
    e = add(pt_elbow(th, side), n, 10.0)
    return [add(e, u, -10.0), add(e, u, 6.0)]


def pec_fly():
    th = lambda t: PF_TH_END * prog(t)

    # 正確
    sc = pf_scene("蝴蝶機動畫（正面）：背貼椅背、上臂平舉，用前臂把兩側擋墊往中間夾 2 秒、"
                  "夾到身體前方中間就停 1 秒、慢慢打開 3 秒", 1.2, th)  # 靜態格 1.2 秒：兩手還沒併攏，看得出往中間夾（12-22 主代理改，原 2.2）
    for s in (-1, 1):
        sc.poly("t", lambda t, s=s: list(pf_arm(th(t), s)[:2]))
        sc.poly("p", lambda t, s=s: list(pf_arm(th(t), s)[1:]))
    sc.arrow((62, 114), (100, 114), win=W_PUSH)
    sc.arrow((258, 114), (220, 114), win=W_PUSH)
    sc.arrow((100, 114), (62, 114), win=W_BACK)
    sc.arrow((220, 114), (258, 114), win=W_BACK)
    phase_labels(sc, 20, 142, "往中間夾 2 秒", "慢慢打開 3 秒")
    mark = [(1.2, PUSH + HOLD)]
    sc.marker(1, lambda t: (160, 112), "背貼椅背", 208, 142, win=mark)
    # ② 在打開到底的前後才出現（12-30 改：原本寫「夾到中間就停」，ACE 原文說的是往外打開時不要超過身體）
    sc.marker(2, lambda t: add(pf_arm(th(t), 1)[2], (0, 6)), "別開過頭", 240, 40, win=[(0.0, 0.5), (4.5, DUR + 1)])
    correct = sc

    # 錯誤 ①：推的時候背離開椅背、上身往前傾（側面看）
    LEAN = 20.0
    lean = lambda t: LEAN * prog(t)

    def side_arm(t):
        s = ps_pt(lean(t), 64)
        el = add(s, (lerp(22.0, 42.0, prog(t)), 0))
        return s, el, add(el, (0, -PF_FA))

    def side_pad(t):
        _, el, h = side_arm(t)
        return [(el[0] + 8, h[1] - 2), (el[0] + 8, el[1] - 4)]

    sc = Scene("錯誤示範（側面看）：蝴蝶機推的時候背離開椅背、上身往前傾", still=2.5)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(110, 154), (110, 182)])
    sc.poly("f", lambda t: [(68, 26), (68, 182)])
    sc.poly("f", lambda t: [(68, 26), (100, 26)])
    sc.poly("m", lambda t: [(80, 150), (140, 150)])
    sc.poly("m", lambda t: [(82, 70), (83, 142)])
    sc.poly("f", lambda t: [(100, 26), (side_pad(t)[0][0], 26), side_pad(t)[0]])   # 擋墊的支架
    sc.dot(JOINT, lambda t: (100, 26), 5)
    sc.poly("m", lambda t: side_pad(t))
    sc.poly("g", lambda t: [PS_HIP, ps_pt(0, 72)])
    sc.poly("g", lambda t: circle_pts(ps_pt(0, 92), 13))
    sc.dot(BODY, lambda t: ps_pt(lean(t), 92), 13)
    sc.poly("r", lambda t: [PS_HIP, ps_pt(lean(t), 72)])
    sc.poly("p", lambda t: [PS_HIP, (150, 144), (154, 180)])
    sc.poly("p", lambda t: list(side_arm(t)))
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "身體往前傾")
    ghost_caption(sc, "灰色虛線＝正確：背貼椅背；推不動就減重")
    wrong1 = sc

    # 錯誤 ②：往外打開時手臂超過身體（從上面看，往前＝往上；正面看不出手臂有沒有往後）
    # 12-30 改：原本畫「夾到最後兩手越過中線」，跟 ACE 原文（打開那一步，手不要超過腋下那個面）對不上
    th2 = lambda t: lerp(-PT_OVER, PT_TH_END, tempo_prog(1.8, 0.4, 2.4, start=0.6)(t))   # 打開過頭的樣子多停一下
    sc = Scene("錯誤示範（從上面看）：蝴蝶機往外打開時，手臂往後超過身體", 5.8)
    sc.poly("m", lambda t: [(132, PT_Y + 22), (188, PT_Y + 22)])                  # 椅背
    sc.text("椅背", 160, PT_Y + 46, GRAY_TEXT, size=12, anchor="middle", weight=600)
    sc.text("前面", 160, 46, GRAY_TEXT, size=12, anchor="middle", weight=600)
    sc.poly("g", lambda t: [(36, PT_Y), (284, PT_Y)])                             # 身體的平面
    for s in (-1, 1):
        sc.poly("m", lambda t, s=s: pt_pad(th2(t), s))
    sc.poly("p", lambda t: [(160 - PT_SH, PT_Y), (160 + PT_SH, PT_Y)])
    sc.dot(BODY, lambda t: (160, PT_Y - 2), 14)
    behind = [(0.0, 1.15), (4.35, DUR + 1)]                                       # 手臂在虛線後面的時段
    for s in (-1, 1):
        sc.poly("r", lambda t, s=s: [(160 + s * PT_SH, PT_Y), pt_elbow(th2(t), s)])
        sc.dot(RED, lambda t, s=s: pt_elbow(th2(t), s), 6)                        # 前臂是直立的，從上面看是一個點
        sc.ring(RED, lambda t, s=s: pt_elbow(th2(t), s), 13, win=behind)
    sc.cross()
    view_label(sc, "從上面看")
    top_label(sc, "手臂開過頭")
    ghost_caption(sc, "灰色虛線＝正確：打開到跟身體齊平就停")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 坐姿肩推（側面，人面向右） ─────────────────────────
SP_SH = (100.0, 80.0)
SP_UA, SP_FA = 34.0, 35.0
SP_BOT = (128.0, 64.0)    # 起點：握把在下巴高度、肩膀前上方，前臂直立
SP_TOP = (138.0, 24.0)    # 推到頂：手肘留一點彎
SP_PIV = pivot_on_x(SP_TOP, SP_BOT, 54.0)
SP_SWING = ang(SP_PIV, SP_BOT) - ang(SP_PIV, SP_TOP)


def sp_hand(p):
    return rot(SP_BOT, SP_PIV, -p * SP_SWING)


def sp_elbow(p):
    return ik(SP_SH, sp_hand(p), SP_UA, SP_FA, +1)


def sp_arm_pts(p):
    return [SP_SH, sp_elbow(p), sp_hand(p)]


def sp_scene(label, still, p_fn):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(110, 154), (110, 182)])
    sc.poly("f", lambda t: [SP_PIV, (54, 182)])
    sc.poly("m", lambda t: [(80, 150), (140, 150)])
    sc.poly("m", lambda t: [(82, 70), (83, 142)])
    sc.poly("f", lambda t: [SP_PIV, sp_hand(p_fn(t))])        # 槓桿（在頭的後面）
    sc.dot(JOINT, lambda t: SP_PIV, 5)
    sc.poly("m", lambda t: handle(sp_hand(p_fn(t))))
    sc.dot(BODY, lambda t: (100, 52), 13)
    sc.poly("p", lambda t: [(99, 72), (97, 144)])
    sc.poly("p", lambda t: [(97, 144), (150, 144), (154, 180)])
    return sc


def shoulder_press():
    # 正確
    sc = sp_scene("坐姿肩推動畫：背貼靠墊，把握把從下巴高度往上推 2 秒到手肘快伸直、停 1 秒、慢慢放下 3 秒", 2.7, prog)
    sc.poly("t", lambda t: [SP_SH, sp_elbow(prog(t))])
    sc.poly("p", lambda t: [sp_elbow(prog(t)), sp_hand(prog(t))])
    sc.arrow((166, 84), (166, 50), win=W_PUSH)
    sc.arrow((166, 44), (166, 78), win=W_BACK)
    phase_labels(sc, 182, 40, "往上推 2 秒", "慢慢放下 3 秒")
    sc.marker(1, lambda t: sp_hand(prog(t)), "慢慢放下", 182, 90, win=[(2.5, 4.8)])
    sc.marker(2, lambda t: lerp2(sp_elbow(prog(t)), sp_hand(prog(t)), 0.22), "推到快伸直", 182, 66,
              win=[(1.2, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：推上去、停住，接著 0.4 秒就讓重量掉下來
    def drop(t):
        if t <= PUSH:
            return ease(t / PUSH)
        if t <= PUSH + HOLD:
            return 1.0
        u = t - PUSH - HOLD
        return 1.0 - (u / 0.4) ** 2 if u < 0.4 else 0.0

    sc = sp_scene("錯誤示範：坐姿肩推推上去後讓重量 0.4 秒就掉下來，沒有慢慢放", 3.5, drop)
    sc.poly("g", lambda t: sp_arm_pts(prog(t)))
    sc.poly("r", lambda t: sp_arm_pts(drop(t)))
    sc.text("0.4 秒就掉下來", 176, 74, RED, size=14, win=[(PUSH + HOLD, 4.8)])
    sc.cross()
    top_label(sc, "讓重量掉下來")
    ghost_caption(sc, "灰色虛線＝正確：用 3 秒慢慢放下")
    wrong1 = sc

    # 錯誤 ②：只推到一半
    half = lambda t: 0.5 * prog(t)
    sc = sp_scene("錯誤示範：坐姿肩推只推到一半就放下，手肘一直彎著", 2.5, half)
    sc.poly("g", lambda t: sp_arm_pts(1.0))
    sc.poly("g", lambda t: handle(sp_hand(1.0)))
    sc.poly("r", lambda t: sp_arm_pts(half(t)))
    sc.cross()
    top_label(sc, "只推一半")
    ghost_caption(sc, "灰色虛線＝應該推到的位置（手肘快伸直）")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"bench_press": bench_press, "pec_fly": pec_fly, "shoulder_press": shoulder_press}
