"""產生自動測試用的假照片（畫出來的配重片和器材名稱牌，不是真實照片，可以放進 git）。

用法（在專案根目錄）：python3 -I tests/make_fixtures.py
輸出：tests/fixtures/stack.jpg（配重片＋黃色插銷）、tests/fixtures/label.jpg（器材名稱牌）、tests/fixtures/not-backup.json
"""
import json
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fixtures")


def stack():
    im = Image.new("RGB", (1200, 1600), (150, 20, 25))
    d = ImageDraw.Draw(im)
    d.rectangle([300, 150, 900, 1500], fill=(40, 40, 44))
    for i, (lb, kg) in enumerate([(40, 18), (60, 27), (80, 36), (100, 45), (120, 54), (140, 64), (160, 73), (180, 82)]):
        y = 200 + i * 150
        d.line([300, y + 120, 900, y + 120], fill=(20, 20, 22), width=6)
        d.rounded_rectangle([560, y + 30, 860, y + 90], radius=28, fill=(235, 235, 235))
        d.text((590, y + 50), f"{lb} LBS / {kg} KGS", fill=(10, 10, 10))
        d.ellipse([480, y + 45, 510, y + 75], fill=(15, 15, 15))
    d.ellipse([450, 1140, 540, 1230], fill=(255, 205, 30))  # 插銷在 140 那片
    return im


def label():
    im = Image.new("RGB", (1200, 900), (30, 30, 34))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([150, 250, 1050, 650], radius=30, fill=(245, 170, 60))
    d.text((420, 430), "LEG PRESS", fill=(20, 20, 20))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    stack().save(os.path.join(OUT, "stack.jpg"), quality=85)
    label().save(os.path.join(OUT, "label.jpg"), quality=85)
    with open(os.path.join(OUT, "not-backup.json"), "w", encoding="utf-8") as f:
        json.dump({"hello": "這不是備份檔"}, f, ensure_ascii=False)
    print("寫入", OUT)


if __name__ == "__main__":
    main()
