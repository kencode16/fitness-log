"""站在地上做的三台掛片式機器的動畫：站地式轉體（combo_twist）、站地式推舉（jammer）、站地式深蹲高拉（high_pull）。

三台都是人站著、手握槓桿臂的把手，槓桿臂另一端繞固定轉軸轉、上面掛槓片。
- combo_twist：從上面看。身體、手臂、槓桿臂用同一組 3D 座標算，再投影成俯視；錯誤②是往旁邊歪，
  俯視看不出來，用同一組座標投影成正面。
- jammer：側面，人面向右，手肘、膝蓋用 ik() 反算。
- high_pull：側面，人面向右；手肘是往身體兩側（朝看的人）打開，所以手臂用 3D 算再投影，另外附「正面看」小圖；
  錯誤①（手肘抬太高）側面看不出來，改畫正面。
透視縮短：俯視的腿、正面的腿和上身、側面打開的手臂，畫面上的長度會變，3D 裡的實際長度固定。
"""
import math

from .core import (DUR, GRAY_TEXT, HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik,
                   lerp, lerp2, phase_labels, prog, tempo_prog, top_label, view_label)

MACHINE = "#5b6470"
SKIN = "#eef0f3"

# 三種動作共用的人體尺寸
SHIN, THIGH, TORSO = 37.0, 39.0, 48.0
UA, FA = 30.0, 28.0
HEAD_R, HEAD_OFF = 12.0, 21.0      # 頭半徑、頭中心到肩膀


# ───────────────────────── 小工具 ─────────────────────────
def up_dir(lean):
    """上身方向：lean＝往前（畫面右邊）傾幾度，0＝直立。"""
    a = math.radians(lean)
    return (math.sin(a), -math.cos(a))


def stage(t, a0, a1, b0, b1):
    """分段進度：用力時 a0→a1 秒做完，放回時 b0→b1 秒回到起點（讓腿和手不同步）。"""
    if t <= PUSH + HOLD:
        return ease((t - a0) / (a1 - a0))
    return 1.0 - ease((t - b0) / (b1 - b0))


def bezier(p0, p1, p2, n=10):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]) for s in (i / n for i in range(n + 1))]


def unit(v):
    d = math.sqrt(sum(c * c for c in v))
    return tuple(c / d for c in v)


def glute_arc(shoulder, hip, knee):
    """臀部的弧線（側面、人面向右）：從下背繞過髖後面到大腿上段。"""
    u = unit((shoulder[0] - hip[0], shoulder[1] - hip[1]))
    w = unit((knee[0] - hip[0], knee[1] - hip[1]))
    fu, fw = (-u[1], u[0]), (w[1], -w[0])                 # 上身、大腿各自的前方
    back = unit((-(fu[0] + fw[0]), -(fu[1] + fw[1])))
    return bezier(add(add(hip, u, 13), fu, -2), add(hip, back, 16), add(add(hip, w, 15), fw, -2))


def ik3(base, tip, a, b, pole):
    """3D 兩節連桿：關節往 pole 那個方向彎。座標都是三個數字。"""
    v = tuple(q - p for p, q in zip(base, tip))
    d = math.sqrt(sum(c * c for c in v))
    d = max(min(d, a + b - 1e-6), abs(a - b) + 1e-6)
    n = unit(v)
    along = (a * a + d * d - b * b) / (2 * d)
    h = math.sqrt(max(0.0, a * a - along * along))
    k = sum(p * c for p, c in zip(pole, n))
    side = unit(tuple(p - k * c for p, c in zip(pole, n)))
    return tuple(p + c * along + s * h for p, c, s in zip(base, n, side))


def circle_hits(c1, r1, c2, r2):
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dy)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    mx, my = c1[0] + a * dx / d, c1[1] + a * dy / d
    return (mx + h * dy / d, my - h * dx / d), (mx - h * dy / d, my + h * dx / d)


def circle_through(p, q, k):
    """通過 p、q 兩點、圓心在 p→q 左前方（畫面右邊）、離中點 k 的圓：回傳 (圓心, 半徑)。"""
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy)
    c = (mx - dy / d * k, my + dx / d * k)
    return c, math.dist(c, p)


def floor(sc):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])


def foot(ankle):
    return [add(ankle, (-4, 2.5)), add(ankle, (18, 2.5))]


def lever(sc, pivot, hand_fn, plate_at, r=13.0):
    """側面看的槓桿臂：轉軸立在地上的機架上，臂從轉軸到把手，中間掛一片槓片。"""
    sc.poly("f", lambda t: [pivot, (pivot[0], 182)])
    sc.poly("m", lambda t: [pivot, hand_fn(t)])
    sc.poly("m", lambda t: circle_pts(lerp2(pivot, hand_fn(t), plate_at), r))
    sc.dot(MACHINE, lambda t: pivot, 7)


# ───────────────────────── 站地式推舉（側面，人面向右） ─────────────────────────
JM_ANKLE = (100.0, 175.0)
JM_HIP0, JM_HIP1 = (80.0, 119.0), (104.0, 100.6)     # 髖：微蹲、站直
JM_LEAN0, JM_LEAN1 = 28.0, 8.0                       # 上身前傾：微蹲、站直（往前上方推，身體略往前）
JM_HAND0 = (121.0, 80.0)                             # 起點：把手在胸前、下巴下方


def jm_shoulder(hip, lean):
    return add(hip, up_dir(lean), TORSO)


JM_SH1 = jm_shoulder(JM_HIP1, JM_LEAN1)
JM_HAND1 = add(JM_SH1, (math.cos(math.radians(42)), -math.sin(math.radians(42))), 57.0)   # 推直：往前上方 42 度
JM_PIVOT, JM_R = circle_through(JM_HAND0, JM_HAND1, 170.0)      # 轉軸在人前方、約髖的高度


def jm_on_lever(phi):
    a = math.radians(phi)
    return (JM_PIVOT[0] - JM_R * math.cos(a), JM_PIVOT[1] - JM_R * math.sin(a))


def jm_phi(p):
    return math.degrees(math.atan2(JM_PIVOT[1] - p[1], JM_PIVOT[0] - p[0]))


JM_PHI0, JM_PHI1 = jm_phi(JM_HAND0), jm_phi(JM_HAND1)
JM_PHIM = math.degrees(math.asin((JM_PIVOT[1] - 60.0) / JM_R))   # 站直了、手還在胸前（還沒推）


def jm_leg(t):
    return stage(t, 0.0, 1.25, 3.9, DUR)


def jm_arm(t):
    return stage(t, 0.75, PUSH, 3.0, 5.0)


def jm_hip(s):
    return lerp2(JM_HIP0, JM_HIP1, s)


def jm_knee(hip):
    return ik(hip, JM_ANKLE, THIGH, SHIN, -1)


def jm_elbow(sh, hand):
    return ik(sh, hand, UA, FA, +1)


def jm_head(sh, lean):
    return add(sh, up_dir(lean), HEAD_OFF)


def jammer():
    hip = lambda t: jm_hip(jm_leg(t))
    lean = lambda t: lerp(JM_LEAN0, JM_LEAN1, jm_leg(t))
    sh = lambda t: jm_shoulder(hip(t), lean(t))
    hand = lambda t: jm_on_lever(lerp(lerp(JM_PHI0, JM_PHIM, jm_leg(t)), JM_PHI1, jm_arm(t)))
    head = lambda t: jm_head(sh(t), lean(t) * 0.8)

    # 正確：腿先站起來，手再接著推直
    sc = Scene("站地式推舉動畫（側面）：微蹲、把手在胸前，腿先蹬地站起來、手接著往前上方推直 2 秒，停 1 秒，"
               "慢慢放回胸前 3 秒", 2.5)
    floor(sc)
    lever(sc, JM_PIVOT, hand, 0.42)
    sc.dot(SKIN, head, HEAD_R)
    sc.poly("p", lambda t: [hip(t), sh(t)])
    sc.poly("p", lambda t: [jm_knee(hip(t)), JM_ANKLE])
    sc.poly("p", lambda t: foot(JM_ANKLE))
    sc.poly("t", lambda t: glute_arc(sh(t), hip(t), jm_knee(hip(t))))
    sc.poly("t", lambda t: [hip(t), jm_knee(hip(t))])
    sc.poly("p", lambda t: [jm_elbow(sh(t), hand(t)), hand(t)])
    sc.poly("t", lambda t: [sh(t), jm_elbow(sh(t), hand(t))])
    sc.arrow((264, 72), (281, 52), win=W_PUSH)
    sc.arrow((287, 45), (270, 65), win=W_BACK)
    phase_labels(sc, 190, 28, "往前上推 2 秒", "慢慢放回 3 秒")
    sc.marker(1, lambda t: lerp2(hip(t), sh(t), 0.36), "背打直", 74, 76, anchor="end", win=[(1.0, PUSH + HOLD)])
    sc.marker(2, lambda t: jm_knee(hip(t)), "腿先站起來", 80, 150, anchor="end", win=[(0.2, PUSH)])
    correct = sc

    # 錯誤①：往上推時下背往後凹、肚子往前挺
    BEND = 96.0

    def spine(t, n=14):
        """背：從髖開始、總長固定；起點往前挺，下半段一路往後彎，上半段直。"""
        b = BEND * prog(t)
        a = lean(t) + 0.42 * b
        p, out = hip(t), [hip(t)]
        for i in range(n):
            f = min(1.0, (i + 0.5) / (0.66 * n))
            p = add(p, up_dir(a - b * f), TORSO / n)
            out.append(p)
        return out

    up_lean = lambda t: lean(t) - 0.58 * BEND * prog(t)
    sh1 = lambda t: spine(t)[-1]
    # 上身往後倒，手搆不到正確的最高點：停在手臂剛好伸直、還在槓桿臂圓弧上的位置
    end1 = jm_phi(min(circle_hits(sh1(PUSH), 57.0, JM_PIVOT, JM_R), key=lambda p: p[1]))
    phi1 = lambda t: lerp(lerp(JM_PHI0, JM_PHIM - 5.0, jm_leg(t)), end1, jm_arm(t))
    hand1 = lambda t: jm_on_lever(phi1(t))
    sc = Scene("錯誤示範（側面）：站地式推舉往上推時拱背，下背往後凹、肚子往前挺", 2.5)
    floor(sc)
    lever(sc, JM_PIVOT, hand1, 0.42)
    off = [(0.7, 4.9)]                           # 虛線和人疊在一起的時候不畫，邊緣才不會毛毛的
    sc.poly("g", lambda t: circle_pts(head(t), HEAD_R), win=off)
    sc.dot(SKIN, lambda t: jm_head(sh1(t), up_lean(t) * 0.9), HEAD_R)
    sc.poly("p", lambda t: [hip(t), jm_knee(hip(t)), JM_ANKLE])
    sc.poly("p", lambda t: foot(JM_ANKLE))
    sc.poly("r", lambda t: spine(t))
    sc.poly("g", lambda t: [hip(t), sh(t)], win=off)          # 打直的背畫在紅線上面，才看得到差多少
    sc.poly("p", lambda t: [sh1(t), jm_elbow(sh1(t), hand1(t)), hand1(t)])
    sc.cross()
    top_label(sc, "推時拱背")
    ghost_caption(sc, "灰色虛線＝正確：核心繃緊、背打直")
    wrong1 = sc

    # 錯誤②：腿全程停在微蹲，只有手推
    sh2 = jm_shoulder(JM_HIP0, JM_LEAN0)
    k2 = jm_knee(JM_HIP0)
    top2 = circle_hits(sh2, 57.0, JM_PIVOT, JM_R)
    phi2 = jm_phi(min(top2, key=lambda p: p[1]))
    hand2 = lambda t: jm_on_lever(lerp(JM_PHI0, phi2, prog(t)))
    sc = Scene("錯誤示範（側面）：站地式推舉腿全程停在微蹲、沒有站起來，只用手把把手往上推", 2.5)
    floor(sc)
    lever(sc, JM_PIVOT, hand2, 0.42)
    sc.poly("g", lambda t: [JM_ANKLE, jm_knee(JM_HIP1), JM_HIP1, JM_SH1])
    sc.poly("g", lambda t: circle_pts(jm_head(JM_SH1, JM_LEAN1 * 0.8), HEAD_R))
    sc.dot(SKIN, lambda t: jm_head(sh2, JM_LEAN0 * 0.8), HEAD_R)
    sc.poly("p", lambda t: [sh2, JM_HIP0, k2, JM_ANKLE])
    sc.poly("p", lambda t: foot(JM_ANKLE))
    sc.poly("r", lambda t: [sh2, jm_elbow(sh2, hand2(t)), hand2(t)])
    sc.cross()
    top_label(sc, "只用手推")
    sc.text("腿都沒動", 66, 150, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：腿和髖先站起來")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 站地式深蹲高拉（側面，人面向右） ─────────────────────────
# 3D 座標：(x 往前, y 往下, z 往身體外側)。側面看＝(x, y)；正面看＝(z, y)。
HP_ANKLE = (112.0, 175.0)
HP_HIP0, HP_HIP1 = (86.0, 120.0), (111.0, 100.5)
HP_LEAN0, HP_LEAN1 = 47.0, 0.0
HP_ZS, HP_ZH = 18.0, 11.0                    # 肩、手離身體中線
HP_ZHIP, HP_ZFOOT = 9.0, 14.0
HP_REACH0, HP_REACH1 = 57.4, 30.0            # 肩到手的 3D 距離：手臂伸直、拉到胸口
HP_HAND0, HP_HAND1 = (142.0, 141.5), (130.0, 74.0)
HP_PIVOT, HP_R = circle_through(HP_HAND0, HP_HAND1, 158.0)


def hp_leg(t):
    return stage(t, 0.0, 1.3, 4.1, DUR)


def hp_arm(t):
    return stage(t, 0.95, PUSH, 3.0, 4.7)


def hp_shoulder(hip, lean):
    return add(hip, up_dir(lean), TORSO)


def hp_hand(sh, reach):
    """手在槓桿臂的圓弧上、離肩膀 reach（3D），取下面那個交點。"""
    flat = math.sqrt(reach ** 2 - (HP_ZS - HP_ZH) ** 2)
    return max(circle_hits(sh, flat, HP_PIVOT, HP_R), key=lambda p: p[1])


def hp_elbow(sh, hand):
    """手肘往身體兩側打開（3D），回傳 (x, y, z)。"""
    return ik3((*sh, HP_ZS), (*hand, HP_ZH), UA, FA, (0.15, -0.55, 1.0))


def hp_knee(hip):
    return ik(hip, HP_ANKLE, THIGH, SHIN, -1)


def hp_head(sh, lean):
    return add(sh, up_dir(lean * 0.6), HEAD_OFF)


def high_pull():
    hip = lambda t: lerp2(HP_HIP0, HP_HIP1, hp_leg(t))
    lean = lambda t: lerp(HP_LEAN0, HP_LEAN1, hp_leg(t))
    sh = lambda t: hp_shoulder(hip(t), lean(t))
    hand = lambda t: hp_hand(sh(t), lerp(HP_REACH0, HP_REACH1, hp_arm(t)))
    elbow = lambda t: hp_elbow(sh(t), hand(t))
    head = lambda t: hp_head(sh(t), lean(t))

    # 正確（側面）
    sc = Scene("站地式深蹲高拉動畫（側面，左上小圖是正面）：微蹲、背打直、手臂伸直握把手，蹬地站起來、順勢把握把貼著身體"
               "拉到胸口高度 2 秒，停 1 秒，慢慢放回 3 秒", 2.5)
    floor(sc)
    lever(sc, HP_PIVOT, hand, 0.42)
    sc.dot(SKIN, head, HEAD_R)
    sc.poly("p", lambda t: [hip(t), sh(t)])
    sc.poly("p", lambda t: [hp_knee(hip(t)), HP_ANKLE])
    sc.poly("p", lambda t: foot(HP_ANKLE))
    sc.poly("t", lambda t: glute_arc(sh(t), hip(t), hp_knee(hip(t))))
    sc.poly("t", lambda t: [hip(t), hp_knee(hip(t))])
    sc.poly("p", lambda t: [sh(t), elbow(t)[:2], hand(t)])
    sc.poly("t", lambda t: [lerp2(hip(t), sh(t), 0.62), sh(t), add(sh(t), up_dir(lean(t) * 0.6), 7)])   # 斜方肌
    hp_inset(sc, sh, hand, elbow)
    sc.arrow((238, 168), (238, 142), win=W_PUSH)
    sc.arrow((238, 134), (238, 160), win=W_BACK)
    phase_labels(sc, 176, 30, "蹬地往上拉 2 秒", "慢慢放回 3 秒")
    sc.marker(1, hand, "拉到胸口高", 152, 53, win=[(1.6, PUSH + HOLD)])
    sc.marker(2, lambda t: hp_knee(hip(t)), "腿先出力", 150, 162, win=[(0.2, PUSH)])
    correct = sc

    wrong1 = hp_wrong_elbow(hip, lean, sh, hand, elbow)

    # 錯誤②：腿站直不動、只有手臂拉
    sh2 = hp_shoulder(HP_HIP1, HP_LEAN1)
    hand2 = lambda t: hp_hand(sh2, lerp(HP_REACH0, HP_REACH1, prog(t)))
    sh0 = hp_shoulder(HP_HIP0, HP_LEAN0)
    sc = Scene("錯誤示範（側面）：站地式深蹲高拉腿一直站直沒出力，只用手臂把握把拉上來", 0.8)
    floor(sc)
    lever(sc, HP_PIVOT, hand2, 0.42)
    sc.poly("g", lambda t: [sh0, HP_HIP0, hp_knee(HP_HIP0), HP_ANKLE])
    sc.poly("g", lambda t: circle_pts(hp_head(sh0, HP_LEAN0), HEAD_R), win=[(0.0, 1.0), (4.6, DUR + 1)])  # 手拉高後會疊到，先收起來
    sc.dot(SKIN, lambda t: hp_head(sh2, HP_LEAN1), HEAD_R)
    sc.poly("p", lambda t: [sh2, HP_HIP1, hp_knee(HP_HIP1), HP_ANKLE])
    sc.poly("p", lambda t: foot(HP_ANKLE))
    sc.poly("r", lambda t: [sh2, hp_elbow(sh2, hand2(t))[:2], hand2(t)])
    sc.cross()
    top_label(sc, "只用手臂拉")
    sc.text("腿都沒動", 84, 156, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：從微蹲開始，用腿站起來")
    wrong2 = sc
    return correct, wrong1, wrong2


# 左上「正面看」小圖：只畫頭、肩、手臂，看手肘往兩側打開（跟主圖同一組 3D 座標，縮成 0.66 倍）
HPI_BOX = (6.0, 8.0, 86.0, 94.0)
HPI_C, HPI_K = (46.0, 54.0), 0.66


def hp_inset(sc, sh, hand, elbow):
    x0, y0, x1, y1 = HPI_BOX
    sc.poly("c", lambda t: [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
    sc.text("正面看", x0 + 6, y0 + 15, GRAY_TEXT, size=12, weight=600)

    def at(z, y, t, s):
        return (HPI_C[0] + s * z * HPI_K, HPI_C[1] + (y - sh(t)[1]) * HPI_K)

    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [at(HP_ZS, sh(t)[1], t, s), at(elbow(t)[2], elbow(t)[1], t, s),
                                     at(HP_ZH, hand(t)[1], t, s)])
    sc.poly("t", lambda t: [at(HP_ZS, sh(t)[1], t, -1), at(HP_ZS, sh(t)[1], t, 1)])
    sc.dot(SKIN, lambda t: (HPI_C[0], HPI_C[1] - 14), 8)


HPF_C = 160.0
HPF_POST = 35.0                       # 正面看：左右槓桿臂離中線（臂往前伸，正面看只剩上下的長度）


def hp_wrong_elbow(hip, lean, sh, hand, elbow):
    """錯誤①（正面看）：握把拉到下巴、手肘抬得比肩膀高很多。身體跟正確動畫同一組 3D 座標。"""
    lift = lambda t: 28.0 * hp_arm(t)                       # 握把比正確位置多拉高到下巴
    hand1 = lambda t: (hand(t)[0], hand(t)[1] - lift(t))

    def elbow1(t):
        # 手肘的方向從「往外」慢慢變成「往外又往上」
        s = hp_arm(t)
        return ik3((*sh(t), HP_ZS), (*hand1(t), HP_ZH), UA, FA, (0.1, lerp(-0.3, -0.62, s), 1.0))

    front = lambda z, y, s: (HPF_C + s * z, y)
    sc = Scene("錯誤示範（正面）：站地式深蹲高拉把握把拉到下巴，手肘抬得比肩膀高很多、夾到肩膀", 2.5)
    floor(sc)
    for s in (-1, 1):
        px = HPF_C + s * HPF_POST
        sc.poly("f", lambda t, px=px: [(px, 182), (px, HP_PIVOT[1])])
        sc.poly("m", lambda t, px=px: [(px, HP_PIVOT[1]), (px, hand1(t)[1])])
        sc.dot(MACHINE, lambda t, px=px: (px, HP_PIVOT[1]), 7)

    def knee(t, s):
        h = hip(t)
        k = ik3((*h, HP_ZHIP), (*HP_ANKLE, HP_ZFOOT), THIGH, SHIN, (1.0, 0.0, 0.25))
        return front(k[2], k[1], s)

    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [front(HP_ZHIP, hip(t)[1], s), knee(t, s), front(HP_ZFOOT, HP_ANKLE[1], s)])
        sc.poly("p", lambda t, s=s: [front(HP_ZFOOT - 1, 177.5, s), front(HP_ZFOOT + 7, 177.5, s)])
    sc.poly("p", lambda t: [(HPF_C - HP_ZHIP, hip(t)[1]), (HPF_C + HP_ZHIP, hip(t)[1])])
    sc.poly("p", lambda t: [(HPF_C, hip(t)[1]), (HPF_C, sh(t)[1])])
    sc.dot(SKIN, lambda t: (HPF_C, head_y(sh, lean, t)), HEAD_R)
    for s in (-1, 1):                                         # 把手在身體前面，所以蓋在身體上
        sc.poly("m", lambda t, s=s: [(HPF_C + s * HPF_POST, hand1(t)[1]), front(6, hand1(t)[1], s)])
    for s in (-1, 1):
        sc.poly("g", lambda t, s=s: [front(HP_ZS, sh(t)[1], s), front(elbow(t)[2], elbow(t)[1], s),
                                     front(HP_ZH, hand(t)[1], s)])
        sc.poly("r", lambda t, s=s: [(HPF_C, sh(t)[1]), front(HP_ZS, sh(t)[1], s), front(elbow1(t)[2], elbow1(t)[1], s)])
        sc.poly("p", lambda t, s=s: [front(elbow1(t)[2], elbow1(t)[1], s), front(HP_ZH, hand1(t)[1], s)])
    sc.cross()
    view_label(sc, "正面看")
    top_label(sc, "手肘太高")
    ghost_caption(sc, "灰色虛線＝正確：握把拉到胸口高度就好")
    return sc


def head_y(sh, lean, t):
    return hp_head(sh(t), lean(t))[1]


# ───────────────────────── 站地式轉體（從上面看） ─────────────────────────
# 身體座標：(u 往右, v 往前, h 離地高度)，原點＝槓桿臂的轉軸（在人的正後方一點）。
# 整個人（髖、胸口、手臂）和槓桿臂一起繞轉軸轉 psi 度（正＝往人的右邊），所以手一直握在把手上、手臂長度不變，
# 重心也跟著移到轉過去那一側的腳。腳踩在地上不動，只以前腳掌為支點轉腳跟。
CT_TOP = (160.0, 133.0)               # 俯視圖裡轉軸的位置（往前＝畫面往上）
CT_FRONT = (148.0, 178.0)             # 正面圖裡轉軸的左右位置、地面高度（人面向看的人，人的右邊＝畫面左邊）
CT_TURN = 45.0
CT_SH, CT_HIP, CT_HEAD = 22.0, 14.0, (0.0, 27.0, 137.0)
CT_V_SH, CT_V_HIP = 24.0, 3.0         # 胸口、髖在轉軸前方多少（俯視把髖往後挪，肩線和髖線才不會疊成一條）
CT_V_HIP_F = 15.0                     # 正面圖用的髖（在胸口正下方一點點，直立才看得出是直的）
CT_H_SH, CT_H_HIP, CT_H_HAND = 113.0, 65.0, 93.0
CT_NOSE = (0.0, 34.0)
CT_HANDS = (6.0, 72.0)
CT_BALL = (42.0, -6.0)                # 前腳掌（站得比肩膀寬）
CT_BALL_F = (37.0, 10.0)              # 正面圖用的前腳掌（腿長固定，站得沒那麼寬才踩得到地）
CT_ARM = [(0.0, 0.0), (50.0, 0.0), (50.0, 72.0), (-12.0, 72.0)]   # 槓桿臂：從轉軸繞過身體旁邊到胸前的把手


def ct_rot(p, psi):
    a = math.radians(psi)
    return (p[0] * math.cos(a) + p[1] * math.sin(a), -p[0] * math.sin(a) + p[1] * math.cos(a), *p[2:])


def ct_top(p):
    return (CT_TOP[0] + p[0], CT_TOP[1] - p[1])


def ct_front(p):
    return (CT_FRONT[0] - p[0], CT_FRONT[1] - p[2])


def ct_body(psi, v_hip=CT_V_HIP):
    """整個上半身在 psi 度時的 3D 位置。"""
    out = {"head": ct_rot(CT_HEAD, psi)}
    for s in (-1, 1):
        out["sh", s] = ct_rot((s * CT_SH, CT_V_SH, CT_H_SH), psi)
        out["hip", s] = ct_rot((s * CT_HIP, v_hip, CT_H_HIP), psi)
        out["hand", s] = ct_rot((s * CT_HANDS[0], CT_HANDS[1], CT_H_HAND), psi)
        out["elbow", s] = ik3(out["sh", s], out["hand", s], UA, FA, (*ct_rot((s * 1.0, 0.0), psi), -0.6))
    return out


def ct_foot(psi, s, at=CT_BALL):
    """s=+1 右腳、-1 左腳：以前腳掌為支點轉；轉過去時後腳轉 55 度、前腳轉 15 度。回傳 (腳尖, 腳跟, 腳踝)。"""
    k = s * psi / CT_TURN
    g = math.radians(s * (35.0 * k - 20.0 * k * k))
    d = (math.sin(g), math.cos(g))
    ball = (s * at[0], at[1])
    lift = 7.0 * max(0.0, -k)                       # 後腳腳跟離地
    return ((*add(ball, d, 7), 0.0), (*add(ball, d, -19), lift), (*add(ball, d, -14), 5.0 + lift))


def ct_machine_top(sc):
    x, y = CT_TOP
    sc.poly("f", lambda t: [(x, y), (x, 179)])
    sc.poly("f", lambda t: [(x - 40, 179), (x + 40, 179)])


def ct_lever_top(sc, psi_fn):
    for p, q in zip(CT_ARM, CT_ARM[1:]):          # 一段一段畫，轉角才是圓的
        sc.poly("m", lambda t, p=p, q=q: [ct_top(ct_rot(p, psi_fn(t))), ct_top(ct_rot(q, psi_fn(t)))])
    sc.poly("m", lambda t: circle_pts(ct_top(ct_rot((64.0, 34.0), psi_fn(t))), 10, 18))
    sc.dot(MACHINE, lambda t: CT_TOP, 7)


def ct_arc(a0, a1, r=99.0, n=16):
    return [(CT_TOP[0] + r * math.sin(math.radians(lerp(a0, a1, i / n))),
             CT_TOP[1] - r * math.cos(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def ct_legs_top(sc, psi_fn):
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [ct_top(p) for p in ct_foot(psi_fn(t), s)[:2]])
        sc.dot(SKIN, lambda t, s=s: ct_top(lerp2(*ct_foot(psi_fn(t), s)[:2], 0.05)), 5.5)    # 前腳掌比腳跟寬，看得出腳尖朝哪
        sc.poly("p", lambda t, s=s: [ct_top(ct_body(psi_fn(t))["hip", s]), ct_top(ct_foot(psi_fn(t), s)[2])])


def combo_twist():
    psi = lambda t: lerp(-CT_TURN, CT_TURN, prog(t))
    B = lambda t: ct_body(psi(t))

    # 正確（從上面看）
    sc = Scene("站地式轉體動畫（從上面看）：雙腳站得比肩膀寬、雙手往前握住把手，腳、髖、胸口、手臂一起轉到另一側 2 秒，"
               "後腳腳跟跟著轉，停 1 秒，慢慢轉回 3 秒", 2.5)
    ct_machine_top(sc)
    ct_legs_top(sc, psi)
    ct_lever_top(sc, psi)
    sc.poly("p", lambda t: [ct_top(B(t)["hip", s]) for s in (-1, 1)])
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [ct_top(B(t)[k, s]) for k in ("sh", "elbow", "hand")])
        sc.poly("t", lambda t, s=s: [ct_top(B(t)["sh", s]), ct_top(B(t)["hip", s])])      # 腰側
    sc.poly("p", lambda t: [ct_top(B(t)["sh", s]) for s in (-1, 1)])
    sc.dot(SKIN, lambda t: ct_top(B(t)["head"]), HEAD_R)
    sc.dot(MACHINE, lambda t: ct_top(ct_rot(CT_NOSE, psi(t))), 3.2)                          # 臉朝的方向
    push, back = ct_arc(-22, 30), ct_arc(30, -22)
    sc.poly("a", lambda t: push[:-1], win=W_PUSH)
    sc.arrow(push[-2], push[-1], win=W_PUSH)
    sc.poly("a", lambda t: back[:-1], win=W_BACK)
    sc.arrow(back[-2], back[-1], win=W_BACK)
    view_label(sc, "從上面看")
    phase_labels(sc, 196, 26, "轉到另一側 2 秒", "慢慢轉回 3 秒")
    sc.marker(1, lambda t: ct_top(ct_foot(psi(t), -1)[1]), "腳、髖一起轉", 97, 181, anchor="end", win=[(0.8, PUSH + HOLD)])
    sc.marker(2, lambda t: ct_top(B(t)["head"]), "身體不要歪", 98, 84, anchor="end", win=[(1.2, PUSH + HOLD)])
    correct = sc

    # 錯誤①：腳、髖不動，只有肩和手臂甩過去（從上面看）
    f1, f2 = tempo_prog(0.4, 0.8, 1.2, 0.3), tempo_prog(0.4, 0.8, 1.2, 3.3)
    psi1 = lambda t: lerp(-CT_TURN, CT_TURN, f1(t) + f2(t))
    U = lambda t: ct_body(psi1(t))
    still, end = ct_body(0.0), ct_body(CT_TURN)
    sc = Scene("錯誤示範（從上面看）：站地式轉體只有肩膀和手臂快速甩過去，腳和髖都沒有跟著轉", 1.0)
    ct_machine_top(sc)
    ct_legs_top(sc, lambda t: 0.0)
    ct_lever_top(sc, psi1)
    sc.poly("p", lambda t: [ct_top(still["hip", s]) for s in (-1, 1)])
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [ct_top(U(t)["sh", s]), ct_top(still["hip", s])])
    # 正確位置只畫髖和後腳（前腳只差一點點，畫了反而亂）
    sc.poly("g", lambda t: [ct_top(p) for p in ct_foot(CT_TURN, -1)[:2]])
    sc.poly("g", lambda t: [ct_top(end["hip", -1]), ct_top(ct_foot(CT_TURN, -1)[2])])
    sc.poly("g", lambda t: [ct_top(end["hip", s]) for s in (-1, 1)])
    for s in (-1, 1):
        sc.poly("r", lambda t, s=s: [ct_top(U(t)[k, s]) for k in ("sh", "elbow", "hand")])
    sc.poly("r", lambda t: [ct_top(U(t)["sh", s]) for s in (-1, 1)])
    sc.dot(SKIN, lambda t: ct_top(U(t)["head"]), HEAD_R)
    sc.dot(MACHINE, lambda t: ct_top(ct_rot(CT_NOSE, psi1(t))), 3.2)
    sc.cross()
    view_label(sc, "從上面看")
    top_label(sc, "只用手臂甩")
    sc.text("腳和髖沒轉", 100, 176, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝腳和髖應該轉到的位置")
    wrong1 = sc

    wrong2 = ct_wrong_lean(psi)
    return correct, wrong1, wrong2


def ct_wrong_lean(psi):
    """錯誤②（正面看）：轉的時候上身往轉的方向倒。跟俯視圖同一組 3D 座標，上身另外繞髖往旁邊倒。"""
    lam = lambda t: 27.0 * prog(t)

    def leaned(p, t):
        """把上身的點繞髖的中點（左右方向的平面）倒 lam 度。"""
        c = ct_rot((0.0, CT_V_HIP_F, CT_H_HIP), psi(t))
        a = math.radians(lam(t))
        dx, dh = p[0] - c[0], p[2] - c[2]
        return (c[0] + dx * math.cos(a) + dh * math.sin(a), p[1], c[2] - dx * math.sin(a) + dh * math.cos(a))

    B = lambda t: ct_body(psi(t), CT_V_HIP_F)
    sc = Scene("錯誤示範（正面）：站地式轉體時上身往轉的方向歪倒，沒有站直", 2.5)
    floor(sc)
    x = CT_FRONT[0]
    sc.poly("f", lambda t: [(x, 182), (x, CT_FRONT[1] - CT_H_HIP + 8)])

    def arm3(t):
        hs = (CT_H_HIP - 6, CT_H_HIP - 6, CT_H_HAND, CT_H_HAND)
        return [ct_rot((*p, h), psi(t)) for p, h in zip(CT_ARM, hs)]

    for i in range(len(CT_ARM) - 1):
        sc.poly("m", lambda t, i=i: [ct_front(p) for p in arm3(t)[i:i + 2]])
    mid_sh = lambda t: lerp2(ct_front(B(t)["sh", -1]), ct_front(B(t)["sh", 1]), 0.5)
    mid_hip = lambda t: lerp2(ct_front(B(t)["hip", -1]), ct_front(B(t)["hip", 1]), 0.5)
    sc.poly("g", lambda t: [mid_hip(t), mid_sh(t)])
    sc.poly("g", lambda t: circle_pts(ct_front(B(t)["head"]), HEAD_R), win=[(0.8, 4.85)])
    for s in (-1, 1):
        def leg(t, s=s):
            h, (toe, heel, ankle) = B(t)["hip", s], ct_foot(psi(t), s, CT_BALL_F)
            k = ik3(h, ankle, THIGH, SHIN, (toe[0] - heel[0], toe[1] - heel[1], 0.0))
            return [ct_front(h), ct_front(k), ct_front(ankle)]
        sc.poly("p", leg)
        sc.poly("p", lambda t, s=s: [ct_front(ct_foot(psi(t), s, CT_BALL_F)[i]) for i in (2, 0)])
    sc.poly("p", lambda t: [ct_front(B(t)["hip", s]) for s in (-1, 1)])
    top = lambda t: tuple((a + b) / 2 for a, b in zip(leaned(B(t)["sh", -1], t), leaned(B(t)["sh", 1], t)))
    sc.dot(SKIN, lambda t: ct_front(leaned(B(t)["head"], t)), HEAD_R)
    sc.poly("r", lambda t: [mid_hip(t), ct_front(top(t))])
    sc.poly("r", lambda t: [ct_front(leaned(B(t)["sh", s], t)) for s in (-1, 1)])
    for s in (-1, 1):
        def arm(t, s=s):
            a, h = leaned(B(t)["sh", s], t), B(t)["hand", s]
            e = ik3(a, h, UA, FA, (*ct_rot((s * 1.0, 0.0), psi(t)), -0.6))
            return [ct_front(a), ct_front(e), ct_front(h)]
        sc.poly("p", arm)
    sc.cross()
    view_label(sc, "正面看")
    top_label(sc, "身體歪一邊")
    ghost_caption(sc, "灰色虛線＝正確：上身站直，不往旁邊倒")
    return sc


BUILDERS = {"combo_twist": combo_twist, "jammer": jammer, "high_pull": high_pull}
