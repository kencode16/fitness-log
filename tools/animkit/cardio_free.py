"""不靠機台的兩種有氧動畫：游泳自由式（swim）、跳繩（jump_rope）。

- swim：側面看，人往右游。手臂用 3D 算（x 往前、y 往下、z 往看的人這邊）再投影成側面：手從水面上移回前面時，
  手肘是抬高又往外的，2D 平面折不出這個姿勢，所以上臂、前臂在畫面上會稍微變短（透視縮短），3D 裡的長度固定。
  腿和身體是平面的，長度固定。
- jump_rope：正確動畫和錯誤②是正面看（繩子才看得出是一圈），用同一組 3D 座標投影，鏡頭比人高一點點；
  膝蓋是朝看的人彎，正面的大腿、小腿會變短，所以右邊另外附一張「側面看」的小圖。錯誤①整張改側面看。
"""
import math

from .cardio_core import conveyor, phase, rot, slow_label
from .core import (DUR, GRAY_TEXT, RED, STY, TIMES, Scene, add, ghost_caption, ik, lerp, lerp2, top_label,
                   view_label)
from .ground import ik3

MACHINE = "#5b6470"
SKIN = "#eef0f3"
# 紅色的繩子（跳繩錯誤②拖在地上那段）：跟 "r" 同一個紅，細一點才看得出折來折去。只有這個模組用。
STY["rope_r"] = f'stroke="{RED}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" fill="none"'


# ───────────────────────── 小工具 ─────────────────────────
def spline(keys, u, period=None):
    """通過 keys＝[(時間, 值或座標), …] 的平滑曲線（Catmull-Rom）；period 有給就是頭尾相接的循環。"""
    ks = [(k, v if isinstance(v, tuple) else (v,)) for k, v in keys]
    if period:
        u %= period
        ks = ([(k - period, v) for k, v in ks] + ks + [(k + period, v) for k, v in ks])
    i = max(j for j in range(len(ks) - 1) if ks[j][0] <= u + 1e-9)
    (t1, p1), (t2, p2) = ks[i], ks[i + 1]
    t0, p0 = ks[i - 1] if i > 0 else (2 * t1 - t2, p1)
    t3, p3 = ks[i + 2] if i + 2 < len(ks) else (2 * t2 - t1, p2)
    h = t2 - t1
    s = (u - t1) / h
    out = []
    for a, b, c, d in zip(p0, p1, p2, p3):
        m1, m2 = (c - a) / (t2 - t0) * h, (d - b) / (t3 - t1) * h
        out.append((2 * s ** 3 - 3 * s * s + 1) * b + (s ** 3 - 2 * s * s + s) * m1
                   + (3 * s * s - 2 * s ** 3) * c + (s ** 3 - s * s) * m2)
    return out[0] if len(out) == 1 else tuple(out)


def windows(test):
    """test(t) 為真的那幾段時間 → 顯示時段 [(開始, 結束), …]（以 0.1 秒為單位）。"""
    wins, a = [], None
    for t in TIMES[:-1]:
        if test(t) and a is None:
            a = t
        if not test(t) and a is not None:
            wins.append((a, t))
            a = None
    if a is not None:
        wins.append((a, DUR + 1))
    return wins


def frozen(fn, wins):
    """只在 wins 顯示的線：看不到的時候停在下次出現的位置（數值重複的格 core 會省掉，檔案小一半）。"""
    def f(t):
        if any(a <= t <= b for a, b in wins):
            return fn(t)
        return fn(min((a for a, _ in wins if a > t), default=wins[0][0]))
    return f


# ───────────────────────── 游泳：自由式（側面，往右游） ─────────────────────────
SHIN, THIGH, TORSO = 37.0, 39.0, 48.0          # 跟 ground.py 同一組身材
UA, FA = 30.0, 28.0
HEAD_R, HEAD_OFF = 12.0, 21.0
SW_SH = (196.0, 96.0)                          # 肩膀（身體中線上）
SW_WATER = 87.0                                # 水面高度：背剛好在水面附近
SW_WAVE = 50.0                                 # 一個波的長度
SW_STROKES, SW_KICKS = 2, 6                    # 6 秒：每隻手划 2 下、每隻腳踢 6 下（兩腳輪流共 12 下）

# 手的路線（肩膀＝原點；x 往前、y 往下、z 往身體外側），0＝手在最前面、一圈回到最前面
SW_HAND = [(0.00, (56.0, 5.0, 2.0)), (0.10, (56.0, 9.0, 2.0)), (0.24, (40.0, 33.0, 3.0)), (0.37, (6.0, 49.0, 2.0)),
           (0.50, (-34.0, 36.0, 4.0)), (0.61, (-52.0, 10.0, 6.0)), (0.70, (-36.0, -8.0, 18.0)),
           (0.78, (0.0, -13.0, 27.0)), (0.86, (28.0, -14.0, 20.0)), (0.93, (46.0, -8.0, 9.0))]


def sw_roll(t, off):
    """身體轉動：這一側的肩膀在手移回前面時最高（-1）、在水下划水時最低（+1）。"""
    return -math.cos(2 * math.pi * (phase(t, SW_STROKES, off) - 0.80))


def sw_arm(t, off):
    """一隻手（肩、肘、手）投影到側面的位置。"""
    base = add(SW_SH, (0.0, 5.0 * sw_roll(t, off)))
    hand = spline(SW_HAND, phase(t, SW_STROKES, off), 1.0)
    e = ik3((0.0, 0.0, 0.0), hand, UA, FA, (0.0, -1.0, 0.6))       # 手肘朝上、朝外
    return [base, add(base, e[:2]), add(base, hand[:2])]


def sw_dir(deg):
    """往後（畫面左邊）指、再往下 deg 度的方向。"""
    a = math.radians(deg)
    return (-math.cos(a), math.sin(a))


def sw_leg(t, hip, off, tilt=0.0):
    """小幅度上下踢：回傳 (膝, 踝, 腳尖)。膝蓋只往後彎（腳跟往上）。"""
    w = 2 * math.pi * phase(t, SW_KICKS, off)
    th = tilt + 3.6 + 5.2 * math.sin(w)
    sh = th - 7.5 - 7.5 * math.cos(w + 0.5)
    knee = add(hip, sw_dir(th), THIGH)
    ankle = add(knee, sw_dir(sh), SHIN)
    return knee, ankle, add(ankle, sw_dir(sh + 6.0 + 9.0 * math.cos(w)), 15.0)


def sw_water(sc, k):
    """水面的波和水裡的短線一起往後移；k＝6 秒移過幾個波。"""
    xs = [8.0 + SW_WAVE / 8 * i for i in range(49)]
    sc.poly("w", lambda t: [(x, SW_WATER + 2.6 * math.sin(2 * math.pi * (x / SW_WAVE + k * t / DUR))) for x in xs])
    for y, x0 in ((158.0, 312.0), (174.0, 287.0)):
        length = 300.0 if x0 > 300 else 250.0
        conveyor(sc, "w", lambda u, y=y, x0=x0: [(x0 - u, y), (x0 - 12.0 - u * 0.9999, y)], length, SW_WAVE, k)


def sw_head(sc):
    head = add(SW_SH, (HEAD_OFF, 1.0))
    sc.dot(SKIN, lambda t: head, HEAD_R)
    sc.dot(MACHINE, lambda t: add(head, (4.0, 7.0)), 2.6)          # 泳鏡：臉朝下


def swim():
    hip = add(SW_SH, (-TORSO, 0.0))
    hip_at = lambda t, off: add(hip, (0.0, 2.5 * sw_roll(t, off)))
    NEAR, FAR = 0.0, 0.5

    sc = Scene("游泳自由式動畫（側面）：身體保持一直線，從髖部帶動身體轉動，兩手輪流往前伸、在水裡往後划，"
               "再從水面上移回前面，雙腳小幅度上下踢水", 2.8)
    sw_water(sc, 6)
    sc.poly("p", lambda t: sw_arm(t, FAR))
    sc.poly("p", lambda t: [hip_at(t, FAR), *sw_leg(t, hip_at(t, FAR), 0.5)])
    sc.poly("p", lambda t: [SW_SH, hip])
    sw_head(sc)
    sc.poly("p", lambda t: [hip_at(t, NEAR), *sw_leg(t, hip_at(t, NEAR), 0.0)])
    sc.poly("t", lambda t: [lerp2(SW_SH, hip, 0.12), lerp2(SW_SH, hip, 0.92)])
    sc.poly("p", lambda t: sw_arm(t, NEAR)[1:])
    sc.poly("t", lambda t: sw_arm(t, NEAR)[:2])
    sc.arrow((272, 96), (292, 96))
    sc.marker(2, lambda t: hip, "身體一直線", 36, 134)
    slow_label(sc)
    correct = sc

    # 錯誤②：髖折下去、腿往下沉，手照樣划，前進變慢
    TILT, FOLD = 16.0, 36.0
    hip2 = add(SW_SH, sw_dir(TILT), TORSO)
    sc = Scene("錯誤示範（側面）：游自由式時軀幹不穩，髖部折下去、兩條腿往下沉，身體斜斜拖在水裡", 2.8)
    sw_water(sc, 3)
    sc.poly("p", lambda t: sw_arm(t, FAR))
    sc.poly("r", lambda t: [hip2, *sw_leg(t, hip2, 0.5, FOLD)])
    sc.poly("p", lambda t: [SW_SH, hip2])
    sw_head(sc)
    sc.poly("r", lambda t: [hip2, *sw_leg(t, hip2, 0.0, FOLD)])
    sc.poly("g", lambda t: [add(SW_SH, (-8.0, 0.0)), add(SW_SH, (-TORSO - THIGH - SHIN - 14.0, 0.0))])
    sc.poly("p", lambda t: sw_arm(t, NEAR))
    sc.cross()
    top_label(sc, "腿往下沉")
    ghost_caption(sc, "灰色虛線＝正確：身體保持一直線")
    return correct, None, sc


# ───────────────────────── 跳繩 ─────────────────────────
# 3D 座標：x 往前（正面看時朝看的人）、y 往下、z 往人的左右；x＝0 是腳踝、z＝0 是身體中線。
# 一圈繩子要從腳下過、又要高過頭頂（錯誤②還要更高），所以人照 ground.py 的比例縮成 0.82 倍才放得下。
# 正面看時膝蓋、手肘朝看的人彎，大腿、小腿、手臂在畫面上會變短（透視縮短），3D 裡的長度固定。
K = 0.82
J_SHIN, J_THIGH, J_TORSO = 37.0 * K, 39.0 * K, 48.0 * K
J_UA, J_FA = 30.0 * K, 28.0 * K
J_HEAD_R, J_HEAD_OFF = 10.0, 17.5
JR_CX = 104.0                                  # 人的中線（三張圖都一樣）
JR_FLOOR = 177.5                               # 腳底那條線的高度（地板畫在 182）
JR_BALL = 10.0 * K                             # 前腳掌的 x
JR_SZ, JR_HZ, JR_W = 13.0, 27.0, 38.0          # 肩、手、握把末端離中線
JR_N, JR_H, JR_AIR = 5, 10.0, 0.2              # 正確：6 秒跳 5 下、離地 10、騰空佔一下的 2 × 0.2
# 腳跟抬起的角度：前腳掌先著地（0.2）→ 腳跟放下（0.38～0.58）→ 踮起來蹬地（0.8）；0＝跳到最高點
JR_PITCH = [(0.0, 26.0), (0.2, 24.0), (0.38, 0.0), (0.58, 0.0), (0.8, 28.0)]
JR_HIP_X = 1.0


def jr_hop(p, h, air, dip):
    """p＝0 是最高點（繩子剛好在腳下）。回傳 (離地高度, 髖比剛落地時低多少)：
    騰空走拋物線；落地後膝蓋彎下去緩衝再蹬起來，速度跟騰空那段接得起來。"""
    q = min(p, 1.0 - p)
    if q < air:
        up = h * (1 - (q / air) ** 2)
        return up, -up
    g = 0.5 - air
    u = (q - air) / g
    return 0.0, dip * (3 * u * u - 2 * u ** 3) + 2 * h / air * g * (u - 2 * u * u + u ** 3)


def jr_foot(lift, pitch):
    """側面的腳：回傳 (踝, [腳跟, 前腳掌, 腳尖])，以前腳掌為支點抬腳跟。"""
    ball = (JR_BALL, JR_FLOOR - lift)
    turn = lambda q: rot(add(ball, q), ball, pitch)
    toe = rot(add(ball, (5.0, 0.0)), ball, min(1.0, lift / 6.0) * pitch * 0.6)
    return turn((-JR_BALL, -2.5)), [turn((-JR_BALL - 3.5, 0.0)), ball, toe]


JR_TD_HIP = jr_foot(0.0, 24.0)[0][1] - 0.975 * (J_THIGH + J_SHIN)     # 剛落地時髖的高度：腿幾乎伸直、膝蓋已經微彎


def jr_body(hip, ankle, foot, lean=4.0):
    """側面的姿勢：腳、膝、髖、肩、頭。"""
    up = (math.sin(math.radians(lean)), -math.cos(math.radians(lean)))
    sh = add(hip, up, J_TORSO)
    return {"foot": foot, "ankle": ankle, "knee": ik(hip, ankle, J_THIGH, J_SHIN, -1), "hip": hip, "sh": sh,
            "head": add(sh, up, J_HEAD_OFF)}


def jr_pose_at(lift, drop, pitch):
    ankle, foot = jr_foot(lift, max(0.0, pitch))
    return jr_body((JR_HIP_X, JR_TD_HIP + drop), ankle, foot)


def jr_pose(t):
    p = phase(t, JR_N)
    return jr_pose_at(*jr_hop(p, JR_H, JR_AIR, 9.0), spline(JR_PITCH, p, 1.0))


def jr_arm(sh, psi):
    """一隻手（z 為正的那邊）：肩、肘、手、握把末端。手臂靠近身體、手肘微彎，手跟著繩子轉小圈。"""
    a = math.radians(psi)
    s3 = (sh[0], sh[1], JR_SZ)
    h3 = (sh[0] + 12.0 + 2.2 * math.sin(a), sh[1] + 39.0 - 2.2 * math.cos(a), JR_HZ)
    return s3, ik3(s3, h3, J_UA, J_FA, (-1.0, 0.0, 0.35)), h3, (h3[0], h3[1], JR_W)


# 正確繩長：跳到最高點時，繩子剛好在腳底下面、貼近地板。算出來繩子加兩個握把約 214，
# 站在繩子中間拉起來兩邊各約 107，腳底到腋下約 102，差不多就是「拉到腋下」的長度。
JR_R = 179.0 - jr_arm(jr_pose(0.0)["sh"], 180.0)[3][1]
JR_R_LONG = 1.42 * JR_R                        # 錯誤②：太長


def jr_rope_pt(end, psi, r, ang, bulge=0.0, power=2.6):
    """繩子上的一點（ang 0～180 度＝從一個握把到另一個握把）：兩個握把末端之間的 U 形，整圈繞握把轉。
    psi：0＝頭頂上、90＝身體前面、180＝腳下、270＝身體後面。"""
    a, c, s = math.radians(psi), math.cos(math.radians(ang)), max(0.0, math.sin(math.radians(ang)))
    z = math.copysign(abs(c) ** (2 / power), c)
    d = r * s ** (2 / power)
    return (end[0] + d * math.sin(a), end[1] - d * math.cos(a), z * (JR_W + bulge * math.sin(math.pi * min(1.0, d / r))))


def jr_rope(end, psi, r, n=20):
    return [jr_rope_pt(end, psi, r, 180.0 * i / n) for i in range(n + 1)]


def jr_front(p):
    """正面看的投影：越靠近看的人（x 越大）越大一點、低一點（鏡頭比人高一點點）。"""
    return (JR_CX + p[2] * (1 + p[0] / 500.0), p[1] + 0.13 * p[0])


def jr_front_body(sc, pose, psi, calf="t"):
    at = lambda q, z: jr_front((q[0], q[1], z))
    for s in (-1, 1):
        sc.poly("p", lambda t, s=s: [at(pose(t)["hip"], s * 6.5), at(pose(t)["knee"], s * 8.0),
                                     at(pose(t)["ankle"], s * 7.0)])
        sc.poly("p", lambda t, s=s: [at(pose(t)["ankle"], s * 7.0), at(pose(t)["foot"][1], s * 8.0),
                                     at(pose(t)["foot"][2], s * 8.5)])
        if calf != "p":
            sc.poly(calf, lambda t, s=s: [at(lerp2(pose(t)["knee"], pose(t)["ankle"], 0.1), s * 7.9),
                                          at(lerp2(pose(t)["knee"], pose(t)["ankle"], 0.8), s * 7.2)])
    sc.poly("p", lambda t: [at(pose(t)["hip"], -6.5), at(pose(t)["hip"], 6.5)])
    sc.poly("p", lambda t: [at(pose(t)["hip"], 0.0), at(pose(t)["sh"], 0.0)])
    sc.poly("p", lambda t: [at(pose(t)["sh"], -JR_SZ), at(pose(t)["sh"], JR_SZ)])
    sc.dot(SKIN, lambda t: at(pose(t)["head"], 0.0), J_HEAD_R)
    for s in (-1, 1):
        def arm(t, s=s):
            return [jr_front((q[0], q[1], s * q[2])) for q in jr_arm(pose(t)["sh"], psi(t))]
        sc.poly("m", lambda t, f=arm: f(t)[2:])
        sc.poly("p", lambda t, f=arm: f(t)[:3])


def jr_inset(sc, pose):
    """右下「側面看」小圖：只畫腿，看得到前腳掌先著地、膝蓋微彎、腳跟再落下。跟主圖同一組座標、一樣大。"""
    x0, y0, x1, y1 = 212.0, 94.0, 308.0, 190.0
    sc.poly("c", lambda t: [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
    sc.text("側面看", x0 + 7, y0 + 16, GRAY_TEXT, size=12, weight=600)
    sc.poly("f", lambda t: [(x0 + 14, 182), (x1 - 14, 182)])
    at = lambda q: (268.0 + q[0], q[1])
    sc.poly("p", lambda t: [at(pose(t)["hip"]), at(pose(t)["knee"]), at(pose(t)["ankle"])])
    sc.poly("p", lambda t: [at(q) for q in pose(t)["foot"]])
    sc.poly("t", lambda t: [at(lerp2(pose(t)["knee"], pose(t)["ankle"], 0.1)),
                            at(lerp2(pose(t)["knee"], pose(t)["ankle"], 0.8))])
    return at


def jump_rope():
    pose = jr_pose
    psi = lambda t: 360.0 * phase(t, JR_N, 0.5)
    rope = lambda t: [jr_front(q) for q in jr_rope(jr_arm(pose(t)["sh"], psi(t))[3], psi(t), JR_R)]

    # 正確（正面看，右下小圖是側面）
    sc = Scene("跳繩動畫（正面，右下小圖是側面的腿）：挺胸、手臂靠近身體、手肘微彎，用手帶動繩子，雙腳一起輕輕跳起，"
               "繩子剛好從腳下過，前腳掌先著地、膝蓋微彎，再讓腳跟落下", 0.6)
    sc.poly("f", lambda t: [(40, 182), (170, 182)])
    back, ahead = windows(lambda t: psi(t) >= 180.0 - 1e-6), windows(lambda t: psi(t) < 180.0 - 1e-6)
    sc.poly("o", frozen(rope, back), win=back)                              # 繩子在身體後面的時候先畫
    jr_front_body(sc, pose, psi)
    sc.poly("o", frozen(rope, ahead), win=ahead)                            # 在身體前面的時候後畫
    at = jr_inset(sc, pose)
    sc.marker(1, lambda t: at(pose(t)["knee"]), "落地輕、膝微彎", 204, 84)
    sc.marker(2, lambda t: jr_front(jr_arm(pose(t)["sh"], psi(t))[2]), "繩長到腋下", 204, 44)
    slow_label(sc)
    return sc, jr_wrong_stiff(), jr_wrong_long()


def jr_wrong_stiff():
    """錯誤①（側面看）：跳得很高、膝蓋打直，整個腳掌平平砸到地上。6 秒跳 4 下。"""
    N, H, AIR = 4, 34.0, 4 / 15                               # 落地在每一下的第 0.4 秒
    leg = J_THIGH + J_SHIN

    def pose(t):
        lift = jr_hop(phase(t, N), H, AIR, 0.0)[0]
        ankle, foot = jr_foot(lift, 0.0)
        return jr_body(add(ankle, (0.0, -leg)), ankle, foot, 3.0)

    psi = lambda t: 360.0 * phase(t, N, 0.5)
    # 側面稍微斜一點看（z 往看的人那邊＝往右下移一點），繩子才看得出是一圈、不是一條直線
    side = lambda q: (JR_CX + q[0] + 0.26 * q[2], q[1] + 0.10 * q[2])
    rope = lambda t: [side(q) for q in jr_rope(jr_arm(pose(t)["sh"], psi(t))[3], psi(t), JR_R)]
    flat = lambda q, z=0.0: side((q[0], q[1], z))
    good = jr_pose(0.6)

    sc = Scene("錯誤示範（側面）：跳繩跳得太高、膝蓋打直，整個腳掌重重砸到地上", 0.6)
    sc.poly("f", lambda t: [(25, 182), (205, 182)])

    def arm(t, s):
        return [side((q[0], q[1], s * q[2])) for q in jr_arm(pose(t)["sh"], psi(t))]

    sc.poly("o", lambda t: rope(t)[10:])                                    # 繩子遠的那一半
    sc.poly("m", lambda t: arm(t, -1)[2:])
    sc.poly("p", lambda t: arm(t, -1)[:3])
    for z in (-7.0, 7.0):
        sc.poly("r", lambda t, z=z: [flat(pose(t)[k], z) for k in ("hip", "knee", "ankle")])
        sc.poly("r", lambda t, z=z: [flat(q, z) for q in pose(t)["foot"]])
    sc.poly("g", lambda t: [flat(good[k]) for k in ("hip", "knee", "ankle")],            # 踩在地上時才跟正確的腿比
            win=windows(lambda t: AIR <= phase(t, N) + 1e-9 and phase(t, N) <= 1 - AIR))
    sc.poly("p", lambda t: [flat(pose(t)["hip"]), flat(pose(t)["sh"])])
    sc.dot(SKIN, lambda t: flat(pose(t)["head"]), J_HEAD_R)
    sc.poly("m", lambda t: arm(t, 1)[2:])
    sc.poly("p", lambda t: arm(t, 1)[:3])
    sc.poly("o", lambda t: rope(t)[:11])                                    # 繩子近的那一半

    # 落地那一下：腳兩邊的紅色短線
    hit = [(round(DUR / N * i + 0.4, 2), round(DUR / N * i + 0.8, 2)) for i in range(N)]
    for s, x in ((-1, JR_CX - 12.0), (1, JR_CX + 23.0)):
        for deg, d0 in ((8.0, 6.0), (42.0, 7.0), (75.0, 9.0)):
            u = (s * math.cos(math.radians(deg)), -math.sin(math.radians(deg)))
            p, q = add((x, 176.0), u, d0), add((x, 176.0), u, d0 + 13.0)
            sc.items.append(("polygon", (RED, [p, add(q, (-u[1], u[0]), 2.2), add(q, (-u[1], u[0]), -2.2)]), hit))
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "落地太重")
    sc.text("膝蓋沒彎", 216, 146, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確：膝蓋微彎，輕輕落地")
    return sc


def jr_wrong_long():
    """錯誤②（正面看）：繩子太長。3 秒一輪：高高繞過頭頂 → 打到腳前面的地板、折成一團纏住腳 → 跳起來才拖過去。"""
    PSI = [(0.0, 262.0), (0.6, 360.0), (1.0, 446.0), (1.3, 506.0), (1.6, 516.0), (2.1, 519.0), (2.4, 540.0),
           (2.7, 578.0)]

    def psi(t):
        u = t % 3.0
        # 一輪轉一整圈：頭尾各補一點，接起來才平順
        ks = [(k - 3.0, v - 360.0) for k, v in PSI[-2:]] + PSI + [(k + 3.0, v + 360.0) for k, v in PSI[:2]]
        return spline(ks, u)

    def pose(t):
        # 先站著等繩子轉過頭頂，再連跳兩下（第 1.2、2.4 秒最高）：第一下被繩子卡住、第二下才跳過去
        p = max(0.5, (t % 3.0) / 1.2) % 1.0
        return jr_pose_at(*jr_hop(p, JR_H, JR_AIR, 9.0), spline(JR_PITCH, p, 1.0))

    end = lambda t: jr_arm(pose(t)["sh"], psi(t))[3]
    LOW = 178.0

    def rope_pt(t, ang):
        """超過地板的那段改成在地上左右折來折去。"""
        x, y, z = jr_rope_pt(end(t), psi(t), JR_R_LONG, ang, 12.0)
        k = max(0.0, min(1.0, (y - LOW) / 16.0))
        w = math.radians(ang - 90.0) * 6.0
        x = lerp(x, max(-10.0, min(10.0, x)), min(1.0, 3 * k))
        u, v = jr_front((x, min(y, LOW) - k * 6.5 * (1 - math.cos(2 * w)), z * (1 - 0.2 * k) + k * 8.5 * math.sin(2 * w)))
        return u, min(v, 183.0)                                 # 不要蓋到最下面的說明文字

    def drag(t):
        """拖在地上的那段佔中間左右各幾度（0＝沒有碰到地）。"""
        low = lambda a: jr_rope_pt(end(t), psi(t), JR_R_LONG, 90.0 - a, 12.0)[1] - LOW
        if low(0.0) <= 0:
            return 0.0
        a, b = 0.0, 90.0
        for _ in range(40):
            a, b = ((a + b) / 2, b) if low((a + b) / 2) > 0 else (a, (a + b) / 2)
        return a

    left = lambda t: [rope_pt(t, (90.0 - drag(t)) * i / 11) for i in range(12)]
    right = lambda t: [rope_pt(t, 180.0 - (90.0 - drag(t)) * i / 11) for i in range(12)]
    mid = lambda t: [rope_pt(t, 90.0 + drag(t) * (i / 16 - 1)) for i in range(33)]
    front = lambda t: psi(t) % 360.0 < 180.0 - 1e-6

    def draw_rope(ahead):
        """ahead＝畫繩子在身體前面的那些時候；拖在地上的那段畫紅色。"""
        up = windows(lambda t: front(t) == ahead)
        # 提早 0.1 秒出現（那時還縮成一點），碰到地板時灰繩和紅繩之間才不會空一段
        low = windows(lambda t: front(t) == ahead and (drag(t) > 0 or drag(t + 0.1) > 0))
        for side in (left, right):
            sc.poly("o", frozen(side, up), win=up)
        sc.poly("rope_r", frozen(mid, low), win=low)

    good_end = jr_arm(jr_pose(0.6)["sh"], 0.0)[3]
    good = [jr_front(q) for q in jr_rope(good_end, 0.0, JR_R)]

    sc = Scene("錯誤示範（正面）：跳繩的繩子太長，過頭頂時太高，到腳邊拖在地上折成一團、纏住腳", 1.8)
    sc.poly("f", lambda t: [(25, 182), (185, 182)])
    sc.poly("g", lambda t: good)
    draw_rope(False)
    jr_front_body(sc, pose, psi, calf="p")
    draw_rope(True)
    sc.cross()
    top_label(sc, "繩子太長")
    sc.text("拖地、纏到腳", 196, 160, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確繩長（握把拉到腋下）")
    return sc


BUILDERS = {"swim": swim, "jump_rope": jump_rope}
