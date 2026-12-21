"""髖外展機、臀推機、轉體機的動畫（12-22 做的）：abductor、hip_thrust、rotary_torso。

人和機台的位置、比例、面向、黃色（練到的肌肉）沿用 v1.3.0 的靜態圖。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp,
                   phase_labels, prog, top_label)

MACHINE = "#5b6470"
SKIN = "#eef0f3"


def _norm(v):
    d = math.hypot(v[0], v[1])
    return (v[0] / d, v[1] / d)


def _bezier(p0, p1, p2, n=10):
    out = []
    for i in range(n + 1):
        s = i / n
        out.append(((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
                    (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]))
    return out


# ───────────────────────── 髖外展機（正面；內收機樣張的鏡像） ─────────────────────────
AB_HIP_L, AB_HIP_R = (146.0, 122.0), (174.0, 122.0)
AB_LT = 52.0                     # 大腿長（大腿往前伸，正面看會縮短；往外打開時看起來越來越長）
AB_CLOSE, AB_OPEN = 10.0, 52.0   # 大腿往外打開的角度：起點（雙腿併攏）、推到最開
AB_HALF = 27.0                   # 錯誤②只推到一半（膝蓋走約 46% 的距離；再開一點墊子會蓋到虛線小腿）


def ab_leg(alpha, side):
    """side=-1 左腿、+1 右腿；回傳 (髖, 膝, 腳)。小腿垂直往下（腳略往外 4，跟原圖一樣）。"""
    hip = AB_HIP_L if side < 0 else AB_HIP_R
    knee = (hip[0] + side * AB_LT * math.sin(math.radians(alpha)), 124.0)
    foot = (knee[0] + side * 4, 168.0)
    return hip, knee, foot


def ab_scene(label, still, alpha_fn, thigh_sty="t", shin_sty="p", ghost_alpha=None):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 132), (160, 182)])
    sc.poly("m", lambda t: [(124, 128), (196, 128)])
    if ghost_alpha is not None:
        # 灰色虛線（正確位置）畫在墊子和腿下面，重疊的地方被蓋住，只露出往外延伸的那段
        for side in (-1, 1):
            sc.poly("g", lambda t, s=side: list(ab_leg(ghost_alpha, s)))
    for side in (-1, 1):
        # 墊子靠在膝蓋下方外側、腳踩在踏台上，都跟著腿動（墊子高度跟內收機樣張一樣，在椅墊下方）
        sc.poly("m", lambda t, s=side: [(ab_leg(alpha_fn(t), s)[1][0] + s * 13, 137),
                                        (ab_leg(alpha_fn(t), s)[1][0] + s * 13, 157)])
        sc.poly("m", lambda t, s=side: [(ab_leg(alpha_fn(t), s)[2][0] + s * 12, 174),
                                        (ab_leg(alpha_fn(t), s)[2][0] - s * 8, 174)])
    sc.dot(SKIN, lambda t: (160, 40), 13)
    sc.poly("p", lambda t: [(160, 56), (160, 118)])
    sc.poly("p", lambda t: [(138, 66), (182, 66)])
    sc.poly("p", lambda t: [(138, 66), (127, 92), (131, 113)])   # 手扶在屁股旁的握把
    sc.poly("p", lambda t: [(182, 66), (193, 92), (189, 113)])
    sc.poly("p", lambda t: [(146, 121), (174, 121)])
    for side in (-1, 1):
        sc.poly(thigh_sty, lambda t, s=side: list(ab_leg(alpha_fn(t), s)[:2]))
        sc.poly(shin_sty, lambda t, s=side: list(ab_leg(alpha_fn(t), s)[1:]))
    return sc


def abductor():
    alpha = lambda t: lerp(AB_CLOSE, AB_OPEN, prog(t))
    sc = ab_scene("髖外展機動畫（正面）：膝蓋外側頂住墊子，雙腿往外推 2 秒、停 1 秒、慢慢收回 3 秒", 2.5, alpha)
    sc.arrow((72, 146), (52, 146), win=W_PUSH)
    sc.arrow((248, 146), (268, 146), win=W_PUSH)
    sc.arrow((44, 146), (64, 146), win=W_BACK)
    sc.arrow((276, 146), (256, 146), win=W_BACK)
    phase_labels(sc, 202, 36, "往外推 2 秒", "慢慢收回 3 秒")
    # 錯誤①找不到權威來源，只放紅點②
    sc.marker(2, lambda t: ab_leg(alpha(t), 1)[1], "推到最開", 222, 108, win=[(1.2, PUSH + HOLD)])
    correct = sc

    # 錯誤②：只開一半
    alpha2 = lambda t: lerp(AB_CLOSE, AB_HALF, prog(t))
    sc = ab_scene("錯誤示範（正面）：髖外展機只推開一半，範圍太小", 2.5, alpha2, thigh_sty="r", shin_sty="r",
                  ghost_alpha=AB_OPEN)
    sc.cross()
    top_label(sc, "只開一半")
    ghost_caption(sc, "灰色虛線＝應該推到的位置")
    wrong2 = sc
    return correct, None, wrong2


# ───────────────────────── 臀推機（側面，頭在左、腳在右） ─────────────────────────
HT_S = (96.0, 110.0)          # 上背靠在椅子邊（上身繞這點轉）
HT_SH = (100.0, 112.0)        # 肩關節（手臂起點）
HT_HEAD = (80.0, 98.0)
HT_ANKLE, HT_TOE = (224.0, 172.0), (244.0, 175.0)
HT_TORSO, HT_THIGH, HT_SHIN = 72.0, 59.0, 64.0
HT_UA, HT_FA = 31.0, 30.0
HT_PULLEY = (118.0, 166.0)
HT_LOW = 34.0                 # 起點：上身往下斜 34 度（髖沉到低處）


def ht_dir(th):
    r = math.radians(th)
    return (math.cos(r), math.sin(r))


def ht_hip(th):
    return add(HT_S, ht_dir(th), HT_TORSO)


def ht_knee(th):
    return ik(ht_hip(th), HT_ANKLE, HT_THIGH, HT_SHIN, -1)


def _ht_top():
    """解出肩、髖、膝成一直線的上身角度（推到頂）。"""
    def cross(th):
        h, k = ht_hip(th), ht_knee(th)
        return (h[0] - HT_S[0]) * (k[1] - HT_S[1]) - (h[1] - HT_S[1]) * (k[0] - HT_S[0])
    lo, hi = -25.0, HT_LOW
    flo = cross(lo)
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = cross(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


HT_TOP = _ht_top()
HT_HALF = lerp(HT_LOW, HT_TOP, 0.45)   # 錯誤②只抬一半


def ht_pad_dir(th):
    """墊子的方向：橫跨髖的折角（垂直於上身和大腿夾角的中線）；推到頂時就是上身方向。"""
    h, k = ht_hip(th), ht_knee(th)
    a, b = _norm((k[0] - h[0], k[1] - h[1])), _norm((HT_S[0] - h[0], HT_S[1] - h[1]))
    return _norm((a[0] - b[0], a[1] - b[1]))


def ht_pad_c(th):
    v = ht_pad_dir(th)
    return add(ht_hip(th), (v[1], -v[0]), 15)      # 壓在髖的上方（折角裡）


def ht_pad(th):
    c, v = ht_pad_c(th), ht_pad_dir(th)
    return [add(c, v, -12), add(c, v, 12)]


def ht_hand(th):
    return add(ht_pad_c(th), ht_pad_dir(th), -12)   # 手握在墊子左端


def ht_elbow(th):
    return ik(HT_SH, ht_hand(th), HT_UA, HT_FA, -1)


# 臀部（黃色弧線）：沿用原圖相對於髖、上身的位置，跟著上身轉
_U0 = _norm((166 - 96, 126 - 110))
_M0 = (-_U0[1], _U0[0])
_GL = [((dx * _U0[0] + dy * _U0[1]), (dx * _M0[0] + dy * _M0[1])) for dx, dy in ((-16, 4), (-2, 16), (14, 4))]


def ht_glute(th):
    h, u = ht_hip(th), ht_dir(th)
    m = (-u[1], u[0])
    p = [add(add(h, u, a), m, b) for a, b in _GL]
    return _bezier(*p)


def ht_scene(label, still, th_fn, hip_sty="t"):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(66, 124), (66, 182)])                 # 椅腳
    sc.poly("m", lambda t: [(40, 120), (100, 120)])                # 椅子（上背靠的地方）
    sc.poly("f", lambda t: [HT_PULLEY, (HT_PULLEY[0], 182)])       # 滑輪座
    sc.poly("c", lambda t: [HT_PULLEY, add(ht_pad_c(th_fn(t)), ht_pad_dir(th_fn(t)), -4)])   # 纜繩拉著墊子
    sc.dot(MACHINE, lambda t: HT_PULLEY, 6)
    sc.poly("m", lambda t: ht_pad(th_fn(t)))                       # 壓在髖上的墊子（跟著髖走）
    sc.dot(SKIN, lambda t: HT_HEAD, 13)
    sc.poly("p", lambda t: [HT_S, ht_hip(th_fn(t))])
    sc.poly("p", lambda t: [HT_SH, ht_elbow(th_fn(t)), ht_hand(th_fn(t))])
    sc.poly(hip_sty, lambda t: [ht_hip(th_fn(t)), ht_knee(th_fn(t))])
    sc.poly(hip_sty, lambda t: ht_glute(th_fn(t)))
    sc.poly("p", lambda t: [ht_knee(th_fn(t)), HT_ANKLE, HT_TOE])
    return sc


def hip_thrust():
    th = lambda t: lerp(HT_LOW, HT_TOP, prog(t))
    sc = ht_scene("臀推機動畫：上背靠椅子、墊子壓在髖上，臀部往上推 2 秒到肩、髖、膝成一直線，停 1 秒，慢慢放下 3 秒",
                  2.5, th)
    sc.arrow((176, 80), (176, 58), win=W_PUSH)
    sc.arrow((176, 48), (176, 70), win=W_BACK)
    phase_labels(sc, 190, 68, "往上推 2 秒", "慢慢放下 3 秒")
    # 錯誤①找不到權威來源，只放紅點②
    sc.marker(2, lambda t: ht_hip(th(t)), "推到成一直線", 164, 76, anchor="end", win=[(1.6, PUSH + HOLD)])
    correct = sc

    # 錯誤②：髖只抬一半
    th2 = lambda t: lerp(HT_LOW, HT_HALF, prog(t))
    sc = ht_scene("錯誤示範：臀推機髖只抬一半，沒推到肩、髖、膝成一直線", 2.5, th2, hip_sty="r")
    sc.poly("g", lambda t: [HT_S, ht_hip(HT_TOP), ht_knee(HT_TOP), HT_ANKLE])
    sc.cross()
    top_label(sc, "沒推到頂")
    ghost_caption(sc, "灰色虛線＝應該推到肩、髖、膝成一直線")
    wrong2 = sc
    return correct, None, wrong2


# ───────────────────────── 轉體機（正面） ─────────────────────────
# 上身各點的 3D 座標（x 往右、y 往下、z 往看圖的人），轉體時繞脊椎（x=160 那條直線）轉，再投影回正面。
# 下半身（骨盆、腿）和椅子不動；胸前的墊子跟著上身轉。
RT_AX = 160.0
RT_P = {
    "neck": (0, 60, 0), "sh_l": (-24, 66, 0), "sh_r": (24, 66, 0),
    "el_l": (-32, 92, 14), "el_r": (32, 92, 14),
    "ha_l": (-8, 96, 30), "ha_r": (8, 96, 30),
    "pad_l": (-20, 96, 32), "pad_r": (20, 96, 32),
    "nose": (0, 38, 12), "chest": (0, 78, 10),
}
RT_TURN = -45.0          # 轉到底的角度（負＝往畫面左邊轉）
RT_PIV = (160.0, 130.0)  # 錯誤②上身往旁邊倒的支點（腰）


def rt(name, psi):
    x, y, z = RT_P[name]
    r = math.radians(psi)
    return (RT_AX + x * math.cos(r) + z * math.sin(r), float(y))


def rt_lean(p, lam):
    """把點繞腰（RT_PIV）在正面轉 lam 度（負＝往畫面左邊倒）。"""
    r = math.radians(lam)
    dx, dy = p[0] - RT_PIV[0], p[1] - RT_PIV[1]
    return (RT_PIV[0] + dx * math.cos(r) - dy * math.sin(r), RT_PIV[1] + dx * math.sin(r) + dy * math.cos(r))


def rt_base(sc):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(160, 140), (160, 182)])
    sc.poly("m", lambda t: [(126, 136), (194, 136)])


def rt_legs(sc):
    sc.poly("p", lambda t: [(148, 132), (172, 132)])
    sc.poly("p", lambda t: [(148, 132), (138, 146), (136, 176)])
    sc.poly("p", lambda t: [(172, 132), (182, 146), (184, 176)])


def rt_scene(label, still, psi_fn, spine_sty="t", shoulder_sty="p"):
    sc = Scene(label, still)
    rt_base(sc)
    sc.poly("m", lambda t: [rt("pad_l", psi_fn(t)), rt("pad_r", psi_fn(t))])    # 胸前的墊子（跟著轉）
    sc.dot(SKIN, lambda t: (160, 36), 13)
    sc.dot(MACHINE, lambda t: rt("nose", psi_fn(t)), 3.2)                      # 臉朝的方向
    for s in ("l", "r"):
        sc.poly(shoulder_sty, lambda t, s=s: [rt("neck", psi_fn(t)), rt("sh_" + s, psi_fn(t))])
        sc.poly("p", lambda t, s=s: [rt("sh_" + s, psi_fn(t)), rt("el_" + s, psi_fn(t)), rt("ha_" + s, psi_fn(t))])
    sc.poly(spine_sty, lambda t: [(160, 56), (160, 130)])
    rt_legs(sc)
    return sc


def rt_arc(a0, a1, n=16):
    """腰前面的弧形箭頭路徑（橢圓下半圈，角度 a0→a1，單位度）。"""
    return [(160 + 46 * math.cos(math.radians(lerp(a0, a1, i / n))),
             110 + 12 * math.sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def rt_fling(t):
    """錯誤①的轉法：0.4 秒甩過去還轉過頭（1.4 倍），0.4 秒彈回起點，每 3 秒甩一下。"""
    for st in (0.5, 3.5):
        u = t - st
        if 0 <= u <= 0.4:
            return 1.4 * ease(u / 0.4)
        if 0.4 < u <= 0.8:
            return 1.4 * (1 - ease((u - 0.4) / 0.4))
        if 0.8 < u <= 1.1:
            return -0.12 * math.sin(math.pi * (u - 0.8) / 0.3)
    return 0.0


def rotary_torso():
    psi = lambda t: RT_TURN * prog(t)
    sc = rt_scene("轉體機動畫（正面）：坐穩抱住胸前的墊子，上身往一側慢慢轉 2 秒、停 1 秒、慢慢轉回 3 秒，頭和胸一起轉", 1.6, psi)
    push = rt_arc(15, 162)          # 往畫面左邊轉：箭頭沿著身體前面往左
    back = rt_arc(165, 18)
    sc.poly("a", lambda t: push, win=W_PUSH)
    sc.arrow(push[-3], push[-1], win=W_PUSH)
    sc.poly("a", lambda t: back, win=W_BACK)
    sc.arrow(back[-3], back[-1], win=W_BACK)
    phase_labels(sc, 198, 44, "往一側轉 2 秒", "慢慢轉回 3 秒")
    sc.marker(1, lambda t: rt("chest", psi(t)), "慢慢轉", 116, 82, anchor="end", win=[(0.3, PUSH)])
    sc.marker(2, lambda t: rt("nose", psi(t)), "頭和胸一起轉", 134, 28, anchor="end", win=[(1.0, PUSH + HOLD)])
    correct = sc

    # 錯誤①：轉太快、用甩的（0.4 秒甩過去、轉過頭又彈回）
    psi1 = lambda t: RT_TURN * rt_fling(t)
    sc = rt_scene("錯誤示範（正面）：轉體機用甩的，約 0.4 秒甩過去、轉過頭又彈回來", 0.9, psi1,
                  spine_sty="r", shoulder_sty="r")
    sc.cross()
    top_label(sc, "太快、用甩的")
    sc.text("0.4 秒甩過去", 20, 70, RED, size=14)
    sc.text("轉過頭又彈回", 20, 90, RED, size=14)
    ghost_caption(sc, "正確：用 2 秒慢慢轉、3 秒慢慢轉回")
    wrong1 = sc

    # 錯誤②：轉的時候上身往旁邊倒、頭沒跟著胸一起轉
    LEAN = -15.0
    psi2 = lambda t: RT_TURN * prog(t)
    lam = lambda t: LEAN * prog(t)

    def up(name, t):
        return rt_lean(rt(name, psi2(t)), lam(t))

    def elbow2(s, t):
        """手還握著墊子（墊子不會倒），手肘用兩節連桿重算；上臂、前臂長度用同一個轉角下正確姿勢的長度。"""
        sh, ha = up("sh_" + s, t), rt("ha_" + s, psi2(t))
        a = math.dist(rt("sh_" + s, psi2(t)), rt("el_" + s, psi2(t)))
        b = math.dist(rt("el_" + s, psi2(t)), ha)
        ref = up("el_" + s, t)
        cands = [ik(sh, ha, a, b, sd) for sd in (-1, 1)]
        return min(cands, key=lambda p: math.dist(p, ref))

    sc = Scene("錯誤示範（正面）：轉體機轉的時候上身往旁邊倒，頭沒有跟著胸一起轉", 2.5)
    rt_base(sc)
    sc.poly("m", lambda t: [rt("pad_l", psi2(t)), rt("pad_r", psi2(t))])
    # 灰色虛線＝正確：上身直立、頭跟著胸轉
    sc.poly("g", lambda t: [(160, 56), (160, 130)])
    # 虛線頭等紅色的頭偏開 8 以上才出現（疊在一起時邊緣會變成鋸齒）
    sc.poly("g", lambda t: circle_pts((160, 36), 13), win=[(0.8, 4.85)])
    sc.poly("g", lambda t: [rt("sh_l", psi2(t)), rt("neck", psi2(t)), rt("sh_r", psi2(t))])
    sc.dot(RED, lambda t: rt_lean((160, 36), lam(t)), 13)
    sc.dot(MACHINE, lambda t: rt_lean((160, 38), lam(t)), 3.2)      # 臉還朝正前方（頭沒跟著轉）
    for s in ("l", "r"):
        sc.poly("r", lambda t, s=s: [up("neck", t), up("sh_" + s, t)])
        sc.poly("p", lambda t, s=s: [up("sh_" + s, t), elbow2(s, t), rt("ha_" + s, psi2(t))])
    sc.poly("r", lambda t: [rt_lean((160, 56), lam(t)), RT_PIV])
    rt_legs(sc)
    sc.cross()
    top_label(sc, "身體往旁邊倒")
    sc.text("頭沒跟著轉", 112, 30, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：上身直立，頭和胸一起轉")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"abductor": abductor, "hip_thrust": hip_thrust, "rotary_torso": rotary_torso}
