"""用腳走、用腳跑的三種有氧動畫：室內跑步機（treadmill）、室外跑步（outdoor_run）、健走／爬山（walk_hike）。

三種都是側面、人面向右、「原地走跑，地面往後跑」，共用同一個步態 Gait：
- 著地那段：腳掌貼著地面，跟地面記號同速往後（腳跟先著地時繞腳跟轉、離地前繞腳尖轉，接觸點不打滑）。
- 離地那段：腳踝照幾個路過點往上、往前擺回來，頭尾的速度跟著地那段接得起來。
- 髖一步一步上下一點點；左右腳差半圈；膝蓋用 ik() 反算。
- 手臂跟對側的腿一起擺（上臂角度＋手肘彎的角度直接算，長度固定）；握扶手、拿手機時用 ik() 反算手肘。
跑步著地的時間比半圈短，所以有兩腳都離地的瞬間；走路比半圈長，一定有一隻腳在地上。
"""
import math

from .cardio_core import conveyor, phase, rot, slow_label
from .core import RED, Scene, add, circle_pts, ghost_caption, ik, lerp2, top_label

SKIN = "#eef0f3"

# 人體尺寸：ground.py 的 0.93 倍（人要踩在跑步帶、斜坡上，頭頂才不會超出畫面）
SHIN, THIGH, TORSO = 34.4, 36.3, 44.6
UA, FA = 28.0, 26.0
HEAD_R, HEAD_OFF = 11.2, 19.5
HEEL, TOE, SOLE = -4.0, 15.0, 2.5      # 腳掌（從腳踝算）：腳跟在後 4、腳尖在前 15、在腳踝下面 2.5
CLEAR = 8.0                            # 腳踝離地面線多高（腳掌線寬一半 3.5＋地面線寬一半 2＋SOLE）

T_RUN = 4                              # 跑步 6 秒 4 圈（一圈 1.5 秒）
T_WALK = 3                             # 走路 6 秒 3 圈（一圈 2 秒）


# ───────────────────────── 小工具 ─────────────────────────
def up_dir(lean):
    """上身方向：lean＝往前（畫面右邊）傾幾度，0＝直立。"""
    a = math.radians(lean)
    return (math.sin(a), -math.cos(a))


def unit(v):
    d = math.hypot(*v)
    return (v[0] / d, v[1] / d)


def glute_arc(shoulder, hip, knee):
    """臀部的弧線（側面、人面向右）：從下背繞過髖後面到大腿上段（畫法同 ground.py）。"""
    u = unit((shoulder[0] - hip[0], shoulder[1] - hip[1]))
    w = unit((knee[0] - hip[0], knee[1] - hip[1]))
    fu, fw = (-u[1], u[0]), (w[1], -w[0])
    back = unit((-(fu[0] + fw[0]), -(fu[1] + fw[1])))
    a, b, c = add(add(hip, u, 12), fu, -2), add(hip, back, 15), add(add(hip, w, 14), fw, -2)
    n = 8
    return [((1 - s) ** 2 * a[0] + 2 * (1 - s) * s * b[0] + s * s * c[0],
             (1 - s) ** 2 * a[1] + 2 * (1 - s) * s * b[1] + s * s * c[1]) for s in (i / n for i in range(n + 1))]


def spline(knots, x, d0, d1):
    """通過 knots [(x, (值…)), …] 的平滑曲線；頭尾的斜率給定（d0、d1），中間的用前後兩點估。"""
    dim = range(len(knots[0][1]))
    slopes = [d0]
    for (xa, a), (xb, b), (xc, c) in zip(knots, knots[1:], knots[2:]):
        ha, hb = xb - xa, xc - xb
        slopes.append(tuple(((b[i] - a[i]) / ha * hb + (c[i] - b[i]) / hb * ha) / (ha + hb) for i in dim))
    slopes.append(d1)
    for j in range(len(knots) - 1):
        (xa, a), (xb, b) = knots[j], knots[j + 1]
        if x <= xb or j == len(knots) - 2:
            h = xb - xa
            s = (x - xa) / h
            h00, h10 = 2 * s ** 3 - 3 * s * s + 1, s ** 3 - 2 * s * s + s
            h01, h11 = -2 * s ** 3 + 3 * s * s, s ** 3 - s * s
            return tuple(h00 * a[i] + h10 * h * slopes[j][i] + h01 * b[i] + h11 * h * slopes[j + 1][i] for i in dim)


# ───────────────────────── 步態 ─────────────────────────
class Gait:
    """一組走路或跑步的參數。沿地面的座標：s＝在髖前面多少（往前為正）、h＝腳踝比著地時高多少、
    pitch＝腳掌角度（正＝腳跟抬起、負＝腳尖翹起），slope＝上坡幾度。"""

    def __init__(self, base, n, duty, speed, land, swing, hip_h, bounce, low, land_pitch=0.0, flat_at=0.2,
                 heel_off=0.5, push_pitch=40.0, slope=0.0):
        self.base = base                # (髖的 x, 髖正下方腳踝著地時的 y)
        self.n, self.duty, self.slope = n, duty, slope
        self.stance = speed * duty * 6.0 / n        # 著地那段地面往後跑多遠
        self.land = land                            # 著地時腳踝在髖前面多少（腳掌放平時）
        self.land_pitch, self.flat_at = land_pitch, flat_at
        self.heel_off, self.push_pitch = heel_off, push_pitch
        self.hip_h, self.bounce, self.low = hip_h, bounce, low     # 髖高、上下幅度、最低點在第幾圈的哪裡
        e = 1e-4
        k = (1 - duty) / (duty * e)                 # 著地那段的斜率換成離地那段的斜率
        a0, a1 = self._stance(1 - e), self._stance(1.0)
        b0, b1 = self._stance(0.0), self._stance(e)
        self.knots = [(0.0, a1), *swing, (1.0, b0)]
        self.d0 = tuple((q - p) * k for p, q in zip(a0, a1))
        self.d1 = tuple((q - p) * k for p, q in zip(b0, b1))

    def _stance(self, q):
        s = self.land - self.stance * q
        if q < self.flat_at:
            pitch = self.land_pitch * (1 - q / self.flat_at)
        elif q > self.heel_off:
            pitch = self.push_pitch * ((q - self.heel_off) / (1 - self.heel_off)) ** 1.6
        else:
            pitch = 0.0
        px = HEEL if pitch < 0 else TOE             # 繞著地的那一點轉
        x, y = rot((0.0, 0.0), (px, SOLE), pitch)
        return (s + x, -y, pitch)

    def foot(self, p):
        if p < self.duty:
            return self._stance(p / self.duty)
        return spline(self.knots, (p - self.duty) / (1 - self.duty), self.d0, self.d1)

    def hip(self, t):
        p = phase(t, self.n)
        return (self.base[0], self.base[1] - self.hip_h + self.bounce * math.cos(4 * math.pi * (p - self.low)))

    def leg(self, t, off=0.0):
        """回傳 (髖, 膝, 腳踝, 腳跟, 腳尖)。off＝0 近的那條腿、0.5 遠的那條腿。"""
        s, h, pitch = self.foot(phase(t, self.n, off))
        a = math.radians(self.slope)
        ankle = (self.base[0] + s * math.cos(a) - h * math.sin(a), self.base[1] - s * math.sin(a) - h * math.cos(a))
        hip = self.hip(t)
        d = math.dist(hip, ankle)
        if d > THIGH + SHIN - 0.05:
            raise ValueError(f"腿不夠長：t={t} off={off} 髖到腳踝 {d:.1f}")
        heel, toe = (add(ankle, rot((x, SOLE), (0.0, 0.0), pitch - self.slope)) for x in (HEEL, TOE))
        return hip, ik(hip, ankle, THIGH, SHIN, -1), ankle, heel, toe


def arm_at(sh, up, flex):
    """上臂往前 up 度（負＝往後）、手肘彎 flex 度：回傳 (肩, 肘, 手)。"""
    a, b = math.radians(up), math.radians(up + flex)
    elbow = (sh[0] + UA * math.sin(a), sh[1] + UA * math.cos(a))
    return sh, elbow, (elbow[0] + FA * math.sin(b), elbow[1] + FA * math.cos(b))


def swing_arm(g, sh_fn, off, mid, amp, flex, flex_amp):
    """跟對側的腿一起擺的手臂：同側的腳快著地時手在最後面。"""
    def f(t):
        c = math.cos(2 * math.pi * (phase(t, g.n, off) - 0.42))      # 1＝手擺到最前面
        return arm_at(sh_fn(t), mid + amp * c, flex + flex_amp * c)
    return f


class Walker:
    """把步態、上身、手臂組成一個人；draw 依序畫遠的手腳、上身、近的腿、近的手。"""

    def __init__(self, g, lean, head_lean=None):
        self.g, self.lean = g, lean
        self.head_lean = lean * 0.6 if head_lean is None else head_lean

    def hip(self, t):
        return self.g.hip(t)

    def shoulder(self, t):
        return add(self.g.hip(t), up_dir(self.lean), TORSO)

    def head(self, t):
        return add(self.shoulder(t), up_dir(self.head_lean), HEAD_OFF)

    def draw_leg(self, sc, off, thigh="p", shin="p", foot="p"):
        g = self.g
        sc.poly("p" if foot == "p" else foot, lambda t: g.leg(t, off)[3:5])
        if thigh == shin:
            sc.poly(thigh, lambda t: g.leg(t, off)[0:3])
        else:
            sc.poly(shin, lambda t: g.leg(t, off)[1:3])
            sc.poly(thigh, lambda t: g.leg(t, off)[0:2])

    def draw_glute(self, sc):
        sc.poly("t", lambda t: glute_arc(self.shoulder(t), self.hip(t), self.g.leg(t)[1]))

    def draw_body(self, sc):
        sc.dot(SKIN, self.head, HEAD_R)
        sc.poly("p", lambda t: [self.hip(t), self.shoulder(t)])


# ───────────────────────── 三種步伐 ─────────────────────────
RUN_V = 92.0                 # 跑步時地面每秒往後幾個單位（跑步帶記號間隔 23、路面記號間隔 46，都是整除）


def run_gait(base):
    """正確的跑步：腳落在身體下面一點點前面，馬上往後推；離地後腳跟往屁股收、膝蓋往前帶。"""
    return Gait(base, T_RUN, 0.36, RUN_V, land=9.0, hip_h=66.5, bounce=2.3, low=0.18, heel_off=0.45, push_pitch=42.0,
                swing=[(0.18, (-45.0, 25.0, 72.0)), (0.42, (-26.0, 37.0, 66.0)), (0.62, (1.0, 28.0, 30.0)),
                       (0.79, (19.0, 14.0, 4.0)), (0.91, (16.0, 4.0, -2.0))])


def overstride_gait(base):
    """步子跨太大：腿打直往前伸、腳跟先著地，離髖很遠；地面速度跟正確的一樣，只是步子變大、步頻變慢。"""
    return Gait(base, T_WALK, 0.38, RUN_V, land=35.0, hip_h=62.5, bounce=2.6, low=0.09, land_pitch=-26.0, flat_at=0.2,
                heel_off=0.6, push_pitch=42.0,
                swing=[(0.18, (-44.0, 23.0, 66.0)), (0.40, (-24.0, 32.0, 55.0)), (0.60, (8.0, 25.0, 12.0)),
                       (0.78, (34.0, 15.0, -20.0)), (0.91, (37.5, 5.0, -28.0))])


def leg_red(w, sc):
    w.draw_leg(sc, 0.0, "r", "r", "r")


def landing_mark(sc, w):
    """灰虛線：從髖垂直往下到地面，加一個放平的腳掌，標出正確的落點。"""
    x, y = w.g.base
    sc.poly("g", lambda t: [add(w.hip(t), (0, 6)), (x, y + SOLE)])
    sc.poly("g", lambda t: [(x - 8, y + SOLE), (x + 19, y + SOLE)])


# ───────────────────────── 室內跑步機 ─────────────────────────
TM_REAR, TM_FRONT = 66.0, 238.0        # 跑步帶後端、前端滾輪的 x
TM_TOP, TM_BOT = 171.0, 182.0          # 跑步帶上面、下面
TM_X = 150.0                           # 人（髖）的 x
TM_BAR, TM_BAR2 = (208.0, 90.0), (242.0, 90.0)      # 扶手：靠人的那端、接立柱那端
TM_PIVOT = (TM_REAR, TM_BOT)
TM_INCLINE = 12.0
TM_BASE = (TM_X, TM_TOP - CLEAR)


def tm_at(p, deg):
    """跑步機抬高坡度時，整台繞後端轉（前面抬起來）。"""
    return rot(p, TM_PIVOT, -deg)


def tm_machine(sc, k, deg=0.0):
    r = (TM_BOT - TM_TOP) / 2
    cy = (TM_BOT + TM_TOP) / 2
    loop = [(TM_REAR, TM_TOP), (TM_FRONT, TM_TOP)]
    loop += [(TM_FRONT + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a))) for a in range(30, 180, 30)]
    loop += [(TM_FRONT, TM_BOT), (TM_REAR, TM_BOT)]
    loop += [(TM_REAR - r * math.sin(math.radians(a)), cy + r * math.cos(math.radians(a))) for a in range(30, 180, 30)]
    loop += [(TM_REAR, TM_TOP)]
    if deg:                                                    # 撐高前端的支架和地板
        foot = tm_at((TM_FRONT - 12, TM_BOT), deg)
        sc.poly("f", lambda t: [foot, (foot[0] + 6, TM_BOT)])
        sc.poly("f", lambda t: [(TM_REAR - 6, TM_BOT), (300, TM_BOT)])
    conveyor(sc, "k", lambda u: [tm_at((TM_FRONT - 14 - u, TM_TOP + 3.6), deg), tm_at((TM_FRONT - 18 - u, TM_BOT - 3.6), deg)],
             138.0, 23.0, k)
    sc.poly("f", lambda t: [tm_at(p, deg) for p in loop])
    sc.poly("m", lambda t: [tm_at((TM_FRONT, TM_TOP - 3), deg), tm_at((246.0, 84.0), deg)])           # 立柱
    sc.poly("m", lambda t: [tm_at((238.0, 76.0), deg), tm_at((254.0, 90.0), deg)])                    # 控制台
    sc.poly("m", lambda t: [tm_at(TM_BAR, deg), tm_at(TM_BAR2, deg)])                                 # 扶手


def treadmill():
    g = run_gait(TM_BASE)
    w = Walker(g, 4.0)
    near = swing_arm(g, w.shoulder, 0.0, -20.0, 32.0, 88.0, 8.0)
    far = swing_arm(g, w.shoulder, 0.5, -20.0, 32.0, 88.0, 8.0)

    sc = Scene("室內跑步機動畫（側面，放慢示範）：身體挺直、眼睛看前面，腳落在身體正下方附近，手臂彎著前後擺，"
               "沒有碰扶手，跑步帶一直往後跑", 1.4)
    tm_machine(sc, 24)
    sc.poly("p", far)
    w.draw_leg(sc, 0.5)
    w.draw_body(sc)
    w.draw_glute(sc)
    w.draw_leg(sc, 0.0, "t", "t", "p")
    sc.poly("p", near)
    slow_label(sc)
    sc.arrow((212, 193), (186, 193))
    sc.marker(1, lambda t: g.leg(t)[2], "腳落在身體下", 72, 198)
    sc.marker(2, lambda t: near(t)[2], "不撐扶手", 199, 56)
    correct = sc

    # 錯誤①：步子跨太大
    wrong1 = overstride_scene("錯誤示範（側面）：在跑步機上步子跨太大，腿往前伸得很直，腳跟在身體前面很遠的地方先著地",
                              TM_BASE, lambda s: tm_machine(s, 24))

    # 錯誤②：坡度很高，抓著扶手往後仰
    base2 = (TM_X + 8.0, tm_line_y(TM_X + 8.0) - CLEAR / math.cos(math.radians(TM_INCLINE)))
    g2 = Gait(base2, T_WALK, 0.62, 23.0, land=20.0, hip_h=67.0, bounce=0.3, low=0.06, land_pitch=-8.0, heel_off=0.65,
              push_pitch=18.0, slope=TM_INCLINE,
              swing=[(0.35, (-4.0, 7.0, 20.0)), (0.7, (17.0, 6.0, -4.0)), (0.9, (22.0, 2.0, -9.0))])
    w2 = Walker(g2, -20.0, -8.0)
    grip = tm_at(add(TM_BAR, (3, 0)), TM_INCLINE)
    arm2 = lambda t: [w2.shoulder(t), ik(w2.shoulder(t), grip, UA, FA, +1), grip]
    sc = Scene("錯誤示範（側面）：跑步機坡度開很高，雙手抓著扶手、手臂打直，身體往後仰靠手撐著，步子很小", 0.6)
    sc.poly("g", lambda t: [(TM_REAR + 40, TM_TOP), (TM_FRONT + 14, TM_TOP)])
    tm_machine(sc, 6, TM_INCLINE)
    w2.draw_leg(sc, 0.5)
    w2.draw_body(sc)
    w2.draw_leg(sc, 0.0)
    sc.poly("r", arm2)
    sc.dot(RED, lambda t: grip, 6)
    sc.cross()
    top_label(sc, "撐著扶手")
    sc.text("坡度太高", 246, 160, RED, size=14)
    ghost_caption(sc, "灰色虛線＝坡度調低，不用撐也走得穩")
    return correct, wrong1, sc


def tm_line_y(x):
    """坡度抬高時，跑步帶上面那條線在 x 的高度。"""
    a, b = tm_at((TM_REAR, TM_TOP), TM_INCLINE), tm_at((TM_FRONT, TM_TOP), TM_INCLINE)
    return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


def overstride_scene(alt, base, ground):
    g = overstride_gait(base)
    w = Walker(g, 2.0)
    near = swing_arm(g, w.shoulder, 0.0, -18.0, 38.0, 84.0, 8.0)
    far = swing_arm(g, w.shoulder, 0.5, -18.0, 38.0, 84.0, 8.0)
    sc = Scene(alt, 2.0)
    ground(sc)
    sc.poly("p", far)
    w.draw_leg(sc, 0.5)
    w.draw_body(sc)
    landing_mark(sc, w)
    leg_red(w, sc)
    sc.poly("p", near)
    sc.cross()
    top_label(sc, "步子跨太大")
    ghost_caption(sc, "灰色虛線＝正確：腳落在身體正下方")
    return sc


# ───────────────────────── 室外跑步 ─────────────────────────
RD_Y = 174.0                           # 路面
RD_BASE = (150.0, RD_Y - CLEAR)


def road(sc, k, tree=True):
    """平的路面：一條線、下面一排往後跑的短線、路邊一棵小樹（跟路面同速）。"""
    if tree:
        crown = circle_pts((0.0, -34.0), 13.0, 12)
        shape = [(0.0, 0.0), (0.0, -21.0), *[crown[(i + 3) % 12] for i in range(13)]]
        conveyor(sc, "c", lambda u: [add((345 - u, RD_Y - 2), p) for p in shape], 552.0, 552.0, 1)
    sc.poly("f", lambda t: [(8, RD_Y), (312, RD_Y)])
    conveyor(sc, "k", lambda u: [(318 - u, RD_Y + 7), (306 - u, RD_Y + 7)], 322.0, 46.0, k)


def outdoor_run():
    g = run_gait(RD_BASE)
    w = Walker(g, 9.0)
    near = swing_arm(g, w.shoulder, 0.0, -18.0, 33.0, 90.0, 5.0)
    far = swing_arm(g, w.shoulder, 0.5, -18.0, 33.0, 90.0, 5.0)

    sc = Scene("室外跑步動畫（側面，放慢示範）：身體從腳踝微微往前傾，手肘彎約 90 度前後擺、手放鬆，"
               "腳落在身體正下方附近，路面一直往後跑", 1.4)
    road(sc, 12)
    sc.poly("p", far)
    w.draw_leg(sc, 0.5)
    w.draw_body(sc)
    w.draw_glute(sc)
    w.draw_leg(sc, 0.0, "t", "t", "p")
    sc.poly("p", near)
    slow_label(sc)
    sc.arrow((242, 58), (268, 58))
    sc.marker(1, lambda t: g.leg(t)[2], "腳落在身體下", 104, 197)
    sc.marker(2, lambda t: near(t)[2], "手放鬆", 206, 100)
    correct = sc

    wrong1 = overstride_scene("錯誤示範（側面）：室外跑步步子跨太大，腿往前伸得很直，腳跟在身體前面很遠的地方先著地",
                              RD_BASE, lambda s: road(s, 12))

    # 錯誤②：握緊拳頭、手擺到臉的高度、聳肩
    SHRUG = 6.0
    sh2 = lambda t: add(w.shoulder(t), up_dir(9.0), SHRUG)
    near2 = swing_arm(g, sh2, 0.0, 56.0, 12.0, 112.0, 6.0)
    far2 = swing_arm(g, sh2, 0.5, 56.0, 12.0, 112.0, 6.0)
    sc = Scene("錯誤示範（側面）：室外跑步握緊拳頭，手臂夾緊、拳頭擺到臉的高度，肩膀聳起來", 0.6)
    road(sc, 12)
    sc.poly("r", far2)
    sc.dot(RED, lambda t: far2(t)[2], 6.5)
    w.draw_leg(sc, 0.5)
    sc.dot(SKIN, w.head, HEAD_R)
    sc.poly("p", lambda t: [w.hip(t), sh2(t)])
    w.draw_leg(sc, 0.0)
    sc.poly("g", near)                         # 正確的手臂：跟正確動畫同一個擺法
    sc.poly("r", near2)
    sc.dot(RED, lambda t: near2(t)[2], 6.5)
    sc.cross()
    top_label(sc, "拳頭太高")
    ghost_caption(sc, "灰色虛線＝正確：手放鬆，手肘彎約 90 度")
    return correct, wrong1, sc


# ───────────────────────── 健走／爬山 ─────────────────────────
HK_SLOPE = 13.0
HK_X, HK_Y = 142.0, 162.0              # 人（髖）的 x、那裡的路面高度
HK_BASE = (HK_X, HK_Y - CLEAR / math.cos(math.radians(HK_SLOPE)))
HK_FLAT_BASE = (HK_X, HK_Y + 6 - CLEAR)


def trail(sc, k, slope, y, tree=True):
    """山路：一條線（slope 度往右上）、下面一排往後跑的短線、路邊的小松樹（跟路面同速：k 要是 6 的倍數）。"""
    a = math.radians(slope)
    at = lambda s, h: (HK_X + s * math.cos(a) - h * math.sin(a), y - s * math.sin(a) - h * math.cos(a))
    if tree:
        pine = [(0, 0), (0, 11), (-11, 11), (0, 36), (11, 11), (0, 11)]
        conveyor(sc, "c", lambda u: [add(at(205 - u, 2), (px, -ph)) for px, ph in pine], 528.0, 264.0, k // 6)
    sc.poly("f", lambda t: [at(-134 / math.cos(a), 0), at(168 / math.cos(a), 0)])
    conveyor(sc, "k", lambda u: [at(176 - u, -7), at(164 - u, -7)], 308.0, 44.0, k)


def walk_hike():
    g = Gait(HK_BASE, T_WALK, 0.62, 44.0, land=25.0, hip_h=66.0, bounce=1.6, low=0.04, land_pitch=-6.0, flat_at=0.12,
             heel_off=0.6, push_pitch=36.0, slope=HK_SLOPE,
             swing=[(0.25, (-26.0, 18.0, 45.0)), (0.5, (2.0, 20.0, 18.0)), (0.74, (25.0, 14.0, -4.0)),
                    (0.9, (29.0, 4.0, -8.0))])
    w = Walker(g, 11.0)
    near = swing_arm(g, w.shoulder, 0.0, -2.0, 25.0, 30.0, 10.0)
    far = swing_arm(g, w.shoulder, 0.5, -2.0, 25.0, 30.0, 10.0)

    sc = Scene("健走、爬山動畫（側面，放慢示範）：走上坡，身體微微往前傾、背打直，抬腿踩穩再往後推蹬，手自然前後擺", 1.9)
    trail(sc, 6, HK_SLOPE, HK_Y)
    sc.poly("p", far)
    w.draw_leg(sc, 0.5)
    w.draw_body(sc)
    w.draw_glute(sc)
    w.draw_leg(sc, 0.0, "t", "t", "p")
    sc.poly("p", near)
    slow_label(sc)
    a = math.radians(HK_SLOPE)
    sc.arrow((232, 88), (232 + 26 * math.cos(a), 88 - 26 * math.sin(a)))
    sc.marker(1, lambda t: lerp2(w.hip(t), w.shoulder(t), 0.5), "背打直", 104, 72, anchor="end")
    sc.marker(2, lambda t: near(t)[2], "手自然擺", 196, 66)
    correct = sc

    # 錯誤①：上坡彎腰駝背
    LEAN, BEND, N = 10.0, 68.0, 12

    def spine(t):
        """背：從髖往上，越上面越往前彎，總長固定。"""
        p = w.hip(t)
        out = [p]
        for i in range(N):
            p = add(p, up_dir(LEAN + BEND * (i + 0.5) / N), TORSO / N)
            out.append(p)
        return out

    sh1 = lambda t: spine(t)[-1]
    head1 = lambda t: add(sh1(t), up_dir(112.0), HEAD_OFF)
    near1 = swing_arm(g, sh1, 0.0, 4.0, 14.0, 22.0, 6.0)
    far1 = swing_arm(g, sh1, 0.5, 4.0, 14.0, 22.0, 6.0)
    sc = Scene("錯誤示範（側面）：走上坡時彎腰駝背，上身往前彎得很低、背拱起來，頭往下掉", 1.0)
    trail(sc, 6, HK_SLOPE, HK_Y)
    sc.poly("p", far1)
    w.draw_leg(sc, 0.5)
    sc.dot(SKIN, head1, HEAD_R)
    w.draw_leg(sc, 0.0)
    sc.poly("g", lambda t: [w.hip(t), w.shoulder(t)])
    sc.poly("g", lambda t: circle_pts(w.head(t), HEAD_R))
    sc.poly("r", spine)
    sc.poly("p", near1)
    sc.cross()
    top_label(sc, "彎腰駝背")
    ghost_caption(sc, "灰色虛線＝正確：背打直")
    wrong1 = sc

    # 錯誤②：平路上邊走邊滑手機、拖著腳
    g2 = Gait(HK_FLAT_BASE, T_WALK, 0.70, 44.0 * 2 / 6, land=9.0, hip_h=68.0, bounce=0.5, low=0.1, heel_off=0.75,
              push_pitch=10.0, swing=[(0.5, (0.0, 2.6, 6.0))])
    w2 = Walker(g2, 7.0, 60.0)
    hand2 = lambda t: add(w2.shoulder(t), (26.0, 19.0))
    arm2 = lambda t: [w2.shoulder(t), ik(w2.shoulder(t), hand2(t), UA, FA, +1), hand2(t)]
    sc = Scene("錯誤示範（側面）：在平路上邊走邊低頭看手機，手固定在胸前沒有擺，步子很小、腳拖著地走", 1.0)
    trail(sc, 2, 0.0, HK_Y + 6, tree=False)
    w2.draw_leg(sc, 0.5)
    sc.dot(SKIN, w2.head, HEAD_R)
    sc.poly("p", lambda t: [w2.hip(t), w2.shoulder(t)])
    w2.draw_leg(sc, 0.0)
    sc.poly("g", lambda t: circle_pts(add(w2.shoulder(t), up_dir(4.0), HEAD_OFF), HEAD_R))
    sc.poly("g", swing_arm(g2, w2.shoulder, 0.0, -2.0, 25.0, 30.0, 10.0))
    sc.poly("r", arm2)
    sc.poly("o", lambda t: phone(hand2(t)))
    sc.cross()
    top_label(sc, "低頭滑手機")
    sc.text("拖著腳走", 176, 150, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確：抬頭看前面，手空出來擺")
    return correct, wrong1, sc


def phone(hand):
    """手機：小長方形，斜斜朝向臉。"""
    box = [(-3.5, 3), (3.5, 3), (3.5, -13), (-3.5, -13), (-3.5, 3)]
    return [add(hand, rot(p, (0, 0), 25)) for p in box]


BUILDERS = {"treadmill": treadmill, "outdoor_run": outdoor_run, "walk_hike": walk_hike}
