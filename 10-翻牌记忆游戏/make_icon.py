# -*- coding: utf-8 -*-
"""翻牌记忆游戏 专属图标：蓝紫渐变底 + 翻开的两张牌 + ★记忆元素。"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RES = "F:/workbuddy/2026-11-01-09-22-25/MemoryFlipAndroid/app/src/main/res"
PREVIEW = "F:/workbuddy/2026-11-01-09-22-25/MemoryFlipAndroid/icon_preview.png"
S = 512
FONT_BD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_SYM = "C:/Windows/Fonts/seguisym.ttf"

img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = img.load()
top = (92, 72, 200)   # 亮紫蓝
bot = (26, 34, 110)   # 深蓝
for y in range(S):
    t = (y / (S - 1)) ** 0.8
    r = int(top[0] + (bot[0] - top[0]) * t)
    g = int(top[1] + (bot[1] - top[1]) * t)
    b = int(top[2] + (bot[2] - top[2]) * t)
    for x in range(S):
        px[x, y] = (r, g, b, 255)

# 高光
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((-60, -160, 380, 180), fill=(255, 255, 255, 46))
glow = glow.filter(ImageFilter.GaussianBlur(64))
img = Image.alpha_composite(img, glow)

# 圆角外框
mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
md.rounded_rectangle((0, 0, S - 1, S - 1), radius=112, fill=255)
img.putalpha(mask)
d = ImageDraw.Draw(img)

# 左后方：未翻开的牌背（蓝色 + 问号），略倾斜
def card(cx, cy, w, h, rot, back=True, face_txt=""):
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dc = ImageDraw.Draw(c)
    if back:
        dc.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=(30, 136, 229, 255),
                             outline=(187, 222, 251, 255), width=5)
        dc.rounded_rectangle((12, 12, w - 13, h - 13), radius=12,
                             outline=(187, 222, 251, 180), width=3)
        f = ImageFont.truetype(FONT_BD, int(h * 0.5))
        bb = dc.textbbox((0, 0), "?", font=f)
        dc.text(((w - (bb[2] - bb[0])) / 2, (h - (bb[3] - bb[1])) / 2 - bb[1] - 4),
                "?", font=f, fill=(255, 255, 255, 255))
    else:
        dc.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=(255, 255, 255, 255),
                             outline=(76, 175, 80, 255), width=5)
        f = ImageFont.truetype(FONT_SYM, int(h * 0.44))
        dc.text((w // 2 - int(h * 0.22), h // 2 - int(h * 0.28)), face_txt,
                font=f, fill=(214, 40, 40, 255))
    c = c.rotate(rot, expand=True, resample=Image.BICUBIC)
    return c

back = card(0, 0, 150, 200, -14, back=True)
img.alpha_composite(back, (60, 150))
front = card(0, 0, 150, 200, 12, back=False, face_txt="♥")
img.alpha_composite(front, (262, 140))

# 顶部小星星（记忆/配对成功的意象）
f_star = ImageFont.truetype(FONT_BD, 54)
d.text((222, 60), "★", font=f_star, fill=(255, 214, 92, 255))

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
