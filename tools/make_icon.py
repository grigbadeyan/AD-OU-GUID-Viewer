"""Regenerate assets/app.ico and assets/app.png.  Needs Pillow:  python -m pip install pillow
Usage:  python tools/make_icon.py
"""
import os
import sys
from PIL import Image, ImageDraw

def draw(size=1024):
    s = size / 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    # vertical gradient background in a rounded square
    grad = Image.new("RGBA", (size, size))
    top, bot = (75, 147, 250), (24, 86, 190)
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        k = y / size
        gd.line([(0, y), (size, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * k) for i in range(3)) + (255,))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([8*s, 8*s, 248*s, 248*s], radius=52*s, fill=255)
    img.paste(grad, (0, 0), mask)

    d = ImageDraw.Draw(img)
    W, G = (255, 255, 255, 255), (227, 179, 65, 255)
    lw = int(14 * s)
    r = 12 * s
    # connectors
    d.line([(128*s, 100*s), (128*s, 136*s)], fill=W, width=lw)
    d.line([(72*s, 136*s), (184*s, 136*s)], fill=W, width=lw)
    d.line([(72*s, 136*s), (72*s, 164*s)], fill=W, width=lw)
    d.line([(184*s, 136*s), (184*s, 164*s)], fill=W, width=lw)
    # nodes
    d.rounded_rectangle([84*s, 44*s, 172*s, 104*s], radius=r, fill=W)
    d.rounded_rectangle([34*s, 160*s, 110*s, 216*s], radius=r, fill=W)
    d.rounded_rectangle([146*s, 160*s, 222*s, 216*s], radius=r, fill=G)
    return img

big = draw()
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets", "app")
sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
big.resize((256, 256), Image.LANCZOS).save(out + ".ico", sizes=[(n, n) for n in sizes])
big.resize((256, 256), Image.LANCZOS).save(out + ".png")
