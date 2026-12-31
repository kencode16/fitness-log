"""有氧動畫的共用小工具（v1.7.0）：一圈 6 秒裡重複做幾次的連續動作、會往後跑的地面（跑步帶、路面、水面）。

有氧沒有「用力 2 秒、停 1 秒、放回 3 秒」的節奏，所以不用 core.prog／phase_labels，改用這裡的 phase()；
整圈還是 6 秒（core.DUR），同一個動作在 6 秒裡做整數次，播完接回開頭才不會跳一下。
"""
import math

from .core import DUR, GRAY_TEXT, TIMES


def phase(t, n, off=0.0):
    """第 t 秒走到第幾圈的哪裡（0～1）：6 秒做 n 次（n 要是整數），off＝起始位置（另一隻腳用 0.5）。"""
    return (t / DUR * n + off) % 1.0


def slow_label(sc, txt="放慢示範"):
    """左上角灰字：這是放慢的連續動作，不是真的速度。"""
    sc.text(txt, 22, 26, GRAY_TEXT, size=13, weight=600)


def conveyor(sc, sty, shape, length, gap, k):
    """一排等距的記號一直往前跑（跑步帶的線、路面、階梯、水波），用來看出「在前進」。

    shape(u)＝距離起點 u（0～length）的那個記號要畫的折線點；length 要是 gap 的整數倍。
    k＝6 秒前進幾個 gap（要是整數，接回開頭才不會跳）；速度＝k * gap / 6（每秒幾個單位），
    踩在地上的腳要用一樣的速度往後，不然看起來會打滑。
    記號跑到底要跳回起點的那 0.1 秒藏起來，不會看到一條線橫掃過去。
    """
    n = int(round(length / gap))
    if abs(n * gap - length) > 1e-6 or k != int(k):
        raise ValueError("length 要是 gap 的整數倍，k 要是整數")

    def pos(i, t):
        return round((i * gap + k * gap * t / DUR) % length, 6)

    for i in range(n):
        us = [pos(i, t) for t in TIMES]
        cuts = [j for j in range(len(TIMES) - 1) if us[j + 1] < us[j]]
        wins, a = [], 0.0
        for j in cuts:
            if TIMES[j] > a:
                wins.append((a, TIMES[j]))
            a = TIMES[j + 1]
        wins.append((a, DUR + 1))
        sc.poly(sty, lambda t, i=i: shape(pos(i, t)), win=wins if cuts else None)


def rot(p, c, deg):
    """點 p 繞 c 轉 deg 度（畫面上順時針為正）。"""
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))
