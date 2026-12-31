"""壺鈴擺盪的動畫（kettlebell_swing），12-31 畫（v1.7.0）。

側面看、人面向右、雙腳不動。擺盪是連續動作：6 秒做 2 次（一次 3 秒，放慢示範），不用 prog、phase_labels。
姿勢全部由「手臂跟垂直線的夾角」推出來：手臂像鐘擺（兩端慢、中間快），落到上臂快碰到身體時才開始彎髖，
所以壺鈴經過大腿前面時，髖剛好差不多伸直。小腿、大腿、上身、手臂都用角度算，長度自然固定。

兩手握同一個壺鈴、側面看重疊，只畫近的那條手臂。壺鈴從兩腿中間過去：遠的腿 → 壺鈴 → 近的腿，依序往上疊。
遠的腿整條往右移一點（KB_FAR），不然兩條腿會完全疊在一起。
"""
import math

from .cardio_core import phase, slow_label
from .core import DUR, RED, Scene, add, circle_pts, ghost_caption, lerp, lerp2, top_label
from .ground import HEAD_OFF, HEAD_R, SHIN, SKIN, THIGH, TORSO, glute_arc, up_dir

METAL = "#5b6470"                    # 跟機台同色
KB_N = 2                             # 6 秒擺幾次
KB_ANKLE = (148.0, 172.0)
KB_FOOT = [(141.0, 176.5), (170.0, 176.5)]
KB_FAR = (8.0, -2.0)                 # 遠的那條腿移多少
KB_ARM = 56.0                        # 手臂全程伸直：肩到手
KB_BALL, KB_R = 21.0, 10.0           # 壺鈴球心離手多遠、球的半徑
KB_LOW, KB_TOP = -57.0, 97.0         # 手臂角度（0＝垂直往下、90＝水平往前）：擺到最後面、最高
KB_LEAN = 79.0                       # 彎髖到底時上身往前倒幾度（90＝跟地面平行）


# ───────────────────────── 姿勢 ─────────────────────────
def kb_arm_angle(p, low=KB_LOW, top=KB_TOP):
    """p＝一次擺盪走到哪（0～1）：0 往下經過大腿前面、0.25 擺到最後面、0.5 往上經過大腿前面、0.75 最高。"""
    return (low + top) / 2 - (top - low) / 2 * math.cos(2 * math.pi * (p - 0.25))


def kb_hinge(p):
    """彎髖幾成（0＝站直、1＝到底）：上臂快碰到身體才開始彎；往上時髖比壺鈴早一點點伸直。"""
    gap = 22.0 + 3.0 * math.cos(2 * math.pi * p)          # 上臂離上身幾度時算「碰到」
    s = 7.0                                               # 接上去的那一下修圓，不要突然轉速
    return s * math.log1p(math.exp((gap - kb_arm_angle(p)) / s)) / KB_LEAN


def kb_leg(shin, thigh):
    """小腿往前斜 shin 度、大腿往後倒 thigh 度，回傳 (髖, 膝)。"""
    a, b = math.radians(shin), math.radians(thigh)
    knee = add(KB_ANKLE, (math.sin(a), -math.cos(a)), SHIN)
    return add(knee, (-math.sin(b), -math.cos(b)), THIGH), knee


def kb_spine(hip, lean, curl, n=16):
    """上身線（總長固定）：髖到肩的方向往前倒 lean 度，中間平均彎 curl 度（往背後凸）。"""
    ps = [hip]
    for i in range(n):
        ps.append(add(ps[-1], up_dir(lean + curl * ((i + 0.5) / n - 0.5)), TORSO / n))
    return ps


def kb_pose(shin, thigh, lean, arm, curl=0.0):
    hip, knee = kb_leg(shin, thigh)
    spine = kb_spine(hip, lean, curl)
    sh = spine[-1]
    a = math.radians(arm)
    d = (math.sin(a), math.cos(a))
    return {"hip": hip, "knee": knee, "spine": spine, "sh": sh, "d": d, "hand": add(sh, d, KB_ARM),
            "ball": add(sh, d, KB_ARM + KB_BALL), "head": add(sh, up_dir((lean + curl / 2) * 0.8), HEAD_OFF)}


def kb_swing(p, low=KB_LOW, top=KB_TOP, round_back=0.0):
    """正確的擺盪；round_back＝彎髖到底時背彎成圓的幾度（錯誤①用）。"""
    h = kb_hinge(p)
    curl = round_back * h
    return kb_pose(lerp(4, 2, h), lerp(5, 27, h), KB_LEAN * h + 0.13 * curl, kb_arm_angle(p, low, top), curl)


def kb_far_leg(q):
    """遠的腿：近的腿整條平移（一樣長）；大腿最上面一小段被骨盆擋住，改接到近的髖，才不會在旁邊凸出一塊。"""
    hip, knee, ankle = (add(p, KB_FAR) for p in (q["hip"], q["knee"], KB_ANKLE))
    return [q["hip"], lerp2(hip, knee, 0.18), knee, ankle]


def kb_handle(q):
    """提把：從球的兩側往上、繞過手的弧形，朝手的方向跟著手臂轉。"""
    d, n = q["d"], (-q["d"][1], q["d"][0])
    half = [(7.5, 14.0), (8.5, 6.5), (6.8, 1.8), (2.8, -0.8)]
    pts = [(-x, y) for x, y in half] + [(x, y) for x, y in reversed(half)]
    return [add(add(q["hand"], d, y), n, x) for x, y in pts]


# ───────────────────────── 畫圖 ─────────────────────────
def kb_scene(label, still, pose_fn, thigh="t", glute="t", back="p", under=None):
    """由後往前：地板、遠的腿、（灰虛線）、頭、上身、壺鈴和手臂、近的腿。"""
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("p", lambda t: kb_far_leg(pose_fn(t)))
    sc.poly("p", lambda t: [add(p, KB_FAR) for p in KB_FOOT])
    if under:
        under(sc)
    sc.dot(SKIN, lambda t: pose_fn(t)["head"], HEAD_R)
    sc.poly(back, lambda t: pose_fn(t)["spine"])
    sc.poly("o", lambda t: kb_handle(pose_fn(t)))
    sc.dot(METAL, lambda t: pose_fn(t)["ball"], KB_R)
    sc.poly("p", lambda t: [pose_fn(t)["sh"], pose_fn(t)["hand"]])
    sc.poly("p", lambda t: [pose_fn(t)["knee"], KB_ANKLE])
    sc.poly("p", lambda t: KB_FOOT)
    if glute:
        sc.poly(glute, lambda t: glute_arc(pose_fn(t)["sh"], pose_fn(t)["hip"], pose_fn(t)["knee"]))
    sc.poly(thigh, lambda t: [pose_fn(t)["hip"], pose_fn(t)["knee"]])
    return sc


def kb_wins(a, b):
    """每次擺盪的第 a～b 秒顯示（兩次都顯示）。"""
    n = DUR / KB_N
    return [(round(i * n + a, 3), round(i * n + b, 3)) for i in range(KB_N)]


def kb_slow_low(t, k=0.5):
    """錯誤示範用的相位：擺到最後面（最低點）那一段放慢，看得比較清楚；一圈的時間不變。"""
    x = 2 * math.pi * (phase(t, KB_N) - 0.25)
    return (x - k * math.sin(x)) / (2 * math.pi) + 0.25


def kettlebell_swing():
    # 正確
    pose = lambda t: kb_swing(phase(t, KB_N))
    sc = kb_scene("壺鈴擺盪動畫（側面，放慢示範）：背打直、膝蓋微彎，屁股往後推讓壺鈴擺到兩腿之間，"
                  "髖和膝蓋一起伸直，把壺鈴往前往上帶到肩膀和眼睛之間", 1.8, pose)
    slow_label(sc)
    sc.arrow((92, 134), (68, 134), win=kb_wins(0.0, 0.8))                              # 屁股往後推
    c, r = pose(2.25)["sh"], KB_ARM + KB_BALL + KB_R + 11                              # 壺鈴往前往上（在路線外側的弧線）
    arc = [add(c, (math.sin(a), math.cos(a)), r) for a in (math.radians(38 + 3 * i) for i in range(13))]
    up = kb_wins(0.95, 2.15)
    sc.poly("a", lambda t: arc[:-1], win=up)
    sc.arrow(arc[-2], arc[-1], win=up)
    sc.marker(1, lambda t: lerp2(pose(t)["hip"], pose(t)["sh"], 0.45), "背打直", 98, 80, anchor="end")
    sc.marker(2, lambda t: pose(t)["hip"], "屁股往後推", 98, 116, anchor="end")
    correct = sc

    # 錯誤①：擺到後面時整個背彎成圓的，人被壺鈴拖下去（最低點放慢）
    p1 = kb_slow_low
    pose1 = lambda t: kb_swing(p1(t), low=-64.0, top=88.0, round_back=110.0)
    ok1 = lambda t: kb_swing(p1(t))
    low = kb_wins(0.2, 1.3)                                                            # 站直時虛線會跟背疊在一起，先收起來

    def ghost1(sc):
        sc.poly("g", lambda t: circle_pts(ok1(t)["head"], HEAD_R), win=low)

    sc = kb_scene("錯誤示範：壺鈴往下擺時沒控制住，整個背拱成圓的，人被壺鈴拖下去", 0.75, pose1, thigh="p", glute=None,
                  back="r", under=ghost1)
    sc.poly("g", lambda t: [ok1(t)["hip"], ok1(t)["sh"]], win=low)
    sc.text("背彎成圓的", 104, 88, RED, size=14, anchor="end", win=low)
    sc.cross()
    top_label(sc, "背拱起來")
    ghost_caption(sc, "灰色虛線＝正確：背打直，控制得住再加重")
    wrong1 = sc

    # 錯誤②：上身直立、一直蹲下站起，壺鈴只在身體前面上下移動
    def squat(t):
        return 0.5 + 0.5 * math.cos(2 * math.pi * (kb_slow_low(t, 0.35) - 0.25))      # 1＝蹲到底

    pose2 = lambda t: kb_pose(lerp(4, 36, squat(t)), lerp(5, 86, squat(t)), lerp(0, 14, squat(t)), lerp(60, 42, squat(t)))
    ok2 = lambda t: kb_pose(lerp(4, 2, squat(t)), lerp(5, 27, squat(t)), KB_LEAN * squat(t), 0.0)

    sc = kb_scene("錯誤示範：壺鈴擺盪做成深蹲，上身直立、一直蹲下站起，屁股沒有往後推", 0.75, pose2, thigh="r", glute=None)
    sc.dot(RED, lambda t: pose2(t)["knee"], 6)
    # 虛線畫在人上面，才看得到上身和膝蓋差多少
    sc.poly("g", lambda t: [KB_ANKLE, ok2(t)["knee"], ok2(t)["hip"], ok2(t)["sh"]], win=low)
    sc.poly("g", lambda t: circle_pts(ok2(t)["head"], HEAD_R), win=low)
    sc.text("膝蓋彎太多", 218, 136, RED, size=14, win=low)
    sc.cross()
    top_label(sc, "做成深蹲")
    ghost_caption(sc, "灰色虛線＝正確：膝蓋微彎，屁股往後推")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"kettlebell_swing": kettlebell_swing}
