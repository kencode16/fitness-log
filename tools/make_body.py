#!/usr/bin/env python3
"""器材清單用的人體小圖：左邊正面、右邊背面的灰色小人，練到的肌肉塗黃，存成 illus/body/<名稱>.svg。

名稱和要塗黃的部位在下面的 FIGURES；哪個動作用哪張圖寫在 js/guides.js 的 muscles.fig。
用法：python3 -I tools/make_body.py            （全部重產）
      python3 -I tools/make_body.py quads      （只產幾張）
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "illus", "body")
HEAD = "<!-- 健身紀錄 人體小圖（原創線條圖，Claude 繪製；tools/make_body.py 產生，不要手改） -->"
BODY = "#4a525d"   # 身體（沒練到的地方）
HOT = "#ffc928"    # 練到的肌肉
LABEL = "#9aa3ae"
FONT = "-apple-system, PingFang TC, Noto Sans TC, sans-serif"
W, H = 140, 170
FRONT_X, BACK_X = 35, 105

# 要塗黃的部位：每張圖分正面（front）、背面（back）
FIGURES = {
    "quads": {"front": ["quads"], "back": []},
    "hamstrings": {"front": [], "back": ["hamstrings"]},
    "quads_glutes_hams": {"front": ["quads"], "back": ["glutes", "hamstrings"]},
    # 12-30 加的
    "chest": {"front": ["chest"], "back": []},
    "chest_delts": {"front": ["chest", "front_delts"], "back": []},
    "chest_delts_triceps": {"front": ["chest", "front_delts"], "back": ["triceps"]},
    "lats": {"front": [], "back": ["lats"]},
    "lats_midback": {"front": [], "back": ["lats", "mid_back"]},
    "lower_back": {"front": [], "back": ["lower_back"]},
    "pullup": {"front": ["biceps"], "back": ["lats", "mid_back", "rear_delts"]},
    "delts_triceps": {"front": ["front_delts"], "back": ["rear_delts", "triceps"]},
    "side_delts": {"front": ["side_delts"], "back": ["side_delts"]},
    "rear_delts": {"front": [], "back": ["rear_delts"]},
    "traps": {"front": [], "back": ["traps"]},
    "biceps": {"front": ["biceps"], "back": []},
    "triceps": {"front": [], "back": ["triceps"]},
    "adductors": {"front": ["adductors"], "back": []},
    "calves": {"front": [], "back": ["calves"]},
    "glutes": {"front": [], "back": ["glutes"]},
    "abs": {"front": ["abs"], "back": []},
    "obliques": {"front": ["obliques"], "back": []},
    "chest_triceps": {"front": ["chest"], "back": ["triceps"]},
    "obliques_abs": {"front": ["obliques", "abs"], "back": []},
    "chest_lats": {"front": ["chest"], "back": ["lats"]},
    "glute_med": {"front": [], "back": ["glute_med"]},
    # 12-31 加的（v1.7.0）
    "forearms": {"front": ["forearms"], "back": []},
    "tibialis": {"front": ["tibialis"], "back": []},
    "neck": {"front": ["neck_front"], "back": ["neck"]},
    "glutes_hams": {"front": [], "back": ["glutes", "hamstrings"]},
    "lower_back_glutes": {"front": [], "back": ["lower_back", "glutes"]},
    "delts_glutes_quads": {"front": ["front_delts", "quads"], "back": ["rear_delts", "glutes"]},
    "traps_glutes_quads": {"front": ["quads"], "back": ["traps", "glutes"]},
    # 12-31 有氧用的（v1.7.0）
    "legs_all": {"front": ["quads"], "back": ["glutes", "hamstrings", "calves"]},
    "quads_glutes_hams_back": {"front": ["quads"], "back": ["mid_back", "glutes", "hamstrings"]},
    "swim": {"front": ["front_delts", "obliques"], "back": ["lats", "rear_delts"]},
    "whole": {"front": ["whole"], "back": ["whole"]},   # 橢圓機：原文只寫上半身和下半身，不挑肌肉，頭以外整個塗
}


def fmt(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def line(x1, y1, x2, y2, w, color):
    return (f'  <polyline points="{fmt(x1)},{fmt(y1)} {fmt(x2)},{fmt(y2)}" stroke="{color}" '
            f'stroke-width="{fmt(w)}" stroke-linecap="round" fill="none"/>')


def poly(pts, color):
    return f'  <polygon points="{" ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)}" fill="{color}"/>'


def both(cx, fn):
    """左右各畫一次（fn 收 s＝-1 左邊、+1 右邊）。"""
    return fn(cx, -1) + fn(cx, 1)


def base(cx):
    """灰色小人：頭、軀幹、手、腳（正面背面同一個外形）。"""
    out = [f'  <circle cx="{fmt(cx)}" cy="13" r="8.5" fill="{BODY}"/>',
           poly([(cx - 3.5, 20), (cx + 3.5, 20), (cx + 3.5, 27), (cx - 3.5, 27)], BODY),
           poly([(cx - 14, 26), (cx + 14, 26), (cx + 12, 48), (cx + 10, 64), (cx + 12, 75),
                 (cx - 12, 75), (cx - 10, 64), (cx - 12, 48)], BODY)]
    out += both(cx, lambda c, s: [line(c + s * 17, 29, c + s * 20, 50, 7, BODY),
                                  line(c + s * 20, 51, c + s * 22, 70, 6, BODY),
                                  line(c + s * 6.5, 77, c + s * 7.5, 103, 10, BODY),
                                  line(c + s * 7.5, 105, c + s * 7.5, 131, 7.5, BODY)])
    return out


# 每個部位怎麼畫（cx＝那個小人的中線）
REGIONS = {
    # 正面
    "chest": lambda cx: both(cx, lambda c, s: [poly([(c + s * 12.5, 29), (c + s * 1, 29), (c + s * 1, 41), (c + s * 11, 41)], HOT)]),
    "front_delts": lambda cx: both(cx, lambda c, s: [f'  <circle cx="{fmt(c + s * 16.5)}" cy="29" r="4" fill="{HOT}"/>']),
    "biceps": lambda cx: both(cx, lambda c, s: [line(c + s * 17.5, 33, c + s * 19.5, 46, 5, HOT)]),
    "forearms": lambda cx: both(cx, lambda c, s: [line(c + s * 20.3, 54, c + s * 21.6, 66, 4.5, HOT)]),
    "abs": lambda cx: [poly([(cx - 5, 44), (cx + 5, 44), (cx + 5, 63), (cx - 5, 63)], HOT)],
    "obliques": lambda cx: both(cx, lambda c, s: [poly([(c + s * 11.8, 45), (c + s * 5.5, 47), (c + s * 5.5, 64), (c + s * 9.8, 64)], HOT)]),
    "quads": lambda cx: both(cx, lambda c, s: [line(c + s * 6.5, 80, c + s * 7.3, 99, 8, HOT)]),
    "adductors": lambda cx: both(cx, lambda c, s: [line(c + s * 4, 80, c + s * 5, 97, 5, HOT)]),
    "tibialis": lambda cx: both(cx, lambda c, s: [line(c + s * 8.3, 108, c + s * 8.3, 124, 3.5, HOT)]),
    # 正面、背面都看得到（肩膀最外側）
    "side_delts": lambda cx: both(cx, lambda c, s: [line(c + s * 18.2, 28.5, c + s * 19.4, 37, 5.5, HOT)]),
    # 背面
    "mid_back": lambda cx: [poly([(cx - 7, 28), (cx + 7, 28), (cx + 3, 42), (cx - 3, 42)], HOT)],
    "traps": lambda cx: [poly([(cx - 8, 22), (cx + 8, 22), (cx + 12, 28), (cx, 41), (cx - 12, 28)], HOT)],
    "rear_delts": lambda cx: both(cx, lambda c, s: [f'  <circle cx="{fmt(c + s * 16.5)}" cy="29" r="4" fill="{HOT}"/>']),
    "lats": lambda cx: both(cx, lambda c, s: [poly([(c + s * 12.5, 36), (c + s * 3, 44), (c + s * 4, 58), (c + s * 10.5, 56)], HOT)]),
    "triceps": lambda cx: both(cx, lambda c, s: [line(c + s * 17.5, 33, c + s * 19.5, 46, 5, HOT)]),
    "lower_back": lambda cx: [poly([(cx - 7, 49), (cx + 7, 49), (cx + 7, 67), (cx - 7, 67)], HOT)],
    "glutes": lambda cx: both(cx, lambda c, s: [poly([(c + s * 12, 66), (c + s * 0.8, 66), (c + s * 0.8, 80), (c + s * 11, 80)], HOT)]),
    "glute_med": lambda cx: both(cx, lambda c, s: [poly([(c + s * 10.2, 62), (c + s * 3.5, 64), (c + s * 6, 72), (c + s * 11.9, 76)], HOT)]),
    "hamstrings": lambda cx: both(cx, lambda c, s: [line(c + s * 6.7, 84, c + s * 7.3, 100, 8, HOT)]),
    "calves": lambda cx: both(cx, lambda c, s: [line(c + s * 7.5, 108, c + s * 7.5, 120, 7, HOT)]),
    "whole": lambda cx: [s.replace(BODY, HOT) for s in base(cx)[1:]],
    "neck": lambda cx: [line(cx, 21.5, cx, 25.5, 7.5, HOT)],
    "neck_front": lambda cx: [line(cx, 21.5, cx, 25.5, 7.5, HOT)],
}
FRONT_ONLY = {"chest", "front_delts", "biceps", "forearms", "abs", "obliques", "quads", "adductors", "tibialis", "neck_front"}
BOTH_SIDES = {"side_delts", "whole"}


def render(name):
    fig = FIGURES[name]
    out = [HEAD,
           f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true">']
    for cx, side in ((FRONT_X, "front"), (BACK_X, "back")):
        out += base(cx)
        for r in fig[side]:
            if r not in BOTH_SIDES and (r in FRONT_ONLY) != (side == "front"):
                raise SystemExit(f"{name}：{r} 不是畫在{'正' if side == 'front' else '背'}面的部位")
            out += REGIONS[r](cx)
    for cx, t in ((FRONT_X, "正面"), (BACK_X, "背面")):
        out.append(f'  <text x="{cx}" y="{H - 6}" fill="{LABEL}" font-size="22" font-weight="700" '
                   f'font-family="{FONT}" text-anchor="middle">{t}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main(names):
    os.makedirs(OUT, exist_ok=True)
    bad = [n for n in names if n not in FIGURES]
    if bad:
        raise SystemExit(f"不認得的圖：{bad}（可用：{', '.join(FIGURES)}）")
    for n in names or sorted(FIGURES):
        p = os.path.join(OUT, f"{n}.svg")
        t = render(n)
        with open(p, "w", encoding="utf-8") as f:
            f.write(t)
        print(os.path.relpath(p, ROOT), len(t.encode()), "bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
