"""產生 App 圖示（icons/icon-180.png、192、512）：深色底＋黃色啞鈴。

用法（在專案根目錄）：python3 -I tools/make_icons.py
需要 Pillow（Anaconda base 環境已內建）。
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons")
BG = (20, 22, 26)
YELLOW = (255, 201, 40)
GREY = (205, 210, 218)


def make(size):
    s = 4  # 先畫 4 倍大再縮小，邊緣比較平滑
    n = size * s
    im = Image.new("RGB", (n, n), BG)
    d = ImageDraw.Draw(im)
    u = n / 100  # 以 100 為單位的座標
    # 握把
    d.rounded_rectangle([30 * u, 46 * u, 70 * u, 54 * u], radius=3 * u, fill=GREY)
    # 兩側槓片（大、小）
    for x0, x1, y0, y1 in [(18, 28, 30, 70), (10, 18, 37, 63), (72, 82, 30, 70), (82, 90, 37, 63)]:
        d.rounded_rectangle([x0 * u, y0 * u, x1 * u, y1 * u], radius=3 * u, fill=YELLOW)
    return im.resize((size, size), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    for size in (180, 192, 512):
        path = os.path.join(OUT, f"icon-{size}.png")
        make(size).save(path, optimize=True)
        print("寫入", path)


if __name__ == "__main__":
    main()
