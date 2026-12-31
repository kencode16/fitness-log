"""史密斯機深蹲的動畫（smith_squat），12-31 畫（v1.7.0）。

人的姿勢直接用槓鈴深蹲（free_bar.py 的 bs_*）：那裡本來就把槓算成「一直在腳掌中間的正上方」，
正好是史密斯機直上直下的軌道。這裡只多畫軌道、掛鉤孔、滑套和下面的安全擋塊。
查到的來源沒有寫史密斯機的腳要站多前面，所以腳的位置照槓鈴深蹲，沒有往前移。
"""
from .core import (DUR, PUSH, RED, W_BACK, W_PUSH, Scene, ghost_caption, lerp, phase_labels, prog, tempo_prog,
                   top_label)
from .free_bar import (BODY, BS_ANKLE, BS_BAR_X, BS_DEEP, BS_FOOT, BS_PLATE, METAL, bs_pose, plate)

RAIL_TOP, FLOOR = 10.0, 182.0
BACK_X = 28.0                       # 後面那根立柱
STOP_GAP = 14.0                     # 安全擋塊在「蹲太深」那時的槓下面多少（三張圖位置一樣，槓不會穿過去）
SHALLOW = 0.62                      # 錯誤②只蹲到這裡（1＝站直、0＝該蹲到的深度）


def smith_scene(label, still, pose_fn, thigh="t", glute="t", low_back="p", under=None):
    """軌道在人後面；槓、滑套跟著軌道直上直下。"""
    stop = bs_pose(BS_DEEP, 55.0)["bar"][1] + STOP_GAP
    bar = lambda t: pose_fn(t)["bar"]
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, FLOOR), (300, FLOOR)])
    sc.poly("f", lambda t: [(BACK_X, FLOOR), (BACK_X, RAIL_TOP), (BS_BAR_X, RAIL_TOP), (BS_BAR_X, FLOOR)])   # 機架＋軌道
    for y in range(30, 110, 16):                                                                             # 掛鉤的孔
        sc.dot(METAL, lambda t, y=y: (BS_BAR_X, y), 3)
    sc.poly("m", lambda t: [(BS_BAR_X - 5, stop), (BS_BAR_X + 5, stop)])                                     # 安全擋塊
    plate(sc, bar, BS_PLATE)
    if under:
        under(sc)
    sc.dot(BODY, lambda t: pose_fn(t)["head"], 12)
    if glute:
        sc.poly(glute, lambda t: pose_fn(t)["glute"])
    sc.poly("p", lambda t: [pose_fn(t)["knee"], BS_ANKLE])
    sc.poly("p", lambda t: BS_FOOT)
    sc.poly(thigh, lambda t: [pose_fn(t)["hip"], pose_fn(t)["knee"]])
    sc.poly("p", lambda t: pose_fn(t)["spine"][14:])
    sc.poly(low_back, lambda t: pose_fn(t)["spine"][:15])
    sc.poly("p", lambda t: [pose_fn(t)["sh"], pose_fn(t)["elbow"], bar(t)])
    sc.dot(METAL, bar, 5)
    return sc


def smith_squat():
    pose = lambda t: bs_pose(prog(t))
    sc = smith_scene("史密斯機深蹲動畫：槓沿著直立的軌道，從大腿接近平行的蹲姿往上站 2 秒、停 1 秒、慢慢蹲下 3 秒", 0.0, pose)
    sc.arrow((184, 100), (184, 68), win=W_PUSH)
    sc.arrow((184, 58), (184, 90), win=W_BACK)
    phase_labels(sc, 202, 74, "往上站 2 秒", "慢慢蹲下 3 秒")
    low = [(0.0, 0.8), (4.8, DUR + 1)]
    sc.marker(1, lambda t: pose(t)["hip"], "腰快彎就停", 36, 164, win=low)
    sc.marker(2, lambda t: pose(t)["knee"], "膝蓋對準腳尖", 170, 142, win=low)
    correct = sc

    # 錯誤①：蹲太深，骨盆往下捲、下背彎成圓的（跟槓鈴深蹲同一個錯，最低點多停一下）
    f = tempo_prog(1.7, 0.6, 2.3, start=0.7)
    q1 = lambda t: lerp(BS_DEEP, 1.0, f(t))
    pose1 = lambda t: bs_pose(q1(t), 55.0 * max(0.0, -q1(t)))
    ok = bs_pose(0.0)
    sc = smith_scene("錯誤示範：史密斯機深蹲蹲太深，骨盆往下捲、下背跟著彎成圓的", 5.6, pose1, thigh="p", glute=None, low_back="r")
    sc.poly("g", lambda t: [(62, ok["hip"][1]), ok["hip"], ok["knee"]])
    sc.text("腰彎成圓的", 170, 142, RED, size=14, win=[(0.0, 1.1), (4.7, DUR + 1)])
    sc.cross()
    top_label(sc, "蹲太深")
    ghost_caption(sc, "灰色虛線＝該停的深度（骨盆快要往下捲之前）")
    wrong1 = sc

    # 錯誤②：只蹲一點點就站起來（一樣的節奏，灰色虛線是該蹲到的位置）
    q2 = lambda t: lerp(SHALLOW, 1.0, prog(t))
    pose2 = lambda t: bs_pose(q2(t))

    def ghost(sc):
        sc.poly("g", lambda t: [ok["spine"][-1], ok["hip"], ok["knee"], BS_ANKLE])

    sc = smith_scene("錯誤示範：史密斯機深蹲只蹲一點點，蹲太淺", 0.0, pose2, thigh="r", glute=None, under=ghost)
    sc.text("只蹲一點點", 176, 120, RED, size=14)
    sc.cross()
    top_label(sc, "蹲太淺")
    ghost_caption(sc, "灰色虛線＝正確：蹲到大腿接近水平")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"smith_squat": smith_squat}
