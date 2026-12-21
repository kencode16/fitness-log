"""下拉、T 槓划船、輔助引體的動畫（lat_pulldown、tbar_row、assist_pullup）。

三種都是側面看、人面向右；人和機台的位置、比例、黃色（練到的肌肉）沿用 v1.3.0 的靜態圖。
手肘用 ik() 反算，上臂、前臂、上身、大腿、小腿長度全程固定。
"""
import math

from .core import (HOLD, PUSH, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ease, ghost_caption, ik, lerp,
                   lerp2, phase_labels, prog, tempo_prog, top_label, view_label)

MCOL = "#5b6470"   # 機台關節、滑輪
SKIN = "#eef0f3"   # 頭


def rot(v, deg):
    """把向量 v 在畫面座標（y 往下）裡轉 deg 度（正＝看起來順時針）。"""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def polar(base, deg, r):
    a = math.radians(deg)
    return (base[0] + r * math.cos(a), base[1] + r * math.sin(a))


def keyframes(keys):
    """關鍵格 [(秒, 值), ...] 之間用緩進緩出補成平順的曲線，回傳 f(t)。"""
    def f(t):
        if t <= keys[0][0]:
            return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t <= t1:
                return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
        return keys[-1][1]
    return f


# ───────────────────────── 滑輪下拉（側面，人面向右） ─────────────────────────
LAT_HIP = (150.0, 144.0)
LAT_TORSO = 64.3
LAT_LEAN = 5.4                  # 原圖上身微微往後傾的角度（度）
LAT_UA, LAT_FA = 36.0, 34.0
LAT_HAND0 = (164.0, 22.0)       # 起點：手在臉的前上方、手臂快伸直
LAT_HAND1_REL = (14.0, 15.0)    # 拉到底：手在肩膀前下方（上胸前），跟著上身的角度轉
LAT_PULLEY = (170.0, 10.0)


def lat_dir(lean):
    a = math.radians(lean)
    return (-math.sin(a), -math.cos(a))


def lat_shoulder(lean=LAT_LEAN):
    return add(LAT_HIP, lat_dir(lean), LAT_TORSO)


def lat_head(lean=LAT_LEAN, nod=0.0):
    """nod＞0＝頭往前低。"""
    return add(lat_shoulder(lean), lat_dir(lean + 2.4 - nod), 22.2)


def lat_hand_end(lean=LAT_LEAN):
    return add(lat_shoulder(lean), rot(LAT_HAND1_REL, -(lean - LAT_LEAN)))


def lat_bar(hand):
    return [(hand[0] - 3, hand[1]), (hand[0] + 27, hand[1])]


def lat_bar_mid(hand):
    return (hand[0] + 12, hand[1])


def lat_bar_short(hand):
    """錯誤①用的橫桿：以手為中心的一小段（橫桿要躲在頭後面）。"""
    return [(hand[0] - 14, hand[1]), (hand[0] + 14, hand[1])]


def lat_machine(sc, hand_fn, bar_sty="m", bar_fn=lat_bar, mid_fn=lat_bar_mid):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(145, 152), (145, 182)])
    sc.poly("f", lambda t: [(280, 10), (280, 182)])
    sc.poly("f", lambda t: [(280, 10), (170, 10)])
    sc.poly("f", lambda t: [(204, 132), (280, 132)])
    sc.poly("m", lambda t: [(120, 152), (168, 152)])                      # 座椅
    sc.poly("m", lambda t: [(180, 132), (204, 132)])                      # 大腿壓墊
    sc.poly("c", lambda t: [LAT_PULLEY, mid_fn(hand_fn(t))])              # 纜繩
    sc.dot(MCOL, lambda t: LAT_PULLEY, 5)                                 # 滑輪
    sc.poly(bar_sty, lambda t: bar_fn(hand_fn(t)))                        # 橫桿（跟著手）


def lat_legs(sc):
    sc.poly("p", lambda t: [LAT_HIP, (200, 140), (204, 178)])


def lat_wrong_title(sc, txt):
    """下拉機的機架在 x=280：紅叉放到機架右邊，標題放在機架裡面、紅叉的左下方。"""
    sc.cross(287, 16, 22)
    sc.text(txt, 274, 58, RED, size=15, anchor="end")


def lat_pulldown():
    h_end = lat_hand_end()
    hand = lambda t: lerp2(LAT_HAND0, h_end, prog(t))
    elbow = lambda t: ik(lat_shoulder(), hand(t), LAT_UA, LAT_FA, +1)

    # 正確
    sc = Scene("滑輪下拉動畫：大腿用壓墊固定、上身微微後傾不動，把橫桿往下拉 2 秒到上胸前、停 1 秒、慢慢放回 3 秒",
               still=2.5)
    lat_machine(sc, hand)
    sc.dot(SKIN, lambda t: lat_head(), 13)
    sc.poly("t", lambda t: [LAT_HIP, lat_shoulder()])
    lat_legs(sc)
    sc.poly("p", lambda t: [lat_shoulder(), elbow(t), hand(t)])
    sc.arrow((208, 36), (208, 80), win=W_PUSH)
    sc.arrow((208, 80), (208, 36), win=W_BACK)
    phase_labels(sc, 16, 34, "往下拉 2 秒", "慢慢放回 3 秒")
    mk = [(1.2, PUSH + HOLD)]
    sc.marker(1, lambda t: lat_bar_mid(hand(t)), "拉到上胸前", 198, 113, win=mk)
    # 紅點 ② 放在上身下段：1.5 秒左右手肘會經過上身中段
    sc.marker(2, lambda t: add(LAT_HIP, lat_dir(LAT_LEAN), LAT_TORSO * 0.22), "上身穩住", 134, 139,
              anchor="end", win=mk)
    correct = sc

    # 錯誤①：橫桿從頭頂正上方往下、走頭的後面拉到後頸，頭被迫往前低。
    # 橫桿、手臂先畫、頭最後畫（頭蓋在上面），看起來就是橫桿躲在頭後面。
    W0, W1 = (146.0, 14.0), (128.0, 70.0)      # 起點：手臂幾乎伸直、在頭頂正上方；終點：後腦勺下面
    hand1 = lambda t: lerp2(W0, W1, prog(t))
    nod1 = lambda t: 42.0 * prog(t)
    elbow1 = lambda t: ik(lat_shoulder(), hand1(t), LAT_UA, LAT_FA, -1)
    sc = Scene("錯誤示範：滑輪下拉把橫桿走頭的後面拉到脖子後面，頭被迫往前低", still=2.5)
    lat_machine(sc, hand1, bar_sty="r", bar_fn=lat_bar_short, mid_fn=lambda h: h)
    # 灰色虛線＝正確路線：橫桿在臉的前面直直往下、拉到上胸前
    sc.poly("g", lambda t: [lat_bar_mid(add(LAT_HAND0, (0, 8))), lat_bar_mid(add(h_end, (0, -8)))])
    sc.poly("g", lambda t: lat_bar(h_end))
    sc.poly("r", lambda t: [lat_shoulder(), elbow1(t), hand1(t)])
    sc.poly("t", lambda t: [LAT_HIP, lat_shoulder()])
    lat_legs(sc)
    sc.dot(SKIN, lambda t: lat_head(nod=nod1(t)), 13)
    lat_wrong_title(sc, "拉到脖子後面")
    sc.text("頭被迫往前低", 186, 84, RED, size=14, win=[(1.4, 3.4)])
    ghost_caption(sc, "灰色虛線＝正確：拉到上胸前面")
    wrong1 = sc

    # 錯誤②：上身大幅往後倒，用身體把橫桿甩下來
    LEAN2 = 38.0
    lean2 = lambda t: lerp(LAT_LEAN, LEAN2, prog(t))
    hand2 = lambda t: lerp2(LAT_HAND0, lat_hand_end(LEAN2), prog(t))
    elbow2 = lambda t: ik(lat_shoulder(lean2(t)), hand2(t), LAT_UA, LAT_FA, +1)
    sc = Scene("錯誤示範：滑輪下拉時上身大幅往後倒，用身體把橫桿甩下來", still=2.5)
    lat_machine(sc, hand2)
    sc.poly("g", lambda t: [LAT_HIP, lat_shoulder()])
    sc.poly("g", lambda t: circle_pts(lat_head(), 13))
    sc.dot(SKIN, lambda t: lat_head(lean2(t)), 13)
    sc.poly("r", lambda t: [LAT_HIP, lat_shoulder(lean2(t))])
    lat_legs(sc)
    sc.poly("p", lambda t: [lat_shoulder(lean2(t)), elbow2(t), hand2(t)])
    lat_wrong_title(sc, "身體往後甩")
    ghost_caption(sc, "灰色虛線＝正確：上身微傾、拉時不再後倒")
    wrong2 = sc
    return correct, wrong1, wrong2


# ───────────────────────── T 槓划船（側面，人面向右） ─────────────────────────
TB_PIVOT = (46.0, 176.0)
TB_HIP = (108.0, 104.0)
TB_TORSO = 83.4
TB_ANG = 30.26                  # 上身和地面的夾角（原圖）
TB_UA, TB_FA = 40.0, 38.0
TB_RH, TB_RP = 144.2, 177.8     # 握把、槓片中心到支點的距離
TB_TH0, TB_TH1 = -15.0, -30.0   # 槓子的角度：起點（手快伸直）、拉到頂（槓片不碰到頭）


def tb_dir(ang):
    a = math.radians(ang)
    return (math.cos(a), -math.sin(a))


def tb_shoulder(ang=TB_ANG):
    return add(TB_HIP, tb_dir(ang), TB_TORSO)


def tb_head(ang=TB_ANG):
    return add(TB_HIP, tb_dir(ang + 0.24), 104.4)


def tb_hand(th):
    return polar(TB_PIVOT, th, TB_RH)


def tb_plate(th):
    return polar(TB_PIVOT, th, TB_RP)


def tb_machine(sc, th_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(46, 176), (46, 182)])
    sc.poly("m", lambda t: [TB_PIVOT, tb_plate(th_fn(t))])               # 槓子（繞支點轉）
    sc.poly("m", lambda t: circle_pts(tb_plate(th_fn(t)), 14))           # 槓片
    sc.dot(MCOL, lambda t: TB_PIVOT, 6)


def tb_legs(sc):
    sc.poly("p", lambda t: [TB_HIP, (130, 140), (120, 178)])


def tb_spine(bend, n=12):
    """彎腰駝背的背：從髖開始、長度固定的一段圓弧；bend＝總共彎幾度（往上拱）。"""
    a0 = TB_ANG + 0.45 * bend
    p, out = TB_HIP, [TB_HIP]
    for i in range(n):
        p = add(p, tb_dir(a0 - bend * (i + 0.5) / n), TB_TORSO / n)
        out.append(p)
    return out


# 正面看（錯誤②用）：彎腰握住槓端的把手，槓片在兩腿中間、正對著看
TF_PEL = (160.0, 108.0)          # 骨盆中點
TF_SPINE = 28.0                  # 彎腰時從正面看到的上身長度（全程固定）
TF_HALF = 24.0                   # 半個肩寬
TF_UA, TF_FA = 24.0, 22.0        # 正面看的上臂、前臂（全程固定）
TF_PLATE0, TF_LIFT = 136.0, 20.0  # 槓片中心的高度、甩上來時多高


def tbar_front_jerk():
    # 6 秒內甩兩下（每下 0.4 秒甩到頂、停 0.4 秒、1.2 秒放回），錯誤出現的時間比較長
    j1, j2 = tempo_prog(0.4, 0.4, 1.2, start=0.4), tempo_prog(0.4, 0.4, 1.2, start=3.4)
    jerk = lambda t: j1(t) + j2(t)

    def pose(r):
        """r：0＝起點、1＝甩到最高。回傳 (肩中點, 左肩, 右肩, 頭, 左手, 右手, 槓片)。"""
        tw = 22.0 * r                                       # 肩膀轉成一高一低（度）
        c = add(TF_PEL, rot((0.0, -TF_SPINE), 8.0 * r))     # 上身往一邊歪
        ls = add(c, rot((-TF_HALF, 0.0), tw))
        rs = add(c, rot((TF_HALF, 0.0), tw))
        head = add(c, rot((0.0, -4.0 - 18.0 * r), 0.5 * tw))  # 彎腰時頭在肩膀前面；上身抬起來，頭跑到肩膀上面
        plate = (160.0, TF_PLATE0 - TF_LIFT * r)
        lh, rh = add(plate, (-7.0, -23.0)), add(plate, (7.0, -23.0))
        return c, ls, rs, head, lh, rh, plate

    P = lambda t: pose(jerk(t))
    sc = Scene("錯誤示範（正面）：T 槓划船上身猛然抬起、扭轉，只花 0.4 秒就把重量甩上來", still=0.9)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("m", lambda t: [(160, 178), P(t)[6]])                                   # 槓子（朝向我們）
    for sx in (-1, 1):                                                              # 腿（不動）
        sc.poly("p", lambda t, sx=sx: [(160 + 12 * sx, 108), (160 + 26 * sx, 140), (160 + 22 * sx, 178)])
    sc.poly("p", lambda t: [(148, 108), (172, 108)])                                # 骨盆
    sc.poly("m", lambda t: circle_pts(P(t)[6], 14))                                 # 槓片（正對著看）
    sc.poly("m", lambda t: [add(P(t)[6], (-11, -23)), add(P(t)[6], (11, -23))])    # 把手
    # 灰色虛線：正確的上身（肩膀水平、高度不變）
    p0 = pose(0.0)
    sc.poly("g", lambda t: [TF_PEL, p0[0]])
    sc.poly("g", lambda t: [p0[1], p0[2]])
    sc.poly("g", lambda t: circle_pts(p0[3], 12))
    sc.poly("p", lambda t: [P(t)[1], ik(P(t)[1], P(t)[4], TF_UA, TF_FA, +1), P(t)[4]])
    sc.poly("p", lambda t: [P(t)[2], ik(P(t)[2], P(t)[5], TF_UA, TF_FA, -1), P(t)[5]])
    sc.poly("r", lambda t: [TF_PEL, P(t)[0]])
    sc.poly("r", lambda t: [P(t)[1], P(t)[2]])
    sc.dot(SKIN, lambda t: P(t)[3], 12)                 # 頭最後畫：彎腰時頭在肩膀前面
    sc.cross()
    view_label(sc, "正面看")
    top_label(sc, "身體扭轉甩上來")
    sc.text("0.4 秒就甩到頂", 22, 92, RED, size=14)
    ghost_caption(sc, "灰色虛線＝正確：上身角度固定、不扭轉")
    return sc


def tbar_row():
    th = lambda t: lerp(TB_TH0, TB_TH1, prog(t))
    hand = lambda t: tb_hand(th(t))
    elbow = lambda t: ik(tb_shoulder(), hand(t), TB_UA, TB_FA, +1)

    # 正確
    sc = Scene("T 槓划船動畫：上身前傾、背打直不動，雙手把槓往上拉 2 秒、停 1 秒、慢慢放下 3 秒", still=2.5)
    tb_machine(sc, th)
    sc.dot(SKIN, lambda t: tb_head(), 13)
    tb_legs(sc)
    sc.poly("p", lambda t: [tb_shoulder(), elbow(t), hand(t)])
    sc.poly("t", lambda t: [TB_HIP, tb_shoulder()])     # 背畫在手臂上面：拉到頂時上臂貼著背，背的線不被蓋住
    sc.arrow((252, 140), (252, 92), win=W_PUSH)
    sc.arrow((252, 92), (252, 140), win=W_BACK)
    phase_labels(sc, 216, 30, "往上拉 2 秒", "慢慢放下 3 秒")
    mk = [(1.2, PUSH + HOLD)]
    sc.marker(1, lambda t: lerp2(TB_HIP, tb_shoulder(), 0.3), "背打直", 120, 76, anchor="end", win=mk)
    sc.marker(2, lambda t: TB_HIP, "上身不動", 94, 110, anchor="end", win=mk)
    correct = sc

    # 錯誤①：拉的時候背拱成彎的
    BEND = 65.0
    bend = lambda t: BEND * prog(t)
    th1 = lambda t: lerp(TB_TH0, -24.0, prog(t))     # 背拱起來時頭會往下掉，槓片只拉到 -24 度才不會撞到頭
    sh1 = lambda t: tb_spine(bend(t))[-1]
    hand1 = lambda t: tb_hand(th1(t))
    elbow1 = lambda t: ik(sh1(t), hand1(t), TB_UA, TB_FA, +1)

    def head1(t):
        b = bend(t)
        return add(sh1(t), tb_dir(TB_ANG + 0.45 * b - b + 1.2), 21.0)   # b=0 時和原圖的頭同一個位置

    sc = Scene("錯誤示範：T 槓划船拉的時候彎腰駝背，背拱成彎的", still=2.5)
    tb_machine(sc, th1)
    sc.poly("g", lambda t: [TB_HIP, tb_shoulder()])
    sc.poly("g", lambda t: circle_pts(tb_head(), 13))
    sc.dot(SKIN, head1, 13)
    tb_legs(sc)
    sc.poly("p", lambda t: [sh1(t), elbow1(t), hand1(t)])
    sc.poly("r", lambda t: tb_spine(bend(t)))
    sc.cross()
    top_label(sc, "彎腰駝背")
    ghost_caption(sc, "灰色虛線＝正確：背打直、上身角度不變")
    wrong1 = sc

    # 錯誤②（正面看）：上身猛然抬起、扭轉，0.4 秒把重量甩上來。
    # 扭轉從側面看不出來，改畫正面：肩膀一高一低、頭往上甩，槓片一下子彈上來。
    wrong2 = tbar_front_jerk()
    return correct, wrong1, wrong2


# ───────────────────────── 輔助引體向上（側面，人面向右） ─────────────────────────
AP_HAND = (182.0, 17.0)
AP_UA, AP_FA = 33.0, 31.0
AP_SX = 150.0
AP_SY0, AP_SY1 = 70.0, 44.0     # 肩膀高度：放到底（手快伸直）、拉到頂
AP_PIVOT = (232.0, 144.0)
AP_LEVER = 72.8                 # 跪墊的支臂長度


def ap_shoulder(h):
    return (AP_SX, lerp(AP_SY0, AP_SY1, h))


def ap_body(h, tilt=0.0, kick=0.0):
    """h：0＝最低、1＝最高；tilt＞0＝屁股往前擺（度）；kick＞0＝大腿往前踢（度）。回傳 (肩, 髖, 膝, 腳, 頭)。"""
    s = ap_shoulder(h)
    hip = add(s, rot((2.0, 60.0), -tilt))
    knee = add(hip, rot((2.0, 36.0), -tilt - kick))
    foot = add(knee, rot((-46.0, 2.0), -tilt - kick))
    head = add(s, rot((-1.0, -22.0), -tilt))
    return s, hip, knee, foot, head


def ap_pad(h):
    """跪墊（跟著膝蓋上下，支臂繞支點轉）：回傳墊子右端。"""
    y = ap_shoulder(h)[1] + 105.0
    x = AP_PIVOT[0] - math.sqrt(AP_LEVER ** 2 - (y - AP_PIVOT[1]) ** 2)
    return (x, y)


def ap_machine(sc, h_fn):
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    sc.poly("f", lambda t: [(232, 16), (232, 182)])
    sc.poly("f", lambda t: [(192, 16), (232, 16)])
    sc.poly("m", lambda t: [(146, 16), (192, 16)])                        # 握把
    sc.poly("f", lambda t: [ap_pad(h_fn(t)), AP_PIVOT])                   # 跪墊支臂
    sc.dot(MCOL, lambda t: AP_PIVOT, 6)
    sc.poly("m", lambda t: [add(ap_pad(h_fn(t)), (-60, 0)), ap_pad(h_fn(t))])   # 跪墊


def ap_wrong_title(sc, txt):
    """輔助引體的機架在 x=232：紅叉在機架右邊，標題放在紅叉下面（不壓到機架）。"""
    sc.cross()
    sc.text(txt, 306, 60, RED, size=15, anchor="end")


def ap_elbow(s):
    return ik(s, AP_HAND, AP_UA, AP_FA, +1)


def assist_pullup():
    body = lambda t: ap_body(prog(t))

    # 正確
    sc = Scene("輔助引體向上動畫：膝蓋跪在輔助墊上、身體穩住不擺盪，往上拉 2 秒、停 1 秒、慢慢放下 3 秒到手快伸直",
               still=0.1)
    ap_machine(sc, prog)
    sc.dot(SKIN, lambda t: body(t)[4], 13)
    sc.poly("t", lambda t: [body(t)[0], body(t)[1]])
    sc.poly("p", lambda t: list(body(t)[1:4]))
    sc.poly("p", lambda t: [body(t)[0], ap_elbow(body(t)[0]), AP_HAND])
    sc.arrow((205, 120), (205, 70), win=W_PUSH)
    sc.arrow((205, 70), (205, 120), win=W_BACK)
    phase_labels(sc, 14, 34, "往上拉 2 秒", "慢慢放下 3 秒")
    bottom = [(0.0, 0.3), (5.2, 7.0)]
    sc.marker(1, lambda t: lerp2(body(t)[0], body(t)[1], 0.5), "身體不擺盪", 132, 104, anchor="end",
              win=[(0.0, 0.8), (5.0, 7.0)])
    sc.marker(2, lambda t: ap_elbow(body(t)[0]), "放到手快伸直", 132, 64, anchor="end", win=bottom)
    correct = sc

    # 錯誤①：身體前後擺、踢腿甩上去
    lift = tempo_prog(1.0, 1.0, 2.0, start=0.5)
    tilt = keyframes([(0, 0), (0.5, -16), (1.2, 22), (2.0, -14), (2.8, 10), (3.6, -11), (4.4, 8), (5.2, -5), (6.0, 0)])
    kick = keyframes([(0, 0), (0.5, -8), (1.1, 40), (1.9, 0), (2.7, 14), (3.4, 0), (6.0, 0)])
    body1 = lambda t: ap_body(lift(t), tilt(t), kick(t))
    ok1 = lambda t: ap_body(lift(t))
    sc = Scene("錯誤示範：輔助引體向上身體前後擺盪、踢腿把身體甩上去", still=1.2)
    ap_machine(sc, lift)
    sc.poly("g", lambda t: [ok1(t)[0], ok1(t)[1]])
    sc.poly("g", lambda t: list(ok1(t)[1:4]))
    sc.dot(SKIN, lambda t: body1(t)[4], 13)
    sc.poly("r", lambda t: [body1(t)[0], body1(t)[1]])
    sc.poly("r", lambda t: list(body1(t)[1:4]))
    sc.poly("p", lambda t: [body1(t)[0], ap_elbow(body1(t)[0]), AP_HAND])
    ap_wrong_title(sc, "身體擺盪")
    ghost_caption(sc, "灰色虛線＝正確：身體穩住、直上直下")
    wrong1 = sc

    # 錯誤②：6 秒內做 3 下，一下比一下短、一下比一下快
    h2 = keyframes([(0.0, 0.0), (1.1, 1.0), (2.3, 0.3), (3.0, 1.0), (3.75, 0.6), (4.3, 1.0), (4.85, 0.75),
                    (6.0, 0.0)])
    body2 = lambda t: ap_body(h2(t))
    b0 = ap_body(0.0)
    sc = Scene("錯誤示範：輔助引體向上越做越小，一下比一下短、一下比一下快，沒有放到手快伸直", still=3.7)
    ap_machine(sc, h2)
    sc.poly("g", lambda t: [b0[0], ap_elbow(b0[0]), AP_HAND])
    sc.poly("g", lambda t: circle_pts(b0[4], 13))
    sc.dot(SKIN, lambda t: body2(t)[4], 13)
    sc.poly("t", lambda t: [body2(t)[0], body2(t)[1]])
    sc.poly("p", lambda t: list(body2(t)[1:4]))
    sc.poly("r", lambda t: [body2(t)[0], ap_elbow(body2(t)[0]), AP_HAND])
    for i, w in enumerate([(0.0, 2.3), (2.3, 3.75), (3.75, 4.85)]):
        sc.text(f"第 {i + 1} 下", 40, 110, RED, size=14, win=[w])
    ap_wrong_title(sc, "越做越小")
    ghost_caption(sc, "灰色虛線＝每一下都要放到手快伸直")
    wrong2 = sc
    return correct, wrong1, wrong2


BUILDERS = {"lat_pulldown": lat_pulldown, "tbar_row": tbar_row, "assist_pullup": assist_pullup}
