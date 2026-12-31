"""繩索夾胸的動畫（cable_fly，v1.7.0，12-31 做的）：站在兩根立柱中間，把高處滑輪的握把往前下方夾。

跟蝴蝶機夾胸（push.py 的 pec_fly）同一套想法：正確動畫正面看、錯誤①側面看、錯誤②從上面看。
三張圖的手臂都用同一組 3D 座標算，再投影到畫面：
  座標（X 往左右, Y 往下, Z 往人的前方），原點在髖的正中間、Y＝畫面高度。
  肩到手的 3D 距離固定（CF_REACH），所以手肘全程維持同一個微彎角度——這是「飛鳥」不是「推」。
透視縮短：手臂往前伸、往旁邊開時，畫面上的長度會變，3D 裡的實際長度固定；上身在側面圖裡長度也固定。
"""
import math

from .core import (DUR, GRAY_TEXT, RED, W_BACK, W_PUSH, Scene, add, circle_pts, ghost_caption, lerp,
                   phase_labels, prog, tempo_prog, top_label, view_label)

WHITE = "#eef0f3"
JOINT = "#5b6470"

# 人的尺寸（跟 ground.py 的站姿一樣）
CF_SHIN, CF_THIGH, CF_TORSO = 37.0, 39.0, 48.0
CF_UA, CF_FA = 30.0, 28.0
CF_HEAD_R, CF_HEAD_OFF = 12.0, 21.0
CF_SHW, CF_HIPW = 20.0, 9.0                 # 肩、髖離身體中線
CF_HIP_Y, CF_SOLE = 102.5, 182.0
CF_FEET = {-1: (-15.0, 18.0), 1: (15.0, -18.0)}     # 腳踝 (X, Z)：右腳（畫面左邊）在前、左腳在後

# 手臂：手肘固定彎成 150 度；th＝上手臂往前轉幾度（0＝平舉在兩側、90＝正前方），ph＝往下斜幾度
CF_BEND = 150.0
CF_REACH = math.sqrt(CF_UA ** 2 + CF_FA ** 2 - 2 * CF_UA * CF_FA * math.cos(math.radians(CF_BEND)))
CF_PH0, CF_PH1 = 3.0, 34.0                  # 打開時約肩膀高、夾到底時在比胸口低的位置
CF_TH0 = 8.0                                # 打開到底：手和手肘大約跟身體齊平
CF_GAP = 5.0                                # 夾到底：手離中線多遠（兩個握把剛好碰到）
CF_TH1 = math.degrees(math.acos((CF_GAP - CF_SHW) / (CF_REACH * math.cos(math.radians(CF_PH1)))))

CF_PULLEY = (120.0, 20.0, -50.0)            # 滑輪：在兩側、比肩膀高、在身體後面一點


# ───────────────────────── 小工具 ─────────────────────────
def unit(v):
    d = math.sqrt(sum(c * c for c in v))
    return tuple(c / d for c in v)


def ik3(base, tip, a, b, pole):
    """3D 兩節連桿：關節往 pole 那個方向彎（跟 ground.py 的一樣）。"""
    v = tuple(q - p for p, q in zip(base, tip))
    d = math.sqrt(sum(c * c for c in v))
    d = max(min(d, a + b - 1e-6), abs(a - b) + 1e-6)
    n = unit(v)
    along = (a * a + d * d - b * b) / (2 * d)
    h = math.sqrt(max(0.0, a * a - along * along))
    k = sum(p * c for p, c in zip(pole, n))
    side = unit(tuple(p - k * c for p, c in zip(pole, n)))
    return tuple(p + c * along + s * h for p, c, s in zip(base, n, side))


def cf_up(lean, k):
    """上身方向上離髖 k 的點 (Y, Z)；lean＝往前傾幾度。"""
    a = math.radians(lean)
    return CF_HIP_Y - k * math.cos(a), k * math.sin(a)


def cf_arm(p, side, lean=0.0, th0=CF_TH0):
    """p＝0 打開到底、1 夾到底。回傳 3D 的 (肩, 肘, 手)。"""
    y, z = cf_up(lean, CF_TORSO)
    sh = (side * CF_SHW, y, z)
    th, ph = math.radians(lerp(th0, CF_TH1, p)), math.radians(lerp(CF_PH0, CF_PH1, p))
    hand = (sh[0] + side * CF_REACH * math.cos(ph) * math.cos(th), sh[1] + CF_REACH * math.sin(ph),
            sh[2] + CF_REACH * math.cos(ph) * math.sin(th))
    # 手肘：打開時朝後下方，跟著手臂轉，夾到前面時朝外下方
    el = ik3(sh, hand, CF_UA, CF_FA, (side * math.sin(th), 0.6, -math.cos(th)))
    return sh, el, hand


def cf_leg(side):
    """3D 的 (髖, 膝, 腳踝)：膝蓋微彎、往前。"""
    x, z = CF_FEET[side]
    hip, ankle = (side * CF_HIPW, CF_HIP_Y, 0.0), (x, CF_SOLE - 7.0, z)
    return hip, ik3(hip, ankle, CF_THIGH, CF_SHIN, (side * 0.15, 0.0, 1.0)), ankle


def cf_pull(p, lean=0.0, th0=CF_TH0):
    """滑輪到手的 3D 距離（纜繩拉出多少，配重片就升多少）。"""
    return math.dist(cf_arm(p, 1, lean, th0)[2], CF_PULLEY)


def cf_stirrup(sc, pulley, hand_fn):
    """纜繩＋D 型握把：纜繩繃緊，所以握把的扣環一定在手→滑輪的直線上。"""
    def parts(t):
        h = hand_fn(t)
        d = math.dist(h, pulley)
        u = ((pulley[0] - h[0]) / d, (pulley[1] - h[1]) / d)
        n = (-u[1], u[0])
        return h, add(h, u, 12.0), add(h, n, 6.5), add(h, n, -6.5)
    sc.poly("c", lambda t: [pulley, parts(t)[1]])
    sc.poly("c", lambda t: [parts(t)[2], parts(t)[1], parts(t)[3]])
    sc.poly("m", lambda t: [parts(t)[2], parts(t)[3]])


def cf_stack(sc, x, rise):
    """立柱上的配重片：最下面一片不動，上面兩片跟著升。"""
    sc.poly("m", lambda t: [(x - 9, 172), (x + 9, 172)])
    for y in (160, 148):
        sc.poly("m", lambda t, y=y: [(x - 9, y - rise(t)), (x + 9, y - rise(t))])


# ───────────────────────── 正面看（正確動畫） ─────────────────────────
CF_CX = 160.0
CF_PEC = [(8.0, 9.0), (16.0, 9.0), (15.5, 16.0), (11.0, 20.0), (8.0, 18.5), (8.0, 9.0), (11.5, 14.5)]   # 離胸口上緣中點
CF_K = 0.15                                 # 往前（朝看的人）的距離畫成往下偏多少


def cf_front(q):
    return (CF_CX + q[0], q[1] + CF_K * q[2])


def cf_correct():
    p = prog
    sc = Scene("繩索夾胸動畫（正面）：站在兩邊高處滑輪中間，雙腳前後站穩、身體直立，手肘微彎，把兩邊握把往前下方夾 2 秒、"
               "兩手在比胸口低的位置碰在一起停 1 秒、慢慢打開 3 秒", 0.9)
    rise = lambda t: 0.5 * (cf_pull(p(t)) - cf_pull(0.0))      # 配重片只升纜繩拉出長度的一半，免得兩邊動太大搶走注意
    sc.poly("f", lambda t: [(12, 182), (308, 182)])
    for s in (-1, 1):
        px, py = cf_front((s * CF_PULLEY[0], *CF_PULLEY[1:]))
        col = CF_CX + s * 139
        sc.poly("f", lambda t, col=col, px=px, py=py: [(col, 182), (col, py - 5), (px, py - 5)])
        cf_stack(sc, col, rise)
    for s in (1, -1):                                           # 先畫後面那隻腳
        sc.poly("p", lambda t, s=s: [cf_front(q) for q in cf_leg(s)])
        fx, fy = cf_front(cf_leg(s)[2])
        sc.poly("p", lambda t, s=s, fx=fx, fy=fy: [(fx, fy + 1.5), (fx + s * 6, fy + 3.0)])
    sc.poly("p", lambda t: [cf_front((s * CF_HIPW, CF_HIP_Y, 0)) for s in (-1, 1)])
    sh_y = CF_HIP_Y - CF_TORSO
    sc.poly("p", lambda t: [(CF_CX, CF_HIP_Y), (CF_CX, sh_y)])
    sc.poly("p", lambda t: [(CF_CX - CF_SHW, sh_y), (CF_CX + CF_SHW, sh_y)])
    sc.dot(WHITE, lambda t: (CF_CX, sh_y - CF_HEAD_OFF), CF_HEAD_R)
    for s in (-1, 1):                                           # 胸大肌：左右各一塊（線畫粗到幾乎填滿，縮圖才看得到）
        sc.poly("t", lambda t, s=s: [(CF_CX + s * x, sh_y + y) for x, y in CF_PEC])
    for s in (-1, 1):
        pul = cf_front((s * CF_PULLEY[0], *CF_PULLEY[1:]))
        cf_stirrup(sc, pul, lambda t, s=s: cf_front(cf_arm(p(t), s)[2]))
        sc.dot(JOINT, lambda t, pul=pul: pul, 6)
        sc.poly("p", lambda t, s=s: [cf_front(q) for q in cf_arm(p(t), s)])
    for s in (-1, 1):
        a, b = (CF_CX + s * 80, 92), (CF_CX + s * 50, 110)
        sc.arrow(a, b, win=W_PUSH)
        sc.arrow(b, a, win=W_BACK)
    phase_labels(sc, 41, 144, "往中間夾 2 秒", "慢慢打開 3 秒")
    # ① 在兩手還沒併攏的時候出現（併攏後手和握把就在紅點的位置，會互相蓋住）；② 只在打開到底前後
    sc.marker(1, lambda t: (CF_CX, sh_y + 34), "身體直立", 196, 144, win=[(0.3, 1.35), (4.05, 5.6)])
    sc.marker(2, lambda t: cf_front(cf_arm(p(t), 1)[2]), "別開過頭", 184, 34, win=[(0.0, 0.5), (4.5, DUR + 1)])
    return sc


# ───────────────────────── 側面看（錯誤①：身體往前傾） ─────────────────────────
CF_SX = 146.0                               # 髖在畫面上的左右位置
CF_LEAN = 28.0


def cf_side(q):
    """側面、人面向右：稍微從斜前方看，近的那隻手（X 負的）偏左下一點，兩隻手才分得開。"""
    return (CF_SX + q[2] + 0.10 * q[0], q[1] - 0.07 * q[0])


def cf_wrong_lean():
    p = prog
    lean = lambda t: CF_LEAN * prog(t)
    sc = Scene("錯誤示範（側面看）：繩索夾胸重量太重，夾的時候上身越來越往前倒", 2.5)
    sc.poly("f", lambda t: [(25, 182), (300, 182)])
    pul = (CF_SX + CF_PULLEY[2], CF_PULLEY[1])
    col = pul[0] - 20
    sc.poly("f", lambda t: [(col, 182), (col, pul[1] - 5), (pul[0], pul[1] - 5)])
    cf_stack(sc, col, lambda t: 0.5 * (cf_pull(p(t), lean(t)) - cf_pull(0.0)))
    body = lambda k, a: (lambda y, z: (CF_SX + z, y))(*cf_up(a, k))

    def arm(s):
        cf_stirrup(sc, pul, lambda t: cf_side(cf_arm(p(t), s, lean(t))[2]))
        sc.poly("p", lambda t: [cf_side(q) for q in cf_arm(p(t), s, lean(t))])

    def leg(s):
        sc.poly("p", lambda t: [cf_side(q) for q in cf_leg(s)])
        a = cf_side(cf_leg(s)[2])
        sc.poly("p", lambda t: [add(a, (-4, 2.5)), add(a, (17, 2.5))])

    arm(1)                                  # 遠的那隻手在身體後面
    leg(1)
    sc.poly("g", lambda t: [body(0, 0), body(CF_TORSO, 0)])
    sc.poly("g", lambda t: circle_pts(body(CF_TORSO + CF_HEAD_OFF, 0), CF_HEAD_R))
    sc.dot(WHITE, lambda t: body(CF_TORSO + CF_HEAD_OFF, lean(t)), CF_HEAD_R)
    leg(-1)
    sc.poly("r", lambda t: [body(0, 0), body(CF_TORSO, lean(t))])
    arm(-1)
    sc.dot(JOINT, lambda t: pul, 6)
    sc.cross()
    view_label(sc, "側面看")
    top_label(sc, "身體往前傾")
    ghost_caption(sc, "灰色虛線＝正確：身體直立；太重就減重")
    return sc


# ───────────────────────── 從上面看（錯誤②：手開過頭） ─────────────────────────
CF_TY, CF_TK = 122.0, 1.35                  # 身體平面的高度、放大倍數（往前＝畫面往上）
CF_OVER = -32.0                             # 打開過頭：手臂往後超過身體幾度


def cf_top(q):
    return (CF_CX + CF_TK * q[0], CF_TY - CF_TK * q[2])


def cf_wrong_open():
    p2 = tempo_prog(1.8, 0.4, 2.4, start=0.6)                  # 打開過頭的樣子多停一下
    arm = lambda t, s: [cf_top(q) for q in cf_arm(p2(t), s, 0.0, CF_OVER)]
    sc = Scene("錯誤示範（從上面看）：繩索夾胸往外打開時，手往後超過身體", 5.8)
    sc.text("前面", CF_CX, 44, GRAY_TEXT, size=12, anchor="middle", weight=600)
    sc.poly("g", lambda t: [(36, CF_TY), (284, CF_TY)])         # 身體的平面
    pul = {s: (CF_CX + s * 138, CF_TY + 16) for s in (-1, 1)}
    for s in (-1, 1):
        x, y = pul[s]
        sc.poly("f", lambda t, x=x, y=y, s=s: [(x, y), (x + s * 13, y)])
        sc.poly("m", lambda t, x=x, y=y, s=s: [(x + s * 13, y - 9), (x + s * 13, y + 9)])
    sc.poly("p", lambda t: [cf_top((s * CF_SHW, 0, 0)) for s in (-1, 1)])
    sc.dot(WHITE, lambda t: (CF_CX, CF_TY - 2), 14)
    for s in (-1, 1):
        cf_stirrup(sc, pul[s], lambda t, s=s: arm(t, s)[2])
        sc.dot(JOINT, lambda t, s=s: pul[s], 6)
        sc.poly("r", lambda t, s=s: arm(t, s))
        sc.ring(RED, lambda t, s=s: arm(t, s)[2], 13, win=[(0.0, 1.15), (4.35, DUR + 1)])
    sc.cross()
    view_label(sc, "從上面看")
    top_label(sc, "手開過頭")
    ghost_caption(sc, "灰色虛線＝正確：打開到跟身體齊平就停")
    return sc


def cable_fly():
    return cf_correct(), cf_wrong_lean(), cf_wrong_open()


BUILDERS = {"cable_fly": cable_fly}
