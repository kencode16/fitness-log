"""輔助北歐腿彎舉、臀腿挺身、反向挺髖的動畫（nordic_curl、glute_ham、reverse_hyper），12-31 畫。

三種都是側面看，每一節（大腿、小腿、上身、手臂）長度全程固定。怎麼分得出來：
- 輔助北歐腿彎舉：人跪在地上的墊子上，手握一支會跟著身體走的輔助槓桿（下面有支撐桿往上頂）。
- 臀腿挺身：人在架高的機器上（GHD），小腿後面有踏板和兩個滾輪，大腿靠圓弧墊，雙手抱胸。
- 反向挺髖：人臉朝左趴在高平台上，動的是腿；腳踝的滾輪接到掛著配重片的擺臂。
機台怎麼跟著動：
- 北歐：槓桿長度固定、轉軸在膝蓋前面，握把一直在身體前方固定的距離（會沿著身體滑一點，手肘跟著彎）；
  支撐桿是伸縮的，長度會變（套筒固定長、裡面的桿子伸縮）。
- 臀腿：腳踝固定在踏板上，大腿貼著圓弧墊滾過去，所以小腿會上下斜約 12 度；快直立時換成膝蓋頂住墊子、不再移動。
- 反向挺髖：擺臂是一整支剛體（轉軸→配重片→腳踝滾輪），轉軸在髖關節右下方；腿和擺臂的圓心差一點，
  所以滾輪會沿著小腿滑幾 px。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp,
                   lerp2, phase_labels, prog, tempo_prog, top_label)

STEEL = "#5b6470"      # 轉軸、滾輪、墊子（跟機台同色）
SKIN = "#eef0f3"


# ───────────────────────── 共用小工具 ─────────────────────────
def unit(e):
    """身體往頭那端的方向；e＝離地面的仰角（0＝往右躺平、90＝直立、超過 90＝往後（左）仰、負＝往下垂）。"""
    r = math.radians(e)
    return (math.cos(r), -math.sin(r))


def front(e):
    """跟身體垂直、胸口那側（人面向右：直立時朝右、躺平時朝下）。"""
    r = math.radians(e)
    return (math.sin(r), math.cos(r))


def at(o, e, along, fwd):
    """以 o 為原點、身體方向 e 的座標（沿身體, 往前）→ 畫面座標。"""
    u, n = unit(e), front(e)
    return (o[0] + u[0] * along + n[0] * fwd, o[1] + u[1] * along + n[1] * fwd)


def chain(base, length, e_fn, n=12):
    """上身鏈條：從 base 接 n 段等長的小段，e_fn(x) 是第 x（0～1）處的方向；總長固定。"""
    out = [base]
    for i in range(n):
        out.append(add(out[-1], unit(e_fn((i + 0.5) / n)), length / n))
    return out


def arc(c, r, e0, e1, n=16):
    """圓弧上的點（角度用仰角）。"""
    return [add(c, unit(lerp(e0, e1, i / n)), r) for i in range(n + 1)]


def arc_arrow(sc, ps, win, sty="a", head=None):
    """弧形箭頭；head 不給＝黃色。"""
    sc.poly(sty, lambda t: ps[:-1], win=win)
    if head:
        sc.arrow(ps[-2], ps[-1], win=win, sty=sty, head=head)
    else:
        sc.arrow(ps[-2], ps[-1], win=win, sty=sty)


def bezier(p0, p1, p2, n=10):
    def q(s, i):
        return lerp(lerp(p0[i], p1[i], s), lerp(p1[i], p2[i], s), s)
    return [(q(i / n, 0), q(i / n, 1)) for i in range(n + 1)]


def memo(fn):
    """同一個時間點的姿勢只算一次。"""
    cache = {}

    def g(t):
        k = round(t, 4)
        if k not in cache:
            cache[k] = fn(t)
        return cache[k]
    return g


# ───────────────────────── 輔助北歐腿彎舉（側面，人面向右、跪在墊子上） ─────────────────────────
NC_KNEE = (104.0, 168.0)
NC_ANKLE = (60.0, 168.0)
NC_TOE = (49.0, 170.0)
NC_THIGH, NC_TORSO = 46.0, 64.0                # 小腿 44
NC_HEAD = (20.0, 2.0)                          # 頭的位置：從肩膀（沿身體, 往前）
NC_LOW, NC_UP = 28.0, 90.0                     # 身體跟地面的角度：低處 → 直立
NC_UA, NC_FA = 28.0, 26.0
NC_PIV = (124.0, 171.0)                        # 輔助槓桿的轉軸（膝蓋前面）
NC_LEVER = 90.0
NC_GRIP = 20.0                                 # 握把離身體中線的距離
NC_STRUT = (212.0, 176.0)                      # 支撐桿的底座
NC_STRUT_AT, NC_TUBE = 40.0, 51.0              # 支撐桿頂在槓桿的哪裡、套筒長度


def nc_grip(e):
    """身體打直、角度 e 時的握把位置：離身體中線 NC_GRIP，而且到轉軸的距離＝槓桿長度。"""
    u, n = unit(e), front(e)
    d = (NC_KNEE[0] + n[0] * NC_GRIP - NC_PIV[0], NC_KNEE[1] + n[1] * NC_GRIP - NC_PIV[1])
    b = d[0] * u[0] + d[1] * u[1]
    s = -b + math.sqrt(b * b - d[0] ** 2 - d[1] ** 2 + NC_LEVER ** 2)
    return at(NC_KNEE, e, s, NC_GRIP)


NC_REACH_UP = math.dist(nc_grip(NC_UP), add(NC_KNEE, unit(NC_UP), NC_THIGH + NC_TORSO))   # 直立時肩膀到握把


def nc_pose(e, bend=None):
    """e＝打直時身體的角度；bend＝0～1 彎腰的程度（屁股往後翹、背拱起），不給＝一直線。
    彎腰時握把改用「離肩膀多遠」決定（手一直伸在身體前下方），槓桿長度一樣固定。"""
    if bend is None:
        hip = add(NC_KNEE, unit(e), NC_THIGH)
        sp, hi = [hip, add(hip, unit(e), NC_TORSO)], e
        g = nc_grip(e)
    else:
        hip = add(NC_KNEE, unit(lerp(e, 78.0, bend)), NC_THIGH)
        lo, hi = lerp(e, 38.0, bend), lerp(e, -28.0, bend)      # 上身：髖那端、肩膀那端的方向
        sp = chain(hip, NC_TORSO, lambda x: lerp(lo, hi, x))
        g = ik(NC_PIV, sp[-1], NC_LEVER, lerp(NC_REACH_UP, 43.0, bend), +1)
    S = sp[-1]
    v = ((g[0] - NC_PIV[0]) / NC_LEVER, (g[1] - NC_PIV[1]) / NC_LEVER)
    j = add(NC_PIV, v, NC_STRUT_AT)
    k = math.dist(NC_STRUT, j)
    w = ((j[0] - NC_STRUT[0]) / k, (j[1] - NC_STRUT[1]) / k)
    return {
        "hip": hip, "spine": sp, "S": S, "head": at(S, hi if bend is None else lerp(e, 0.0, bend), *NC_HEAD),
        "arm": [S, ik(S, g, NC_UA, NC_FA, +1), g],
        "grip": [add(g, v, -8), add(g, v, 8)], "lever": [NC_PIV, g],
        "rod": [NC_STRUT, j], "tube": [NC_STRUT, add(NC_STRUT, w, NC_TUBE)],
    }


def nc_scene(label, still, pose):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(62, 157), (38, 157), (38, 182)])       # 滾輪墊的支架
    sc.poly("m", lambda t: [(54, 176), (112, 176)])                 # 跪的墊子
    sc.poly("f", lambda t: pose(t)["rod"])                          # 支撐桿（伸縮）
    sc.poly("m", lambda t: pose(t)["tube"])
    sc.poly("f", lambda t: pose(t)["lever"])                        # 輔助槓桿
    sc.dot(STEEL, lambda t: NC_PIV, 6)
    sc.poly("m", lambda t: pose(t)["grip"])                         # 握把
    return sc


def nc_person(sc, pose, thigh="p", torso="p"):
    sc.dot(SKIN, lambda t: pose(t)["head"], 13)
    sc.poly("p", lambda t: [NC_KNEE, NC_ANKLE, NC_TOE])
    sc.dot(STEEL, lambda t: (62, 157.5), 7)                         # 腳踝的滾輪墊（壓在上面）
    sc.poly(torso, lambda t: pose(t)["spine"])
    sc.poly(thigh, lambda t: [NC_KNEE, pose(t)["hip"]])
    sc.poly("p", lambda t: pose(t)["arm"])


def nc_ghost(sc, pose):
    sc.poly("g", lambda t: [NC_KNEE, pose(t)["S"]])
    sc.poly("g", lambda t: circle_pts(pose(t)["head"], 11))


def nordic_curl():
    pose = memo(lambda t: nc_pose(lerp(NC_LOW, NC_UP, prog(t))))

    # 正確
    sc = nc_scene("輔助北歐腿彎舉動畫：跪在墊子上、腳踝被滾輪固定，手握輔助把手，身體打直拉回直立 2 秒、停 1 秒、慢慢往前放低 3 秒",
                  4.4, pose)
    nc_person(sc, pose, thigh="t")
    arc_arrow(sc, arc(NC_KNEE, 158, 34, 58), W_PUSH)
    arc_arrow(sc, arc(NC_KNEE, 158, 58, 34), W_BACK)
    phase_labels(sc, 218, 34, "拉回直立 2 秒", "慢慢放低 3 秒")
    back = [(PUSH + HOLD, 7.0)]
    sc.marker(1, lambda t: pose(t)["hip"], "身體打直", 92, 124, anchor="end", win=back)
    sc.marker(2, lambda t: lerp2(pose(t)["S"], pose(t)["hip"], 0.1), "慢慢放低", 84, 62, anchor="end", win=back)
    correct = sc

    # 錯誤 ①：放低時彎腰（越低彎越多；拉回直立時是直的）。灰虛線＝同一時間身體打直的位置
    pose1 = memo(lambda t: nc_pose(lerp(NC_LOW, NC_UP, prog(t)), 1.0 - prog(t)))
    sc = nc_scene("錯誤示範：輔助北歐腿彎舉往前放低時彎腰、屁股往後翹、背拱起來", 5.2, pose1)
    nc_ghost(sc, pose)
    nc_person(sc, pose1, torso="r")
    sc.cross()
    top_label(sc, "彎腰、沒打直")
    ghost_caption(sc, "灰色虛線＝正確：從膝蓋到頭一直線")
    wrong1 = sc

    # 錯誤 ②：撐不住，放低時 0.4 秒就掉到底。灰虛線＝用 3 秒慢慢放低的位置
    drop = tempo_prog(PUSH, HOLD, 0.4)
    pose2 = memo(lambda t: nc_pose(lerp(NC_LOW, NC_UP, drop(t))))
    sc = nc_scene("錯誤示範：輔助北歐腿彎舉撐不住，放低時一下子就掉到底", 3.6, pose2)
    nc_ghost(sc, pose)
    nc_person(sc, pose2, thigh="r", torso="r")
    arc_arrow(sc, arc(NC_KNEE, 158, 50, 33), [(PUSH + HOLD, 4.6)], sty="x", head=RED)
    sc.cross()
    top_label(sc, "直接掉下去")
    ghost_caption(sc, "灰色虛線＝正確：用 3 秒慢慢放低")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 臀腿挺身（側面，人面向右、在架高的機器上） ─────────────────────────
GH_ANKLE = (70.0, 148.0)
GH_SHIN, GH_THIGH, GH_TORSO = 44.0, 44.0, 60.0
GH_HEAD = (19.5, 1.5)
GH_PAD, GH_PAD_R = (129.5, 155.5), 13.0                 # 圓弧墊
GH_D = GH_PAD_R + 3.5                                   # 腿的中線貼著墊子時，離墊子中心多遠
GH_ARM = [(-3.0, 0.0), (-16.0, 27.0), (-25.0, 2.0)]     # 雙手抱胸：從肩膀（沿身體, 往前）
GH_FLAT, GH_UP = 0.0, 90.0


def gh_shin_end(a):
    return add(GH_ANKLE, unit(a), GH_SHIN)


def _bisect(f, lo, hi):
    """f(lo)<0<f(hi) 時找零點。"""
    for _ in range(50):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# 膝蓋頂住墊子時小腿的角度（膝蓋離墊子中心剛好 GH_D）；再往上抬膝蓋就不動了
GH_A_STOP = _bisect(lambda a: math.dist(gh_shin_end(a), GH_PAD) - GH_D, 0.0, 25.0)
_K = gh_shin_end(GH_A_STOP)
GH_E_STOP = math.degrees(math.atan2(GH_PAD[0] - _K[0], GH_PAD[1] - _K[1]))      # 這時大腿的角度


def gh_knee(e):
    """大腿角度 e 時的膝蓋位置：腳踝固定、大腿貼著圓弧墊。"""
    if e >= GH_E_STOP:
        return _K
    n = front(e)

    def gap(a):
        k = gh_shin_end(a)
        return (GH_PAD[0] - k[0]) * n[0] + (GH_PAD[1] - k[1]) * n[1] - GH_D
    return gh_shin_end(_bisect(gap, GH_A_STOP - 1.0, 40.0))


def gh_pose(thigh, torso=None):
    """thigh＝大腿角度；torso＝上身的方向函式 f(0～1)（不給＝跟大腿一直線）。"""
    knee = gh_knee(thigh)
    hip = add(knee, unit(thigh), GH_THIGH)
    if torso is None:
        sp, top = [hip, add(hip, unit(thigh), GH_TORSO)], thigh
    else:
        sp, top = chain(hip, GH_TORSO, torso), torso(1.0)
    S = sp[-1]
    return {"knee": knee, "hip": hip, "spine": sp, "S": S, "top": top,
            "head": at(S, top, *GH_HEAD), "arm": [at(S, top, *p) for p in GH_ARM]}


def gh_scene(label, still):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(61, 164), (61, 182)])              # 踏板的柱子
    sc.poly("f", lambda t: [GH_PAD, (GH_PAD[0], 182)])          # 圓弧墊的柱子
    sc.poly("f", lambda t: [(61, 173), (GH_PAD[0], 173)])       # 橫桿
    sc.poly("m", lambda t: [(61.5, 128), (61.5, 164)])          # 直立踏板
    sc.dot(STEEL, lambda t: GH_PAD, GH_PAD_R)                   # 圓弧墊
    return sc


def gh_person(sc, pose, thigh="p", torso=None):
    """torso：畫上身的函式（不給＝整條白色）。"""
    sc.dot(SKIN, lambda t: pose(t)["head"], 12)
    sc.poly("p", lambda t: [pose(t)["knee"], GH_ANKLE, (70.0, 160.0)])
    for dy in (-11.0, 11.0):                                    # 夾住腳踝的兩個滾輪
        sc.dot(STEEL, lambda t, dy=dy: (GH_ANKLE[0] + 11, GH_ANKLE[1] + dy), 6.5)
    if torso:
        sc.poly(thigh, lambda t: [pose(t)["knee"], pose(t)["hip"]])     # 紅色的上身蓋在大腿上面
        torso(sc)
    else:
        sc.poly("p", lambda t: pose(t)["spine"])
        sc.poly(thigh, lambda t: [pose(t)["knee"], pose(t)["hip"]])
    sc.poly("p", lambda t: pose(t)["arm"])


def gh_ghost(sc, pose):
    sc.poly("g", lambda t: [pose(t)["knee"], pose(t)["S"]])
    sc.poly("g", lambda t: circle_pts(pose(t)["head"], 10.5))


def glute_ham():
    pose = memo(lambda t: gh_pose(lerp(GH_FLAT, GH_UP, prog(t))))
    ctr = (113.0, 144.0)

    # 正確
    sc = gh_scene("臀腿挺身動畫：腳踩踏板、腳踝夾在滾輪中間、雙手抱胸，肩髖膝一直線，拉回直立 2 秒、停 1 秒、慢慢放到跟地面平行 3 秒",
                  4.4)
    gh_person(sc, pose, thigh="t")
    arc_arrow(sc, arc(ctr, 150, 14, 38), W_PUSH)
    arc_arrow(sc, arc(ctr, 150, 40, 18), W_BACK)
    phase_labels(sc, 220, 30, "拉回直立 2 秒", "慢慢放平 3 秒")
    sc.marker(1, lambda t: add(pose(t)["hip"], unit(pose(t)["top"]), 14), "打直就停", 98, 92, anchor="end",
              win=[(1.4, PUSH + HOLD)])
    sc.marker(2, lambda t: pose(t)["hip"], "身體一直線", 98, 92, anchor="end", win=[(PUSH + HOLD, 7.0)])
    correct = sc

    # 錯誤 ①：抬過頭，上身越過直立往後仰、下背凹。灰虛線＝直立就停
    def over(t):
        s = prog(t)
        th = lerp(GH_FLAT, 94.0, s)
        k = 48.0 * s * s                                       # 越接近頂端越往後仰
        return gh_pose(th, lambda x: th + k * min(1.0, x / 0.6))
    pose1 = memo(over)
    end = gh_pose(GH_UP)
    sc = gh_scene("錯誤示範：臀腿挺身往上抬過頭，上身越過直立往後仰、下背往後凹", 2.5)
    gh_ghost(sc, lambda t: end)
    k = 8       # 鏈條 13 個點：前 8 個（下背）畫紅色，上面畫白色

    def torso1(sc):
        sc.poly("p", lambda t: pose1(t)["spine"][k - 1:])
        sc.poly("r", lambda t: pose1(t)["spine"][:k])
    gh_person(sc, pose1, torso=torso1)
    sc.cross()
    top_label(sc, "抬過頭")
    ghost_caption(sc, "灰色虛線＝正確：身體直立就停")
    wrong1 = sc

    # 錯誤 ②：還沒放到平行就先彎腰，上身先垂下去。灰虛線＝同一時間肩髖膝一直線的位置
    def pike(t):
        s = 1.0 - prog(t)                                      # 0＝直立、1＝放到底
        th = lerp(GH_UP, 48.0, s)
        tr = lerp(GH_UP, -35.0, s)
        return gh_pose(th, lambda x: tr)
    pose2 = memo(pike)
    sc = gh_scene("錯誤示範：臀腿挺身還沒放到平行就先彎腰，上身先垂下去", 5.0)
    gh_ghost(sc, pose)

    # 紅色：髖（含大腿上端一小段，看得出是髖在彎）和上身
    gh_person(sc, pose2, torso=lambda sc: sc.poly(
        "r", lambda t: [lerp2(pose2(t)["hip"], pose2(t)["knee"], 0.25), pose2(t)["hip"], pose2(t)["S"]]))
    sc.cross()
    top_label(sc, "先彎腰")
    ghost_caption(sc, "灰色虛線＝正確：肩、髖、膝一直線放到平行")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 反向挺髖（側面，人臉朝左趴在高平台上，腿在右邊） ─────────────────────────
# 腿的角度一樣用仰角：0＝往右抬平（跟上身一直線）、-98＝垂在下面、正＝抬得比上身高。
RH_HIP = (146.0, 88.0)
RH_SH = (72.0, 88.0)
RH_TORSO = 74.0
RH_THIGH, RH_SHIN, RH_FOOT = 44.0, 40.0, 11.0
RH_HEAD = (53.0, 79.0)
RH_ARM = [(74.0, 91.0), (77.0, 115.0), (58.0, 123.0)]
RH_DOWN, RH_FLAT = -98.0, 0.0
RH_PIV = (152.0, 98.0)                                  # 擺臂的轉軸（髖關節右下方）
RH_CUFF = 78.0                                          # 腳踝滾輪在腿上的位置（起點，從髖算；腿長 84）
RH_PLATE_OFF, RH_PLATE_R = 15.0, 11.0                   # 配重片往前（往下）偏多少、半徑
RH_LUMB = 0.45                                          # 下背（黃色、紅色那段）佔上身的比例


def rh_leg(e, hip=RH_HIP):
    """髖、膝、腳踝、腳尖（腿伸直；腳尖朝身體前面＝躺平時朝下）。"""
    knee = add(hip, unit(e), RH_THIGH)
    ank = add(knee, unit(e), RH_SHIN)
    return [hip, knee, ank, add(ank, front(e), RH_FOOT)]


RH_ARM_LEN = math.dist(RH_PIV, add(RH_HIP, unit(RH_DOWN), RH_CUFF))     # 擺臂長度（轉軸到腳踝滾輪）


def rh_pendulum(e, hip=RH_HIP):
    """擺臂：滾輪中心在腿的中線上、離轉軸固定 RH_ARM_LEN；配重片裝在擺臂中段往前彎出去的地方（整支是剛體）。"""
    u = unit(e)
    q = (hip[0] - RH_PIV[0], hip[1] - RH_PIV[1])
    b = q[0] * u[0] + q[1] * u[1]
    s = -b + math.sqrt(b * b - q[0] ** 2 - q[1] ** 2 + RH_ARM_LEN ** 2)
    c = add(hip, u, s)
    d = ((c[0] - RH_PIV[0]) / RH_ARM_LEN, (c[1] - RH_PIV[1]) / RH_ARM_LEN)
    n = (-d[1], d[0])                                    # 擺臂的前側（垂下時朝左、抬平時朝下）
    m = add(add(RH_PIV, d, RH_ARM_LEN * 0.55), n, RH_PLATE_OFF)
    f = front(e)
    return {"arm": [RH_PIV, m, c], "plate": m, "cuff": [add(c, f, -6.5), add(c, f, 6.5)], "s": s}


def rh_glute(e, bulge):
    """臀部的黃色弧：從下背繞過髖後面到大腿後側（跟著腿轉）；bulge＝鼓出去多少。"""
    p0 = add(RH_HIP, (-15.0, -4.0))                               # 上身背側
    p2 = add(add(RH_HIP, unit(e), 15), front(e), -4)              # 大腿後側
    return bezier(p0, add(RH_HIP, unit((180.0 + e) / 2), bulge), p2)


def rh_scene(label, still, leg, hip=None):
    hip = hip or (lambda t: RH_HIP)
    pen = memo(lambda t: rh_pendulum(leg(t), hip(t)))
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(84, 104), (84, 182)])
    sc.poly("f", lambda t: [(100, 104), (100, 182)])
    sc.poly("f", lambda t: [(55, 123), (84, 123)])              # 握把的支架
    sc.poly("f", lambda t: [(84, 104), (138, 104), RH_PIV])     # 平台下的橫樑，接到擺臂轉軸
    sc.poly("m", lambda t: [(66, 97), (131, 97)])               # 趴的墊子
    sc.poly("m", lambda t: [(54, 115), (54, 131)])              # 握把
    sc.poly("f", lambda t: pen(t)["arm"])                       # 擺臂
    sc.dot(STEEL, lambda t: RH_PIV, 6)
    sc.dot(STEEL, lambda t: pen(t)["plate"], RH_PLATE_R)        # 配重片
    sc.poly("m", lambda t: pen(t)["cuff"])                      # 腳踝滾輪（前後夾住）
    return sc


def rh_upper(sc):
    sc.dot(SKIN, lambda t: RH_HEAD, 12.5)
    sc.poly("p", lambda t: RH_ARM)


def reverse_hyper():
    leg = lambda t: lerp(RH_DOWN, RH_FLAT, prog(t))
    waist = lerp(RH_HIP[0], RH_SH[0], RH_LUMB)

    # 正確
    sc = rh_scene("反向挺髖動畫：上身趴在墊子上、手握把手，雙腿往後抬 2 秒到跟上身成一直線、停 1 秒、慢慢放下 3 秒",
                  1.4, leg)
    rh_upper(sc)
    sc.poly("p", lambda t: [RH_SH, (waist, RH_HIP[1])])
    sc.poly("p", lambda t: rh_leg(leg(t)))
    sc.poly("t", lambda t: [(waist, RH_HIP[1]), RH_HIP])
    for bulge in (17.0, 9.0):                                   # 兩條疊起來，中間不留空隙
        sc.poly("t", lambda t, b=bulge: rh_glute(leg(t), b))
    arc_arrow(sc, arc(RH_HIP, 104, -58, -14), W_PUSH)
    arc_arrow(sc, arc(RH_HIP, 104, -14, -50), W_BACK)
    phase_labels(sc, 206, 38, "往後抬 2 秒", "慢慢放下 3 秒")
    sc.marker(1, lambda t: rh_leg(leg(t))[1], "一直線就停", 196, 66, win=[(1.4, PUSH + HOLD)])
    sc.marker(2, lambda t: rh_leg(leg(t))[1], "慢慢放", 240, 170, win=[(PUSH + HOLD, 7.0)])
    correct = sc

    # 錯誤 ①：抬得比上身高，髖被帶離墊子、下背往後凹。灰虛線＝跟上身一直線就停
    n1 = 12
    flat = rh_leg(RH_FLAT)

    def spine1(t):
        s = max(0.0, (leg1(t) - RH_FLAT) / 24.0)               # 超過水平之後下背才開始凹
        return chain(RH_SH, RH_TORSO, lambda x: 0.0 if x < 0.4 else 28.0 * s * (x - 0.4) / 0.6, n1)
    leg1 = lambda t: lerp(RH_DOWN, 24.0, prog(t))
    spine1 = memo(spine1)
    hip1 = lambda t: spine1(t)[-1]
    sc = rh_scene("錯誤示範：反向挺髖腿抬得比上身還高，下背往後仰", 2.5, leg1, hip1)
    sc.poly("g", lambda t: [RH_SH, flat[2], flat[3]])
    rh_upper(sc)
    k = 6
    sc.poly("p", lambda t: spine1(t)[:k + 1])
    sc.poly("p", lambda t: rh_leg(leg1(t), hip1(t)))
    sc.poly("r", lambda t: spine1(t)[k:] + [add(hip1(t), unit(leg1(t)), 10)])
    sc.cross()
    top_label(sc, "抬太高")
    sc.text("下背往後仰", 116, 68, RED, size=13, anchor="middle", win=[(1.6, 3.7)])
    ghost_caption(sc, "灰色虛線＝正確：跟上身一直線就停")
    wrong1 = sc

    # 錯誤 ②：用甩的，0.5 秒甩上去、0.4 秒掉下來還晃過頭；6 秒內做兩下。灰虛線＝正確節奏的腿
    def swing(x):
        if x <= 0.5:
            return 1.05 * ease(x / 0.5)
        if x <= 0.6:
            return 1.05
        if x <= 1.0:
            return 1.05 - 1.19 * ease((x - 0.6) / 0.4)         # 直接掉下來，晃過起點
        if x <= 1.5:
            return -0.14 + 0.24 * ease((x - 1.0) / 0.5)        # 再晃回來
        if x <= 2.0:
            return 0.10 - 0.10 * ease((x - 1.5) / 0.5)
        return 0.0
    sw = lambda t: swing(t - 3.4) if t >= 3.4 else swing(max(0.0, t - 0.4))
    leg2 = lambda t: lerp(RH_DOWN, RH_FLAT, sw(t))
    sc = rh_scene("錯誤示範：反向挺髖用甩的把腿甩上去，放下時直接掉下去、還晃過頭", 1.2, leg2)
    sc.poly("g", lambda t: rh_leg(leg(t)))
    rh_upper(sc)
    sc.poly("p", lambda t: [RH_SH, RH_HIP])
    sc.poly("r", lambda t: rh_leg(leg2(t)))
    arc_arrow(sc, arc(RH_HIP, 106, -12, -47), [(1.0, 1.8), (4.0, 4.8)], sty="x", head=RED)
    sc.cross()
    top_label(sc, "用甩的、直接掉下去")
    ghost_caption(sc, "灰色虛線＝正確：用 2 秒抬、3 秒慢慢放下")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"nordic_curl": nordic_curl, "glute_ham": glute_ham, "reverse_hyper": reverse_hyper}
