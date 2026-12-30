"""手臂補充 3 種（v1.7.0，12-31 做的）：啞鈴彎舉、繩索三頭下壓、握力訓練機。

啞鈴彎舉、繩索下壓：側面、人面向右站著，膝蓋微彎；同一個人的比例（ST_ 開頭的常數）兩種動作共用。
上臂畫在身體前緣（手肘比身體中線往前約 10 px），黃色上臂、灰虛線才不會被身體蓋住。
握力訓練機：手部放大的斜角度圖（看得到四根手指並排），握把和手指一起動，畫法說明寫在 gripper 那段。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, YELLOW, Scene, add, circle_pts, ghost_caption, ik, lerp, lerp2,
                   phase_labels, prog, tempo_prog, top_label, view_label)

WHITE = "#eef0f3"
JOINT = "#5b6470"


# ───────────────────────── 小工具 ─────────────────────────
def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def vdir(deg):
    """畫面方向：0＝右、90＝下、-90＝上。"""
    a = math.radians(deg)
    return (math.cos(a), math.sin(a))


def polar(base, deg, r):
    return add(base, vdir(deg), r)


def rot_about(p, c, deg):
    """p 繞 c 轉 deg 度（正的＝畫面上順時針）。"""
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def arc_arrow(sc, c, r, a0, a1, win):
    """沿圓弧（圓心 c、半徑 r，從 a0 度到 a1 度）的黃色箭頭，箭頭尖在 a1 那頭。"""
    n = 14
    ps = [polar(c, lerp(a0, a1, i / n), r) for i in range(n + 1)]
    sc.poly("a", lambda t, ps=ps: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


def two_reps(push, hold, back, starts):
    """6 秒內做兩下（給「用甩的、放太快」的錯誤示範用）。"""
    fs = [tempo_prog(push, hold, back, s) for s in starts]
    return lambda t: max(f(t) for f in fs)


# ───────────────────────── 站著的人（側面，面向右） ─────────────────────────
ST_HIP = (118.0, 114.0)
ST_NECK = (119.0, 53.0)
ST_HEAD = (122.0, 32.0)
ST_SH = (125.0, 60.0)
ST_ANKLE = (118.0, 177.0)
ST_UA, ST_FA = 32.0, 30.0        # 上臂、前臂
ST_TH, ST_SK = 34.0, 32.0        # 大腿、小腿
ST_KNEE = ik(ST_HIP, ST_ANKLE, ST_TH, ST_SK, -1)      # 膝蓋往前微彎
ST_UA_DEG = 84.0                 # 上臂貼身側、幾乎垂直
ST_ELBOW = polar(ST_SH, ST_UA_DEG, ST_UA)


def st_legs(sc):
    sc.poly("p", lambda t: [ST_HIP, ST_KNEE, ST_ANKLE, add(ST_ANKLE, (13, 1))])


def st_body(lean):
    """上身繞髖往後仰 lean 度：回傳 (脖子, 頭, 肩)。"""
    return tuple(rot_about(p, ST_HIP, -lean) for p in (ST_NECK, ST_HEAD, ST_SH))


# ───────────────────────── 啞鈴彎舉 ─────────────────────────
DC_LOW, DC_TOP = 78.0, -52.0     # 前臂方向：垂下（手肘伸直、微微往前）→ 彎到肩膀前


def dumbbell(sc, hand_fn, deg_fn):
    """啞鈴：握把跟前臂垂直（手腕打直、拳眼朝上的握法，側面才看得出是啞鈴），兩頭各一片。"""
    def at(t, u, v):
        h, d, n = hand_fn(t), vdir(deg_fn(t) + 90), vdir(deg_fn(t))
        return add(add(h, d, u), n, v)
    sc.poly("f", lambda t: [at(t, -12, 0), at(t, 12, 0)])
    for u in (-12, 12):
        sc.poly("m", lambda t, u=u: [at(t, u, -6), at(t, u, 6)])


def dumbbell_curl():
    fore = lambda t: lerp(DC_LOW, DC_TOP, prog(t))
    hand = lambda t: polar(ST_ELBOW, fore(t), ST_FA)

    def base(label, still):
        sc = Scene(label, still)
        sc.poly("f", lambda t: [(25, 182), (300, 182)])
        return sc

    # 正確
    sc = base("啞鈴彎舉動畫：站直、膝蓋微彎，上臂貼住身側不動，把啞鈴往上彎 2 秒到肩膀前、停 1 秒、慢慢放下 3 秒到手肘伸直", 1.3)
    st_legs(sc)
    sc.dot(WHITE, lambda t: ST_HEAD, 12)
    sc.poly("p", lambda t: [ST_HIP, ST_NECK])
    dumbbell(sc, hand, fore)
    sc.poly("t", lambda t: [ST_SH, ST_ELBOW])
    sc.poly("p", lambda t: [ST_ELBOW, hand(t)])
    arc_arrow(sc, ST_ELBOW, 58, 26, -42, W_PUSH)
    arc_arrow(sc, ST_ELBOW, 58, -42, 26, W_BACK)
    phase_labels(sc, 310, 30, "往上彎 2 秒", "慢慢放下 3 秒", anchor="end")
    mk = [(1.2, PUSH + HOLD)]
    sc.marker(1, lambda t: lerp2(ST_HIP, ST_NECK, 0.72), "上身不後仰", 104, 75, anchor="end", win=mk)
    sc.marker(2, lambda t: ST_ELBOW, "手肘貼身側", 146, 136, win=mk)
    correct = sc

    # 錯誤 ①：約 0.5 秒身體往後甩、把啞鈴帶上來（上臂還是貼著上身，跟錯誤②分得出來）
    f1 = two_reps(0.5, 0.6, 1.4, (0.3, 3.3))
    LEAN = 27.0
    lean = lambda t: LEAN * f1(t)
    sh1 = lambda t: st_body(lean(t))[2]
    el1 = lambda t: rot_about(ST_ELBOW, ST_HIP, -lean(t))
    fore1 = lambda t: lerp(DC_LOW, DC_TOP, f1(t)) - lean(t)
    hand1 = lambda t: polar(el1(t), fore1(t), ST_FA)
    sc = base("錯誤示範：啞鈴彎舉時身體往後甩，約 0.5 秒就把啞鈴帶上來", 1.0)
    st_legs(sc)
    sc.poly("g", lambda t: [ST_HIP, ST_NECK])
    sc.poly("g", lambda t: circle_pts(ST_HEAD, 12))
    sc.dot(WHITE, lambda t: st_body(lean(t))[1], 12)
    sc.poly("r", lambda t: [ST_HIP, st_body(lean(t))[0]])
    dumbbell(sc, hand1, fore1)
    sc.poly("p", lambda t: [sh1(t), el1(t), hand1(t)])
    sc.cross()
    top_label(sc, "身體往後甩")
    sc.text("0.5 秒甩上來", 304, 62, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：上身站直不動")
    wrong1 = sc

    # 錯誤 ②：上身直立，往上彎時上臂往前抬、手肘離開身側
    ua2 = lambda t: lerp(ST_UA_DEG, 28.0, prog(t))
    el2 = lambda t: polar(ST_SH, ua2(t), ST_UA)
    fore2 = lambda t: lerp(DC_LOW, -78.0, prog(t))
    hand2 = lambda t: polar(el2(t), fore2(t), ST_FA)
    sc = base("錯誤示範：啞鈴彎舉往上彎時手肘往前移，上臂離開身側", 2.5)
    st_legs(sc)
    sc.dot(WHITE, lambda t: ST_HEAD, 12)
    sc.poly("p", lambda t: [ST_HIP, ST_NECK])
    sc.poly("g", lambda t: [ST_SH, ST_ELBOW])
    sc.poly("g", lambda t: circle_pts(ST_ELBOW, 6, 12))
    dumbbell(sc, hand2, fore2)
    sc.poly("r", lambda t: [ST_SH, el2(t)])
    sc.poly("p", lambda t: [el2(t), hand2(t)])
    sc.cross()
    top_label(sc, "手肘往前移")
    ghost_caption(sc, "灰色虛線＝正確：手肘貼住身側")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 繩索三頭下壓 ─────────────────────────
RP_PULLEY = (170.0, 14.0)
RP_COL = 280.0                    # 立柱
RP_START, RP_END = -4.0, 77.0     # 前臂方向：手肘約 90 度 → 快伸直（手肘約 169 度，不鎖死）
RP_LOCK = 93.0                    # 錯誤①：完全打直還微微過頭（比上臂方向再多 5 度）
RP_ROPE = 26.0                    # 手到繩索頂端（扣環）的距離


def rp_ring(hand):
    """繩索頂端的扣環：纜繩繃緊，所以在手→滑輪的直線上。"""
    d = dist(hand, RP_PULLEY)
    return add(hand, sub(RP_PULLEY, hand), RP_ROPE / d)


def rp_machine(sc, hand_fn):
    """立柱、滑輪、纜繩、兩股繩索和配重片（纜繩拉出多少，上面兩片就升多少）。"""
    l0 = min(dist(rp_ring(hand_fn(t / 10)), RP_PULLEY) for t in range(61))
    rise = lambda t: dist(rp_ring(hand_fn(t)), RP_PULLEY) - l0
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(RP_COL, 182), (RP_COL, 10), (RP_PULLEY[0], 10)])
    sc.poly("m", lambda t: [(RP_COL - 12, 172), (RP_COL + 12, 172)])
    for y in (160, 148):
        sc.poly("m", lambda t, y=y: [(RP_COL - 12, y - rise(t)), (RP_COL + 12, y - rise(t))])
    sc.poly("c", lambda t: [RP_PULLEY, rp_ring(hand_fn(t))])
    sc.dot(JOINT, lambda t: RP_PULLEY, 6)


def rp_rope(sc, hand_fn):
    """兩股繩索：從扣環分開往下，兩隻手各握一股，手下面各一個結（遠的那股往前錯開一點才看得到）。"""
    def strand(t, off):
        h, r = hand_fn(t), rp_ring(hand_fn(t))
        d = dist(h, r)
        u = ((h[0] - r[0]) / d, (h[1] - r[1]) / d)
        n = (u[1], -u[0])                             # 往身體外側（右）錯開
        return r, add(add(h, n, off), u, 11)
    for off in (9, 0):
        sc.poly("c", lambda t, off=off: list(strand(t, off)))
        sc.dot(JOINT, lambda t, off=off: strand(t, off)[1], 4.5)
    sc.dot(JOINT, lambda t: rp_ring(hand_fn(t)), 3.5)


def rp_title(sc, txt):
    """立柱在 x=280：紅叉放立柱右邊，標題放機架裡面（跟滑輪下拉的錯誤示範一樣）。"""
    sc.cross(290, 20, 20)
    sc.text(txt, 272, 36, RED, size=15, anchor="end")


def rope_pushdown():
    def scene(label, still, el_fn, fore_fn, ua_sty, fa_sty, ghost=None):
        hand = lambda t: polar(el_fn(t), fore_fn(t), ST_FA)
        sc = Scene(label, still)
        rp_machine(sc, hand)
        st_legs(sc)
        sc.dot(WHITE, lambda t: ST_HEAD, 12)
        sc.poly("p", lambda t: [ST_HIP, ST_NECK])
        if ghost:
            ghost(sc)
        rp_rope(sc, hand)
        sc.poly(ua_sty, lambda t: [ST_SH, el_fn(t)])
        sc.poly(fa_sty, lambda t: [el_fn(t), hand(t)])
        return sc

    still_el = lambda t: ST_ELBOW

    # 正確
    fore = lambda t: lerp(RP_START, RP_END, prog(t))
    sc = scene("繩索三頭下壓動畫：膝蓋微彎站在高處滑輪前，上臂貼住身側不動，把繩索往下壓 2 秒到手臂快伸直（不鎖死）、"
               "停 1 秒、慢慢放回 3 秒", 1.5, still_el, fore, "t", "p")
    sc.arrow((210, 74), (210, 112), win=W_PUSH)
    sc.arrow((210, 112), (210, 74), win=W_BACK)
    phase_labels(sc, 270, 36, "往下壓 2 秒", "慢慢放回 3 秒", anchor="end")
    mk = [(1.4, PUSH + HOLD)]
    sc.marker(1, lambda t: ST_ELBOW, "伸直不鎖死", 104, 99, anchor="end", win=mk)
    sc.marker(2, lambda t: lerp2(ST_SH, ST_ELBOW, 0.25), "手肘貼身側", 104, 73, anchor="end", win=mk)
    correct = sc

    # 錯誤 ①：約 0.4 秒猛力壓到底，手肘完全打直、微微過頭
    p1 = tempo_prog(0.4, 1.9, 2.7, 0.5)
    fore1 = lambda t: lerp(RP_START, RP_LOCK, p1(t))
    sc = scene("錯誤示範：繩索三頭下壓約 0.4 秒猛力壓到底，手肘完全打直鎖死", 1.5, still_el, fore1, "p", "r")
    sc.ring(RED, lambda t: ST_ELBOW, 11, win=[(0.9, 2.8)])
    rp_title(sc, "猛力打直鎖死")
    sc.text("0.4 秒壓到底", 272, 62, RED, size=14, anchor="end")
    ghost_caption(sc, "正確：慢慢壓到快打直、不鎖死")
    wrong1 = sc

    # 錯誤 ②：放回時上臂跟著往前、往上抬，手肘離開身側
    UP = 26.0
    away = lambda t: 1 - prog(t)
    ua2 = lambda t: lerp(ST_UA_DEG, UP, away(t))
    el2 = lambda t: polar(ST_SH, ua2(t), ST_UA)
    fore2 = lambda t: lerp(RP_END, -56.0, away(t))

    def ghost(sc):
        sc.poly("g", lambda t: [ST_SH, ST_ELBOW, polar(ST_ELBOW, fore(t), ST_FA)])   # 正確的手臂同時做一遍
    sc = scene("錯誤示範：繩索三頭下壓放回時手肘往前往上跑，離開身側", 0.0, el2, fore2, "r", "p", ghost)
    rp_title(sc, "手肘往前跑")
    ghost_caption(sc, "灰色虛線＝正確：手肘固定在身側")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 握力訓練機（手部放大，斜角度） ─────────────────────────
# 手掌朝下，前臂水平放在墊子上。斜斜看過去，手的寬度方向（食指→小指）畫成往右上錯開的 GR_D，
# 所以四根手指、兩支橫握把都看得到。上面那支握把固定、頂住掌根；四根手指勾住下面那支往上捏。
# 手指是三節連桿（近節、中節、末節），長度固定：末節貼著握把繞，中間關節用 ik 反算。
GR_D = (13.0, -9.0)                                   # 往小指方向移一根手指的寬度
GR_MCP = [(144.0, 86.0), (145.0, 84.0), (143.0, 86.0), (139.0, 92.0)]      # 指根（還沒加錯開量）
GR_SEG = [(45.0, 30.0, 21.0), (48.0, 32.0, 22.0), (45.0, 30.0, 21.0), (41.0, 28.0, 18.0)]
GR_FIX = (106.0, 108.0)                               # 固定握把（食指那個平面上的圓心）
GR_PIV = (46.0, 112.0)                                # 槓桿轉軸（在遠側，手的後面）
GR_FAR = (GR_D[0] * 3.9, GR_D[1] * 3.9)               # 食指平面 → 握把遠端（接槓桿）
GR_OPEN = (116.0, 152.0)                              # 會動的握把：張開時的圓心
GR_NEAR = -1.3                                        # 握把近端伸出食指外面多少（幾個 GR_D）
GR_TURN = 14.0                                        # 握到底時槓桿轉幾度
GR_R = 13.2                                           # 握把圓心 → 指節中線（握把半徑＋手指半徑）


def gr_far(p):
    a = add(GR_OPEN, GR_FAR)
    return rot_about(a, GR_PIV, -GR_TURN * p)


def gr_bar(p):
    """會動的握把在食指平面的圓心；p＝0 張開、1 握到底。"""
    return sub(gr_far(p), GR_FAR)


def gr_plate(p):
    """槓桿末端的配重片：跟著槓桿繞轉軸往上。"""
    return rot_about((GR_PIV[0] + 216, GR_PIV[1] + 18), GR_PIV, -GR_TURN * p)


def gr_finger(i, p):
    """第 i 根手指（0＝食指）：回傳 [指根, 近端關節, 遠端關節, 指尖]。"""
    a, b, c = GR_SEG[i]
    m = GR_MCP[i]
    ctr = gr_bar(p)
    dip = polar(ctr, lerp(28.0, 74.0, p), GR_R + 0.6)          # 遠端關節繞到握把下面
    pip = ik(m, dip, a, b, -1)
    # 末節沿著握把下緣的切線往回勾
    back = math.degrees(math.atan2(ctr[1] - dip[1], ctr[0] - dip[0]))
    tip = polar(dip, back - math.degrees(math.asin(GR_R / (GR_R + 0.6))), c)
    off = (GR_D[0] * i, GR_D[1] * i)
    return [add(q, off) for q in (m, pip, dip, tip)]


def gr_thick(sc, sty, fn, off=(0.9, 0.5)):
    """粗一點的線：同一條折線錯開一點畫兩次。"""
    for s in (-1, 1):
        sc.poly(sty, lambda t, s=s: [add(q, off, s) for q in fn(t)])


def gr_bar_line(ctr, k0=GR_NEAR, k1=3.9):
    return [add(ctr, GR_D, k0), add(ctr, GR_D, k1)]


def gr_fill(sc, sty, color, ps):
    """填滿的形狀（手背、前臂，不會動）：圓角外框＋實心。"""
    sc.items.append(("polygon", (color, ps), None))
    sc.poly(sty, lambda t: ps + ps[:1])


def gripper():
    def scene(label, still, p_fn, arm_sty, arm_color, finger_sty, ghost=False):
        sc = Scene(label, still)
        # 機架：墊子的立柱、固定握把的支架
        sc.poly("f", lambda t: [(22, 182), (70, 182)])                       # 特寫，只畫機台的腳，不畫地板
        sc.poly("f", lambda t: [(GR_PIV[0], 182), (GR_PIV[0], 104)])
        sc.poly("f", lambda t: [(GR_PIV[0], 104), GR_FIX])
        # 槓桿和配重片（在手的後面）
        sc.poly("f", lambda t: [GR_PIV, gr_far(p_fn(t)), gr_plate(p_fn(t))])
        sc.dot(JOINT, lambda t: GR_PIV, 6)
        if ghost:
            sc.poly("g", lambda t: circle_pts(gr_plate(1), 18))
        sc.dot(JOINT, lambda t: gr_plate(p_fn(t)), 19)
        sc.dot("#3a414b", lambda t: gr_plate(p_fn(t)), 6)
        # 指尖（在握把的另一側）→ 兩支握把 → 手指其餘兩節
        far = (GR_D[0] * 0.42, GR_D[1] * 0.42)
        for i in (3, 2, 1, 0):
            sc.poly(finger_sty, lambda t, i=i: gr_finger(i, p_fn(t))[2:])
        gr_thick(sc, "m", lambda t: gr_bar_line(gr_bar(p_fn(t))), (0, 3))
        gr_thick(sc, "m", lambda t: gr_bar_line(GR_FIX), (0, 3))
        sc.poly("m", lambda t: [(16, 103), (76, 103)])                       # 前臂墊
        gr_fill(sc, arm_sty, arm_color, [(14, 74), (84, 64), (84, 90), (14, 94)])          # 前臂
        for i in (3, 2, 1, 0):
            if i < 3:                                                        # 手指之間的暗線（分得出四根）
                sc.poly("c", lambda t, i=i: [add(q, far) for q in gr_finger(i, p_fn(t))[:3]])
            gr_thick(sc, finger_sty, lambda t, i=i: gr_finger(i, p_fn(t))[:3])
        gr_fill(sc, "p", WHITE, [(88, 68), (110, 56), (164, 53), (176, 59), (168, 66), (157, 73), (144, 84), (128, 94), (94, 96)])     # 手背
        gr_thick(sc, "p", lambda t: [(94, 96), (114, 109), (134, 107)])                    # 大拇指
        return sc

    # 正確
    sc = scene("握力訓練機動畫（手部放大）：前臂放在墊子上固定，掌根頂住上面的握把，四根手指把下面的握把往上捏 2 秒到底、"
               "停 1 秒、慢慢放開 3 秒", 1.5, prog, "t", YELLOW, "p")
    view_label(sc, "手部放大")
    sc.arrow((74, 168), (74, 142), win=W_PUSH)
    sc.arrow((74, 140), (74, 166), win=W_BACK)
    phase_labels(sc, 310, 30, "慢慢握緊 2 秒", "慢慢放開 3 秒", anchor="end")
    sc.marker(2, lambda t: add(gr_bar(prog(t)), GR_D, GR_NEAR), "握到底", 104, 170, win=[(1.4, PUSH + HOLD)])
    correct = sc

    # 錯誤 ②：只捏一半，約 0.4 秒就放開；6 秒做兩下
    f2 = two_reps(1.2, 0.3, 0.4, (0.0, 3.0))
    p2 = lambda t: 0.45 * f2(t)
    sc = scene("錯誤示範（手部放大）：握力訓練機只捏一半，放開時約 0.4 秒就彈回去", 1.3, p2, "p", WHITE, "r", ghost=True)
    sc.poly("g", lambda t: gr_finger(0, 1))
    view_label(sc, "手部放大")
    sc.cross()
    top_label(sc, "只捏一半、放太快")
    sc.text("0.4 秒就放開", 304, 174, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝應該握到的位置")
    wrong2 = sc
    return correct, None, wrong2


BUILDERS = {"dumbbell_curl": dumbbell_curl, "rope_pushdown": rope_pushdown, "gripper": gripper}
