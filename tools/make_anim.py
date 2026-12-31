#!/usr/bin/env python3
"""產生「怎麼操作」的動畫示意圖（SMIL 動畫 SVG，原創線條圖，Claude 繪製）。

用法（在專案根目錄）：
    python3 -I tools/make_anim.py                       # 全部動作
    python3 -I tools/make_anim.py chest_press pec_fly   # 只產這幾種

會寫出：
    illus/anim/<動作>.svg        正確動作的動畫（照節奏：用力 2 秒、停 1 秒、放回 3 秒；紅色 ①② 是容易做錯的地方）
    illus/anim/<動作>-1.svg      錯誤示範 ①（最容易受傷的）；找不到權威來源的就沒有這張
    illus/anim/<動作>-2.svg      錯誤示範 ②（新手常犯、效果最差的）
    illus/<動作>.svg             靜態圖（取動畫其中一格，給沒辦法播動畫時用）

做法：每種動作用關節角度算出每 0.1 秒的姿勢（大腿、小腿、手臂長度固定，用兩節連桿反算膝蓋、手肘位置），
寫成 <animate> 的 values；瀏覽器在相鄰兩格之間自己補成平順的動作。
顏色、線條粗細沿用 v1.3.0 的靜態示意圖；用屬性寫顏色、不用 <style>，因為 App 的 CSP 不允許頁面內嵌樣式。

程式放在 tools/animkit/：core.py 是共用核心（節奏、樣式、Scene），其他模組各畫幾種動作（見下面 OWNERS）。
12-21 先做 3 種樣張（samples.py）；12-22 使用者看過說可以照做，其餘 27 種分成 9 個模組。
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_ANIM = os.path.join(ROOT, "illus", "anim")
OUT_STATIC = os.path.join(ROOT, "illus")
sys.path.insert(0, HERE)  # 用 python3 -I 跑時不會自動加這個資料夾

# 動作 → 畫它的模組（tools/animkit/<模組>.py）
OWNERS = {
    "seated_row": "samples", "leg_press": "samples", "adductor": "samples",
    "chest_press": "chest", "incline_press": "chest", "decline_press": "chest",
    "bench_press": "push", "pec_fly": "push", "shoulder_press": "push",
    "lat_pulldown": "pull", "tbar_row": "pull", "assist_pullup": "pull",
    "back_ext": "trunk", "pullover": "trunk", "ab_crunch": "trunk",
    "lateral_raise": "shoulder", "rear_delt": "shoulder", "shrug": "shoulder",
    "biceps_curl": "arms", "triceps_ext": "arms", "seated_dip": "arms",
    "squat_machine": "legs_a", "leg_ext": "legs_a", "calf": "legs_a",
    "seated_leg_curl": "legs_b", "prone_leg_curl": "legs_b", "glute_kickback": "legs_b",
    "abductor": "hips_core", "hip_thrust": "hips_core", "rotary_torso": "hips_core",
    # 12-31 補的 14 台（v1.7.0；臀腿／反向挺髖一台兩種動作）
    "barbell_bench": "free_bar", "dumbbell_bench": "free_bar", "barbell_squat": "free_bar",
    "dumbbell_curl": "arms_b", "rope_pushdown": "arms_b", "gripper": "arms_b",
    "nordic_curl": "posterior", "glute_ham": "posterior", "reverse_hyper": "posterior",
    "combo_twist": "ground", "jammer": "ground", "high_pull": "ground",
    "tibia": "joints", "rotary_hip": "joints", "neck4": "joints",
    # 12-31 最後 3 台（v1.7.0，Q27：史密斯機畫深蹲、繩索滑輪機畫夾胸、壺鈴畫擺盪）
    "smith_squat": "smith", "cable_fly": "cable", "kettlebell_swing": "kettlebell",
    # 12-31 兩用器材的另一種用法（v1.7.0，Q55）
    "assist_dip": "dip", "oblique_crunch": "oblique",
    # 12-31 有氧 11 種（v1.7.0；連續動作，共用小工具在 cardio_core.py）
    "treadmill": "cardio_gait", "outdoor_run": "cardio_gait", "walk_hike": "cardio_gait",
    "spin": "cardio_pedal", "bike": "cardio_pedal", "outdoor_cycle": "cardio_pedal",
    "rower": "cardio_machine", "elliptical": "cardio_machine", "stair": "cardio_machine",
    "swim": "cardio_free", "jump_rope": "cardio_free",
}


def builder(name):
    mod = importlib.import_module(f"animkit.{OWNERS[name]}")
    fn = getattr(mod, "BUILDERS", {}).get(name)
    if fn is None:
        raise SystemExit(f"{name}：animkit/{OWNERS[name]}.py 還沒有這個動作的畫法")
    return fn


def main(names):
    bad = [n for n in names if n not in OWNERS]
    if bad:
        raise SystemExit(f"不認得的動作：{bad}（可用：{', '.join(OWNERS)}）")
    os.makedirs(OUT_ANIM, exist_ok=True)
    written = []
    for name in names:
        correct, w1, w2 = builder(name)()
        for suffix, sc in (("", correct), ("-1", w1), ("-2", w2)):
            if sc is None:
                continue
            p = os.path.join(OUT_ANIM, f"{name}{suffix}.svg")
            with open(p, "w", encoding="utf-8") as f:
                f.write(sc.render())
            written.append(p)
        p = os.path.join(OUT_STATIC, f"{name}.svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(correct.render(at=correct.still))
        written.append(p)
    for p in written:
        print(os.path.relpath(p, ROOT), os.path.getsize(p), "bytes")


if __name__ == "__main__":
    main(sys.argv[1:] or list(OWNERS))
