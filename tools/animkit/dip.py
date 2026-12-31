"""輔助撐體的動畫（assist_dip）：跟輔助引體向上同一台機器的另一種用法。

側面看、人面向右。膝蓋跪在會升降的輔助墊上，雙手撐在身體旁邊的水平短握把上（側面看兩隻手重疊，畫近的一隻）。
人的比例照 pull.py 輔助引體的比例（原圖的 0.9 倍），跪墊的支臂繞同一個轉軸轉。
手肘用 ik() 反算；膝蓋也用 ik() 反算（同時滿足「大腿長度固定」和「跪墊支臂長度固定」），所以墊子一直貼著膝蓋和小腿。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ghost_caption, ik, lerp, lerp2,
                   phase_labels, prog, top_label)
from .pull import AP_PIVOT, MCOL, SKIN, keyframes

K = 0.9
UA, FA = 33.0 * K, 31.0 * K
TORSO, THIGH, SHIN = 60.0 * K, 36.0 * K, 46.0 * K
HEAD_R, HEAD_OFF = 13.0 * K, 22.0 * K

HAND = (134.0, 90.0)              # 手掌撐在握把上面，全程不動
GRIP_Y = 95.5                     # 握把中心高度（手在握把上緣）
PIVOT = AP_PIVOT                  # 跪墊支臂的轉軸（跟輔助引體同一點）

# 肩膀相對於手的位置：撐到頂（手臂快伸直、留一點彎）、最低（上臂跟地面平行）、下得太深（錯誤示範①）
SH_TOP = (14.0, -54.0)
SH_LOW = (18.0, -26.4)
SH_DEEP = (25.0, -8.5)
LEAN_TOP, LEAN_LOW = 5.0, 9.0     # 上身微微往前傾的角度（度）

PAD_FRONT, PAD_DOWN = 9.0, 9.5    # 跪墊右端在膝蓋前面 9、下面 9.5
PAD_LEN = 60.0 * K
KNEE_REST_X = 142.0
LEVER = PIVOT[0] - (KNEE_REST_X + PAD_FRONT)      # 支臂長度（固定）


def up_dir(deg):
    """往上的方向，往前（畫面右邊）傾 deg 度。"""
    a = math.radians(deg)
    return (math.sin(a), -math.cos(a))


def spine(hip, lean, bend, n=16):
    """背：從髖往上，總長固定；bend＞0＝上背往前拱（下面 1/3 直，上面 2/3 慢慢彎）。"""
    p, out = hip, [hip]
    for i in range(n):
        f = max(0.0, ((i + 0.5) / n - 0.33) / 0.67)
        p = add(p, up_dir(lean + bend * f), TORSO / n)
        out.append(p)
    return out


def pose(z):
    """z：1＝撐到頂、0＝最低（上臂跟地面平行）、-1＝下得太深（肩膀往前掉、上背拱）。"""
    if z >= 0:
        off, lean, bend = lerp2(SH_LOW, SH_TOP, z), lerp(LEAN_LOW, LEAN_TOP, z), 0.0
    else:
        off, lean, bend = lerp2(SH_LOW, SH_DEEP, -z), lerp(LEAN_LOW, -4.0, -z), 80.0 * -z
    sh = add(HAND, off)
    # 背的形狀先從原點算，再整條搬到肩膀的位置
    rel = spine((0.0, 0.0), lean, bend)
    hip = add(sh, rel[-1], -1)
    back = [add(hip, p) for p in rel]
    # 膝蓋：離髖一個大腿長、離（轉軸－墊子偏移）一個支臂長
    knee = ik(hip, (PIVOT[0] - PAD_FRONT, PIVOT[1] - PAD_DOWN), THIGH, LEVER, +1)
    return {
        "sh": sh, "hip": hip, "back": back, "knee": knee,
        "foot": add(knee, (-math.sqrt(SHIN ** 2 - 1.8 ** 2), 1.8)),
        "elbow": ik(sh, HAND, UA, FA, +1),
        "head": add(sh, up_dir(lean + bend * 0.55), HEAD_OFF),
        "pad": add(knee, (PAD_FRONT, PAD_DOWN)),
        "lean": lean,
    }


def machine(sc, z_fn):
    pad = lambda t: pose(z_fn(t))["pad"]
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(HAND[0], GRIP_Y), (PIVOT[0], GRIP_Y), (PIVOT[0], 182)])       # 機架：伸到身體旁邊的橫桿、立柱
    sc.poly("m", lambda t: [(HAND[0] - 16, GRIP_Y), (HAND[0] + 9, GRIP_Y)])            # 握把
    sc.poly("f", lambda t: [pad(t), PIVOT])                                            # 跪墊支臂
    sc.dot(MCOL, lambda t: PIVOT, 6)
    sc.poly("m", lambda t: [add(pad(t), (-PAD_LEN, 0)), pad(t)])                       # 跪墊


def chest(p, n=8):
    """胸口：貼在上身前側（畫面右邊）的一小段弧線。"""
    u = up_dir(p["lean"])
    front = (-u[1], u[0])
    out = []
    for i in range(n + 1):
        s = i / n
        out.append(add(add(p["hip"], u, TORSO * lerp(0.50, 0.86, s)), front, 3.0 + 4.0 * math.sin(math.pi * s)))
    return out


def assist_dip():
    # 正確
    p = lambda t: pose(prog(t))
    sc = Scene("輔助撐體動畫：膝蓋跪在輔助墊上、雙手撐在兩側握把，撐上來 2 秒到手臂快伸直、停 1 秒、"
               "手肘往後彎慢慢往下 3 秒到上臂跟地面平行", still=0.9)
    machine(sc, prog)
    sc.dot(SKIN, lambda t: p(t)["head"], HEAD_R)
    sc.poly("t", lambda t: chest(p(t)))
    sc.poly("p", lambda t: [p(t)["sh"], p(t)["hip"], p(t)["knee"], p(t)["foot"]])
    sc.poly("p", lambda t: [p(t)["elbow"], HAND])
    sc.poly("t", lambda t: [p(t)["sh"], p(t)["elbow"]])
    sc.arrow((84, 134), (84, 102), win=W_PUSH)
    sc.arrow((84, 102), (84, 134), win=W_BACK)
    phase_labels(sc, 14, 34, "撐上來 2 秒", "慢慢往下 3 秒")
    sc.marker(1, lambda t: p(t)["sh"], "肩膀不往前掉", 176, 62)
    # ② 的紅點往手肘外側移 4，才不會把黃色的上臂蓋掉太多
    sc.marker(2, lambda t: lerp2(p(t)["sh"], p(t)["elbow"], 1 + 4 / UA), "手肘往後彎", 104, 72, anchor="end")
    correct = sc

    # 錯誤①：下得太深（最低點停 2 秒：5.0 秒到底，停到下一圈的 1.0 秒）
    z1 = keyframes([(0.0, -1.0), (1.0, -1.0), (2.7, 1.0), (3.2, 1.0), (5.0, -1.0), (6.0, -1.0)])
    p1 = lambda t: pose(z1(t))
    deep = [(0.0, 1.85), (4.1, 7.0)]          # 肩膀低過「該停的位置」的那段：紅色只在這時候出現
    ok = pose(0.0)
    sc = Scene("錯誤示範：輔助撐體下得太深，肩膀低於手肘很多、往前掉，上背拱起來", still=0.0)
    machine(sc, z1)
    sc.dot(SKIN, lambda t: p1(t)["head"], HEAD_R)
    sc.poly("p", lambda t: p1(t)["back"][::-1] + [p1(t)["knee"], p1(t)["foot"]])
    sc.poly("g", lambda t: circle_pts(ok["head"], HEAD_R))
    sc.poly("g", lambda t: [ok["sh"], ok["elbow"], HAND])
    sc.poly("p", lambda t: [p1(t)["sh"], p1(t)["elbow"], HAND])
    sc.poly("r", lambda t: [p1(t)["sh"], p1(t)["elbow"]], win=deep)
    sc.ring(RED, lambda t: p1(t)["sh"], 10, win=deep)
    sc.cross()
    top_label(sc, "下得太深")
    ghost_caption(sc, "灰色虛線＝該停的位置（上臂跟地面平行）")
    wrong1 = sc

    # 錯誤②：只撐到一半就往下
    z2 = lambda t: 0.42 * prog(t)
    p2 = lambda t: pose(z2(t))
    top = pose(1.0)
    sc = Scene("錯誤示範：輔助撐體只撐到一半，手肘還彎很多就往下", still=PUSH + HOLD / 2)
    machine(sc, z2)
    sc.dot(SKIN, lambda t: p2(t)["head"], HEAD_R)
    sc.poly("p", lambda t: [p2(t)["sh"], p2(t)["hip"], p2(t)["knee"], p2(t)["foot"]])
    sc.poly("g", lambda t: circle_pts(top["head"], HEAD_R))
    sc.poly("g", lambda t: [top["sh"], top["elbow"], HAND])
    sc.poly("r", lambda t: [p2(t)["sh"], p2(t)["elbow"], HAND])
    sc.cross()
    top_label(sc, "只撐一半")
    ghost_caption(sc, "灰色虛線＝正確：撐到手臂快伸直")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"assist_dip": assist_dip}
