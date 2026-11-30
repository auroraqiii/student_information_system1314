"""把 images/logo_src.png 处理成程序里用的几张图。

想换 logo 就：
    1. 用新图覆盖 images/logo_src.png（正方形最好，比如 1080×1080）
    2. 运行 python tools/make_logo.py
    3. 重新打开程序

会生成：
    images/logo.png      原尺寸，白底变透明
    images/logo_120.png  登录页用（120×120）
    images/logo_32.png   标题栏和窗口图标用（32×32）
"""

import os
from pathlib import Path

from PIL import Image

PROJECT_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = PROJECT_DIR / "images"
SRC = IMAGES_DIR / "logo_src.png"


def cut_white(img):
    """把接近白色的像素变透明，边缘做个过渡，不然会有白方块和锯齿。"""
    img = img.convert("RGBA")
    pixels = img.load()
    width, height = img.size

    y = 0
    while y < height:
        x = 0
        while x < width:
            r, g, b, a = pixels[x, y]
            distance = 255 - min(r, g, b)      # 离纯白有多远

            if distance <= 10:
                pixels[x, y] = (r, g, b, 0)
            elif distance < 30:
                pixels[x, y] = (r, g, b, int((distance - 10) / 20 * 255))
            else:
                pixels[x, y] = (r, g, b, 255)
            x += 1
        y += 1

    return img


def main():
    if not SRC.exists():
        print("找不到源图：", SRC)
        return

    base = cut_white(Image.open(SRC))
    print("源图尺寸：", base.size)

    base.save(IMAGES_DIR / "logo.png", optimize=True)

    for size in (120, 32):
        small = base.resize((size, size), Image.LANCZOS)
        target = IMAGES_DIR / ("logo_%d.png" % size)
        small.save(target, optimize=True)
        print("生成", target.name, os.path.getsize(target), "字节")

    print("完成，重新打开程序就能看到新 logo 了")


if __name__ == "__main__":
    main()
