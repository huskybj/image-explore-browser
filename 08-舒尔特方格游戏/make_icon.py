# -*- coding: utf-8 -*-
"""舒尔特方格游戏 专属应用图标：蓝紫渐变底 + 正方形九宫格 + 递增数字 + 名称。"""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RES = "F:/workbuddy/2026-11-01-09-22-25/SchulteGridAndroid/app/src/main/res"
PREVIEW = "F:/workbuddy/2026-11-01-09-22-25/SchulteGridAndroid/icon_preview.png"
S = 512
FONT_BD = "C:/Windows/Fonts/msyhbd.ttc"

img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = img.load()
top = (86, 124, 232)   # 亮蓝紫
bot = (48, 62, 148)    # 深蓝紫
for y in range(S):
    t = (y / (S - 1)) ** 0.9
    r = int(top[0] + (bot[0] - top[0]) * t)
    g = int(top[1] + (bot[1] - top[1]) * t)
    b = int(top[2] + (bot[2] - top[2]) * t)
    for x in range(S):
        px[x, y] = (r, g, b, 255)

glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((-60, -170, 340, 190), fill=(255, 255, 255, 40))
glow = glow.filter(ImageFilter.GaussianBlur(60))
img = Image.alpha_composite(img, glow)

mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
md.rounded_rectangle((0, 0, S - 1, S - 1), radius=112, fill=255)
img.putalpha(mask)
d = ImageDraw.Draw(img)

# 正方形方格区
bx0, by0, bx1, by1 = 96, 150, 416, 470
d.rounded_rectangle((bx0 - 8, by0 - 8, bx1 + 8, by1 + 8), radius=24, fill=(255, 255, 255, 30))
cell = (bx1 - bx0) / 3
nums = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
fnum = ImageFont.truetype(FONT_BD, 52)
xf = ImageFont.truetype(FONT_BD, 66)
for r in range(3):
    for c in range(3):
        x0 = bx0 + c * cell + 5
        y0 = by0 + r * cell + 5
        x1 = bx0 + (c + 1) * cell - 5
        y1 = by0 + (r + 1) * cell - 5
        n = nums[r][c]
        if n == 1:
            d.rounded_rectangle((x0, y0, x1, y1), radius=12, fill=(255, 214, 92, 255))
            col = (90, 60, 20, 255)
            txt = "1"
            fo = xf
        else:
            d.rounded_rectangle((x0, y0, x1, y1), radius=12, fill=(255, 255, 255, 235))
            col = (48, 62, 148, 255)
            txt = str(n)
            fo = fnum
        bb = d.textbbox((0, 0), txt, font=fo)
        d.text(((x0 + x1 - (bb[2] - bb[0])) / 2, (y0 + y1 - (bb[3] - bb[1])) / 2 - bb[1]),
               txt, font=fo, fill=col)

# 名称
ft = ImageFont.truetype(FONT_BD, 62)
text = "舒尔特"
bbox = d.textbbox((0, 0), text, font=ft)
tw = bbox[2] - bbox[0]
d.text(((S - tw) / 2, 46), text, font=ft, fill=(255, 255, 255, 255))

img.convert("RGB").save(PREVIEW)

sizes = {
    "mipmap-mdpi": 48, "mipmap-hdpi": 72, "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144, "mipmap-xxxhdpi": 192,
}
for folder, sz in sizes.items():
    fp = os.path.join(RES, folder)
    os.makedirs(fp, exist_ok=True)
    img.resize((sz, sz), Image.LANCZOS).convert("RGB").save(os.path.join(fp, "ic_launcher.png"))
print("图标生成完成：", PREVIEW)
