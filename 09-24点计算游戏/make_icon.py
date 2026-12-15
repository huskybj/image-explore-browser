# -*- coding: utf-8 -*-
"""24点计算游戏 专属应用图标：深蓝渐变底 + 扑克牌花色 + "24"主字 + 运算符号。"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RES = "F:/workbuddy/2026-11-01-09-22-25/TwentyFourGameAndroid/app/src/main/res"
PREVIEW = "F:/workbuddy/2026-11-01-09-22-25/TwentyFourGameAndroid/icon_preview.png"
S = 512
FONT_BD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_SYM = "C:/Windows/Fonts/seguisym.ttf"

img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = img.load()
top = (58, 74, 190)   # 亮蓝紫
bot = (22, 32, 96)    # 深蓝
for y in range(S):
    t = (y / (S - 1)) ** 0.85
    r = int(top[0] + (bot[0] - top[0]) * t)
    g = int(top[1] + (bot[1] - top[1]) * t)
    b = int(top[2] + (bot[2] - top[2]) * t)
    for x in range(S):
        px[x, y] = (r, g, b, 255)

# 高光
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((-70, -180, 360, 200), fill=(255, 255, 255, 42))
glow = glow.filter(ImageFilter.GaussianBlur(64))
img = Image.alpha_composite(img, glow)

# 圆角外框
mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
md.rounded_rectangle((0, 0, S - 1, S - 1), radius=112, fill=255)
img.putalpha(mask)
d = ImageDraw.Draw(img)

# 四角扑克花色（黑桃红桃方片梅花）
f_sym = ImageFont.truetype(FONT_SYM, 74)
syms = [("♠", 62, 118, (240, 244, 255, 230)),
        ("♥", 372, 118, (255, 120, 140, 240)),
        ("♦", 62, 336, (255, 150, 120, 240)),
        ("♣", 372, 336, (240, 244, 255, 230))]
for s, x, y, col in syms:
    d.text((x, y), s, font=f_sym, fill=col)

# 中央"24"
f24 = ImageFont.truetype(FONT_BD, 168)
bbox = d.textbbox((0, 0), "24", font=f24)
tw = bbox[2] - bbox[0]; th = bbox[3] - bbox[1]
cx = (S - tw) / 2; cy = (S - th) / 2 - 6
d.text((cx + 4, cy + 4), "24", font=f24, fill=(0, 0, 0, 90))
d.text((cx, cy), "24", font=f24, fill=(255, 255, 255, 255))

# 底部运算符号
fop = ImageFont.truetype(FONT_BD, 40)
d.text((150, 428), "+ − × ÷", font=fop, fill=(255, 214, 92, 255))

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
