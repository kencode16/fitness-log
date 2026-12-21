"""背部伸展、仰臥拉舉、捲腹的動畫（back_ext、pullover、ab_crunch），12-22 畫。

三種都是側面、人面向右；人和機台的位置、比例沿用 v1.3.0 的靜態圖（原圖座標寫在各段開頭）。
上身用「從髖往上一小段一小段接起來」的鏈條畫（每段等長，所以上身長度固定），手臂跟著上身或上臂當剛體轉。
機台怎麼跟著動：
- 背部伸展：靠墊裝在繞樞軸轉的槓桿上（槓桿長度固定），每一格解「槓桿末端落在上背後方 8 px 那條線上」，
  所以靠墊一直貼著背、會沿著背稍微滑動（跟真的機台一樣）。
- 仰臥拉舉：肘墊和握桿跟著上臂繞肩膀轉。
- 捲腹：握把、肘墊、連桿是一組，跟著上半身一起轉；用纜繩接到前面立柱上的滑輪（纜繩長度會變）。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, lerp, phase_labels,
                   prog, top_label)


# ───────────────────────── 共用小工具 ─────────────────────────
def unit(deg):
    """沿著上身往上的方向：deg＝往前傾幾度（0＝垂直往上，正＝往前（右），負＝往後（左））。"""
    r = math.radians(deg)
    return (math.sin(r), -math.cos(r))


def front(deg):
    """跟上身垂直、指向胸口那側的方向。"""
    r = math.radians(deg)
    return (math.cos(r), math.sin(r))


def at(origin, deg, along, fwd):
    """以 origin 為原點、上身方向 deg 的座標 (沿上身, 往前) → 畫面座標。"""
    u, n = unit(deg), front(deg)
    return (origin[0] + u[0] * along + n[0] * fwd, origin[1] + u[1] * along + n[1] * fwd)


def local(origin, deg, p):
    """畫面座標 → 以 origin、方向 deg 的 (沿上身, 往前)；用來把原圖座標換成會跟著轉的座標。"""
    u, n = unit(deg), front(deg)
    d = (p[0] - origin[0], p[1] - origin[1])
    return (d[0] * u[0] + d[1] * u[1], d[0] * n[0] + d[1] * n[1])


def chain(base, length, deg_fn, n=12):
    """上身鏈條：從髖 base 往上接 n 段等長的小段，deg_fn(x) 是第 x（0～1）處的方向。"""
    out = [base]
    x, y = base
    ds = length / n
    for i in range(n):
        u = unit(deg_fn((i + 0.5) / n))
        x += u[0] * ds
        y += u[1] * ds
        out.append((x, y))
    return out


def arc(c, r, a0, a1, n=14):
    """圓弧上的點：角度用「從正上方往右轉幾度」。"""
    return [(c[0] + r * math.sin(math.radians(lerp(a0, a1, i / n))),
             c[1] - r * math.cos(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)]


def curved_arrow(sc, c, r, a0, a1, win):
    """弧形箭頭 a0→a1（箭頭在 a1 那端）。"""
    ps = arc(c, r, a0, a1)
    sc.poly("a", lambda t: ps[:-1], win=win)
    sc.arrow(ps[-2], ps[-1], win=win)


def memo(fn):
    """同一個時間點的姿勢只算一次。"""
    cache = {}

    def g(t):
        k = round(t, 4)
        if k not in cache:
            cache[k] = fn(t)
        return cache[k]
    return g


def reps(starts, one):
    """6 秒內做好幾下：starts＝每一下開始的秒數，one(x) 是開始後第 x 秒的進度。"""
    def f(t):
        for st in reversed(starts):
            if t >= st:
                return one(t - st)
        return 0.0
    return f


# ───────────────────────── 背部伸展（側面，人面向右） ─────────────────────────
# 原圖：髖 (146,140)、肩 (176,74)、頭 (185,55)；手臂交叉在胸前 (176,76)→(198,102)→(172,98)；
# 腿 (146,140)→(198,134)→(202,178)；樞軸 (124,124)、槓桿到 (160,88)、靠墊 (157,97)-(166,76)。
BE_HIP = (146.0, 140.0)
BE_T = math.hypot(30, 66)                  # 上身長 72.5
BE_DEG0 = math.degrees(math.atan2(30, 66))  # 原圖上身前傾 24.4 度
BE_A0, BE_A1 = 30.0, 0.0                    # 起點前傾 30 度 → 推到身體打直（0 度）
BE_PIV = (130.0, 130.0)                     # 樞軸（比原圖靠近髖一點，靠墊才不會滑太多）
BE_PAD_OFF = -8.0                           # 靠墊中心在上背後方 8
BE_PAD_HALF = 11.4
BE_LUMB = 0.55                              # 下背（會拱的那段）佔上身的比例
_S0 = (176.0, 74.0)
BE_HEAD = local(_S0, BE_DEG0, (185.0, 55.0))
BE_ARM = [local(_S0, BE_DEG0, p) for p in ((176.0, 76.0), (198.0, 102.0), (172.0, 98.0))]
BE_LEGS = [BE_HIP, (198.0, 134.0), (202.0, 178.0)]


def be_spine(a, arch=None):
    """a＝髖那端的上身角度；arch＝下背往後拱幾度（None＝一直線，只畫兩點）。"""
    if arch is None:
        return [BE_HIP, add(BE_HIP, unit(a), BE_T)]
    return chain(BE_HIP, BE_T, lambda x: a - arch * min(1.0, x / BE_LUMB))


def be_pad_center(S, top, lever):
    """槓桿（繞 BE_PIV、長 lever）末端要落在上背後方 8 px 的直線上：解直線和圓的交點。"""
    u, n = unit(top), front(top)
    D = (S[0] + n[0] * BE_PAD_OFF - BE_PIV[0], S[1] + n[1] * BE_PAD_OFF - BE_PIV[1])
    b = D[0] * u[0] + D[1] * u[1]
    disc = b * b - (D[0] ** 2 + D[1] ** 2) + lever ** 2
    lam = -b + math.sqrt(max(0.0, disc))
    return (D[0] + lam * u[0] + BE_PIV[0], D[1] + lam * u[1] + BE_PIV[1])


# 槓桿長度：讓起點時靠墊中心在上身 46 的高度
BE_LEVER = math.dist(BE_PIV, at(BE_HIP, BE_A0, 46.0, BE_PAD_OFF))


def be_pose(a, arch=None):
    sp = be_spine(a, arch)
    S = sp[-1]
    top = a - (arch or 0.0)
    E = be_pad_center(S, top, BE_LEVER)
    u = unit(top)
    return {
        "spine": sp, "S": S, "top": top,
        "head": at(S, top, *BE_HEAD),
        "arm": [at(S, top, *p) for p in BE_ARM],
        "lever": E,
        "pad": [add(E, u, -BE_PAD_HALF), add(E, u, BE_PAD_HALF)],
    }


def be_scene(label, still, pose):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(150, 148), (150, 182)])
    sc.poly("f", lambda t: [BE_PIV, (BE_PIV[0], 148)])
    sc.poly("f", lambda t: [BE_PIV, pose(t)["lever"]])          # 槓桿（跟著轉）
    sc.dot("#5b6470", lambda t: BE_PIV, 6)
    sc.poly("m", lambda t: [(118, 148), (176, 148)])           # 座椅
    sc.poly("m", lambda t: pose(t)["pad"])                     # 靠墊（貼著上背）
    return sc


def be_person(sc, pose, torso):
    """torso：畫上身的函式（正確的整條黃色，錯誤的分段上紅色）。"""
    sc.dot("#eef0f3", lambda t: pose(t)["head"], 13)
    torso(sc)
    sc.poly("p", lambda t: BE_LEGS)
    sc.poly("p", lambda t: pose(t)["arm"])


def back_ext():
    a_fn = lambda t: lerp(BE_A0, BE_A1, prog(t))
    pose = memo(lambda t: be_pose(a_fn(t)))

    # 正確
    sc = be_scene("背部伸展機動畫：坐好、上背靠住靠墊，用下背的力量把上身往後推 2 秒到身體打直、停 1 秒、慢慢回來 3 秒",
                  1.7, pose)
    be_person(sc, pose, lambda sc: sc.poly("t", lambda t: pose(t)["spine"]))
    curved_arrow(sc, BE_HIP, 118, 24, -20, W_PUSH)
    curved_arrow(sc, BE_HIP, 118, -20, 24, W_BACK)
    phase_labels(sc, 212, 30, "往後推 2 秒", "慢慢回來 3 秒")
    sc.marker(2, lambda t: at(pose(t)["S"], pose(t)["top"], -22, 0), "慢慢推", 124, 64, anchor="end",
              win=[(0.0, 2.0)])
    sc.marker(1, lambda t: add(BE_HIP, unit(a_fn(t)), 22), "推到打直就停", 114, 114, anchor="end",
              win=[(1.4, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：推過身體打直、下背拱很多（往後仰過頭）
    pose1 = memo(lambda t: be_pose(lerp(BE_A0, 8.0, prog(t)), 36.0 * prog(t)))   # 上端仰到後面 28 度
    end = be_pose(BE_A1)
    sc = be_scene("錯誤示範：背部伸展機推過身體打直，往後仰過頭、下背拱起", 2.5, pose1)
    sc.poly("g", lambda t: end["spine"])
    sc.poly("g", lambda t: circle_pts(end["head"], 13))
    k = 8   # 鏈條 13 個點：前 8 個（下背，約上身的 58%）畫紅色，上面畫白色

    def torso1(sc):
        sc.poly("p", lambda t: pose1(t)["spine"][k - 1:])
        sc.poly("r", lambda t: pose1(t)["spine"][:k])
    be_person(sc, pose1, torso1)
    sc.cross()
    top_label(sc, "往後仰過頭")
    sc.text("下背拱起", 112, 108, RED, size=14, anchor="end")
    ghost_caption(sc, "灰色虛線＝正確：推到身體打直就停")
    wrong1 = sc

    # 錯誤 ②：用甩的（0.5 秒甩出去）、回來時衝過頭彈一下；6 秒內做兩下
    def swing(x):
        if x <= 0.5:
            return ease(x / 0.5)                                  # 0.5 秒甩出去
        if x <= 0.7:
            return 1.0
        if x <= 1.1:
            return 1.0 - 1.3 * ease((x - 0.7) / 0.4)              # 0.4 秒掉回來、衝過起點
        if x <= 1.5:
            return -0.3 + 0.45 * ease((x - 1.1) / 0.4)            # 彈起來
        if x <= 1.9:
            return 0.15 - 0.15 * ease((x - 1.5) / 0.4)
        return 0.0
    sw = reps([0.4, 3.4], swing)
    pose2 = memo(lambda t: be_pose(lerp(BE_A0, BE_A1, sw(t))))
    sc = be_scene("錯誤示範：背部伸展機用甩的，0.5 秒就把上身甩出去、回來時衝過頭彈一下", 1.5, pose2)
    be_person(sc, pose2, lambda sc: sc.poly("r", lambda t: pose2(t)["spine"]))
    sc.cross()
    top_label(sc, "用甩的、彈起來")
    sc.text("0.5 秒甩出去", 20, 70, RED, size=14)
    sc.text("彈一下", 20, 92, RED, size=14, win=[(1.4, 2.4), (4.4, 5.4)])
    ghost_caption(sc, "正確：用 2 秒推、3 秒慢慢回來")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── 仰臥拉舉（側面，人面向右） ─────────────────────────
# 原圖：髖 (128,140)、肩 (118,72)、頭 (115,51)；上臂 (118,72)→(156,40)、前臂 →(174,16)；
# 肘墊 (142,62)-(161,46)（上臂下方）；握桿 (168,12)-(182,22)；椅背 (119,134)-(111,80)。
PO_HIP = (128.0, 140.0)
PO_SH = (118.0, 72.0)
PO_HEAD = (115.0, 51.0)
PO_UA = math.hypot(38, 32)                                   # 上臂 49.7
PO_FA = 30.0                                                 # 前臂
PO_FOFF = math.degrees(math.atan2(-24, 18) - math.atan2(-32, 38))   # 前臂比上臂多轉的角度（-13 度）
PO_TH0, PO_TH1 = -34.0, 32.0                                 # 上臂角度（畫面角度）：頭上 → 壓到底
PO_LEGS = [PO_HIP, (178.0, 134.0), (182.0, 178.0)]


def po_dir(th):
    r = math.radians(th)
    return (math.cos(r), math.sin(r))


def po_pose(th):
    v = po_dir(th)
    nrm = (-v[1], v[0])                       # 上臂往下壓那側
    e = add(PO_SH, v, PO_UA)
    f = po_dir(th + PO_FOFF)
    w = add(e, f, PO_FA)
    perp = (-f[1], f[0])
    return {
        "arm": [PO_SH, e, w], "elbow": e, "hand": w,
        "pad": [add(add(PO_SH, v, 24.8), nrm, 7.8), add(add(PO_SH, v, 49.6), nrm, 7.8)],
        "bar": [add(w, perp, -7.5), add(w, perp, 7.5)],
    }


def po_scene(label, still, pose):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(140, 148), (140, 182)])
    sc.poly("m", lambda t: [(112, 148), (166, 148)])           # 座椅
    sc.poly("m", lambda t: [(119, 134), (111, 80)])            # 椅背
    sc.poly("m", lambda t: pose(t)["pad"])                     # 肘墊（跟著上臂轉）
    sc.dot("#eef0f3", lambda t: PO_HEAD, 13)
    return sc


def pullover():
    th = lambda t: lerp(PO_TH0, PO_TH1, prog(t))
    pose = memo(lambda t: po_pose(th(t)))

    # 正確
    sc = po_scene("仰臥拉舉機動畫：坐好、手肘靠住肘墊，手臂從頭上往前下方壓 2 秒到底、停 1 秒、慢慢回到頭上 3 秒",
                  2.0, pose)
    sc.poly("t", lambda t: [PO_HIP, PO_SH])
    sc.poly("p", lambda t: PO_LEGS)
    sc.poly("m", lambda t: pose(t)["bar"])
    sc.poly("p", lambda t: pose(t)["arm"])
    curved_arrow(sc, PO_SH, 100, 62, 114, W_PUSH)
    curved_arrow(sc, PO_SH, 100, 114, 62, W_BACK)
    phase_labels(sc, 10, 30, "往下壓 2 秒", "慢慢回到頭上 3 秒")
    sc.marker(2, lambda t: pose(t)["elbow"], "壓到底", 150, 64, win=[(1.4, PUSH + HOLD)])
    correct = sc

    # 錯誤 ①：找不到權威來源，不畫

    # 錯誤 ②：只壓一小段
    th2 = lambda t: lerp(PO_TH0, PO_TH0 + 26.0, prog(t))
    pose2 = memo(lambda t: po_pose(th2(t)))
    end = po_pose(PO_TH1)
    sc = po_scene("錯誤示範：仰臥拉舉機手臂只壓一小段就回去，範圍太小", 2.5, pose2)
    sc.poly("p", lambda t: [PO_HIP, PO_SH])
    sc.poly("p", lambda t: PO_LEGS)
    sc.poly("g", lambda t: end["arm"])
    sc.poly("m", lambda t: pose2(t)["bar"])
    sc.poly("r", lambda t: pose2(t)["arm"])
    sc.cross()
    top_label(sc, "只壓一點")      # 「只壓一小段」五個字會被握桿擦到，改短
    ghost_caption(sc, "灰色虛線＝應該壓到的位置")
    wrong2 = sc
    return correct, None, wrong2


# ───────────────────────── 捲腹（側面，人面向右） ─────────────────────────
# 原圖（捲到底的姿勢）：髖 (138,142)、上身曲線 M138 142 Q136 100 166 78、頭 (182,66)；
# 手臂 (166,80)→(190,100)→(210,74)；腿 (138,142)→(188,138)→(192,178)；
# 肘墊 (180,110)-(206,110)、握把 (210,64)-(212,84)、連桿 (206,110)→(228,110)→(212,80)；滑輪 (250,150)。
# 動畫裡把連桿簡化成「握把底→肘墊前端」一小段，肘墊前端用纜繩接到滑輪（坐直時整組在頭的前上方，連桿太長會很亂）。
AC_HIP = (138.0, 142.0)
AC_T = 73.0
AC_A0, AC_BETA, AC_PW = -2.0, 56.0, 1.2     # 上身曲線：起點 -2 度（靠著椅背）、捲到底時上端多彎 56 度
AC_LEGS = [AC_HIP, (188.0, 138.0), (192.0, 178.0)]
AC_PULLEY = (250.0, 150.0)


def ac_spine(k):
    """k＝捲的程度（0＝坐直，1＝捲到底）。"""
    return chain(AC_HIP, AC_T, lambda x: AC_A0 + AC_BETA * k * x ** AC_PW)


def ac_top(k):
    return AC_A0 + AC_BETA * k


_S1, _D1 = ac_spine(1.0)[-1], ac_top(1.0)
AC_HEAD = local(_S1, _D1, (182.0, 66.0))
AC_ARM = [local(_S1, _D1, p) for p in ((166.0, 80.0), (190.0, 100.0), (210.0, 74.0))]
AC_HANDLE = [local(_S1, _D1, p) for p in ((210.0, 64.0), (212.0, 84.0))]
AC_PAD = [local(_S1, _D1, p) for p in ((180.0, 110.0), (206.0, 110.0))]
AC_LINK = [local(_S1, _D1, p) for p in ((212.0, 84.0), (206.0, 110.0))]
AC_J = local(_S1, _D1, (206.0, 110.0))


def ac_pose(k, arm_extra=0.0, neck=0.0):
    """arm_extra＝手臂（連同握把、肘墊）比上身多轉幾度；neck＝頭比上身多往前低幾度。"""
    sp = ac_spine(k)
    S = sp[-1]
    d = ac_top(k)
    da = d + arm_extra
    return {
        "spine": sp, "S": S, "top": d,
        "head": at(S, d + neck, *AC_HEAD),             # 頭繞肩膀往前轉 neck 度
        "arm": [at(S, da, *p) for p in AC_ARM],
        "handle": [at(S, da, *p) for p in AC_HANDLE],
        "pad": [at(S, da, *p) for p in AC_PAD],
        "link": [at(S, da, *p) for p in AC_LINK],
        "J": at(S, da, *AC_J),
    }


def ac_scene(label, still, pose):
    sc = Scene(label, still)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(138, 150), (138, 182)])
    sc.poly("c", lambda t: [pose(t)["J"], AC_PULLEY])           # 纜繩（接到滑輪，長度會變）
    sc.poly("f", lambda t: pose(t)["link"])                     # 連桿（跟著手臂轉）
    sc.poly("f", lambda t: [AC_PULLEY, (250, 182)])
    sc.dot("#5b6470", lambda t: AC_PULLEY, 6)
    sc.poly("m", lambda t: [(112, 150), (166, 150)])           # 座椅
    sc.poly("m", lambda t: [(126, 138), (124, 104)])           # 椅背
    sc.poly("m", lambda t: pose(t)["pad"])                     # 肘墊
    sc.poly("m", lambda t: pose(t)["handle"])                  # 握把
    return sc


def ab_crunch():
    pose = memo(lambda t: ac_pose(prog(t)))

    # 正確
    sc = ac_scene("腹部訓練機動畫：坐好、手肘靠墊、手只扶著握把，用腹部把上身往前捲 2 秒、停 1 秒、慢慢回來 3 秒",
                  2.0, pose)
    sc.dot("#eef0f3", lambda t: pose(t)["head"], 13)
    sc.poly("t", lambda t: pose(t)["spine"])
    sc.poly("p", lambda t: AC_LEGS)
    sc.poly("p", lambda t: pose(t)["arm"])
    curved_arrow(sc, (140, 130), 125, 40, 65, W_PUSH)
    curved_arrow(sc, (140, 130), 125, 65, 40, W_BACK)
    phase_labels(sc, 10, 30, "往前捲 2 秒", "慢慢回來 3 秒")
    mark = [(1.4, PUSH + HOLD)]
    sc.marker(1, lambda t: at(pose(t)["S"], pose(t)["top"], 9, 0), "脖子放鬆", 166, 42, anchor="end", win=mark)
    sc.marker(2, lambda t: pose(t)["arm"][2], "手只扶著", 222, 110, win=mark)
    correct = sc

    # 錯誤 ①：用脖子帶動——頭和脖子先往前往下低（約 1.1 秒就低到底），接著手臂把握把往下拉，上身幾乎沒捲
    # 灰色虛線＝正確的上身曲線和頭（跟著正確節奏同步捲）；畫在手臂、肘墊上面才不會被擋住，但在白色上身下面（重疊時不會變成條紋）。
    nk = lambda t: min(1.0, 1.6 * prog(t))
    pose1 = memo(lambda t: ac_pose(0.06 * prog(t), arm_extra=20.0 * prog(t), neck=72.0 * nk(t)))
    ok = memo(lambda t: ac_pose(prog(t)))
    sc = ac_scene("錯誤示範：腹部訓練機用脖子帶動，頭先往前低、手臂把握把往下拉，上身幾乎沒有捲起來", 2.5, pose1)
    sc.poly("r", lambda t: pose1(t)["arm"])
    sc.poly("g", lambda t: ok(t)["spine"])
    sc.poly("g", lambda t: circle_pts(ok(t)["head"], 13))
    sc.poly("p", lambda t: pose1(t)["spine"])
    sc.poly("p", lambda t: AC_LEGS)
    # 頭和紅色手臂會疊在一起：頭畫成白色蓋在手臂上面，外面加紅圈＋紅色脖子，才分得出頭和手
    sc.poly("r", lambda t: [pose1(t)["S"], pose1(t)["head"]])
    sc.dot("#eef0f3", lambda t: pose1(t)["head"], 13)
    sc.ring(RED, lambda t: pose1(t)["head"], 13)
    sc.cross()
    top_label(sc, "用脖子帶動")
    ghost_caption(sc, "灰色虛線＝正確：用腹部把上身捲起來")
    wrong1 = sc

    # 錯誤 ②：用手臂甩——手臂用力拉、0.4 秒就甩下去；6 秒內做兩下
    def yank(x):
        if x <= 0.4:
            return ease(x / 0.4)
        if x <= 0.8:
            return 1.0
        if x <= 2.0:
            return 1.0 - ease((x - 0.8) / 1.2)
        return 0.0
    y = reps([0.5, 3.3], yank)
    pose2 = memo(lambda t: ac_pose(y(t), arm_extra=22.0 * y(t)))
    sc = ac_scene("錯誤示範：腹部訓練機用手臂用力拉，0.4 秒就甩下去", 1.0, pose2)
    sc.dot("#eef0f3", lambda t: pose2(t)["head"], 13)
    sc.poly("p", lambda t: pose2(t)["spine"])
    sc.poly("p", lambda t: AC_LEGS)
    sc.poly("r", lambda t: pose2(t)["arm"])
    sc.cross()
    top_label(sc, "用手臂甩")
    sc.text("0.4 秒甩下去", 20, 70, RED, size=14)
    ghost_caption(sc, "正確：手只扶著，用腹部慢慢捲")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"back_ext": back_ext, "pullover": pullover, "ab_crunch": ab_crunch}
