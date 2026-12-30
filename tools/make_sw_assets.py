#!/usr/bin/env python3
"""把 illus/ 底下的圖列進 sw.js 的離線快取清單（圖多了，手動列容易漏）。

用法（在專案根目錄）：python3 -I tools/make_sw_assets.py
只換掉 sw.js 裡 'illus/…' 那一段，其他行不動；新增、刪除示意圖之後跑一次。
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GROUPS = [
    ("illus", "器材示意圖（js/guides.js 的動作類型，一種一張）"),
    ("illus/anim", "動畫示意圖（tools/make_anim.py 產生；<動作>-1、-2 是常見錯誤的錯誤示範，找不到來源的那個沒有）"),
    ("illus/thumb", "器材清單縮圖（tools/make_thumbs.py 產生）"),
    ("illus/body", "人體小圖（tools/make_body.py 產生）"),
]


def main():
    p = os.path.join(ROOT, "sw.js")
    lines = open(p, encoding="utf-8").read().split("\n")
    idx = [i for i, ln in enumerate(lines) if re.match(r"\s+'illus/", ln)]
    a, b = idx[0], idx[-1]
    while lines[a - 1].lstrip().startswith("//"):
        a -= 1
    inside = lines[a:b + 1]
    if any(not re.match(r"\s+('illus/|//)", ln) for ln in inside):
        raise SystemExit("sw.js 的圖片清單中間夾了別的東西，請先看過再改")
    out, n = [], 0
    for folder, note in GROUPS:
        out.append(f"  // {note}")
        names = sorted((f[:-4] for f in os.listdir(os.path.join(ROOT, folder)) if f.endswith(".svg")),
                       key=lambda s: (re.sub(r"-\d$", "", s), s))
        out += [f"  '{folder}/{x}.svg'," for x in names]
        n += len(names)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines[:a] + out + lines[b + 1:]))
    print(f"sw.js：{n} 張圖")


if __name__ == "__main__":
    main()
