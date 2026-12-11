# -*- coding: utf-8 -*-
"""为『短剧上滑助手』生成专属应用图标：蓝色渐变底 + 上滑箭头 + 播放三角 + 名称。"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = "./app/src/main/res"
PREVIEW = "./icon_preview.png"
S = 512
FONT_BD = "C:/Windows/Fonts/msyhbd.ttc"

# ---------- 背景：深蓝渐变圆角方形 ----------
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = img.load()
top = (62, 104, 200)     # 亮蓝
bot = (24, 42, 104)      # 深蓝
for y in range(S):
    t = y / (S - 1)
    # 轻微非线性，顶部更亮
    t = t ** 0.85
    r = int(top[0] + (bot[0] - top[0]) * t)
    g = int(top[1] + (bot[1] - top[1]) * t)
    b = int(top[2] + (bot[2] - top[2]) * t)
    for x in range(S):
        px[x, y] = (r, g, b, 255)

# 柔光斑（左上高光）
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((-90, -150, 330, 210), fill=(255, 255, 255, 46))
glow = glow.filter(ImageFilter.GaussianBlur(60))
img = Image.alpha_composite(img, glow)

# 圆角遮罩
mask = Image.new("L", (S, S), 0)
md = ImageDraw.Draw(mask)
md.rounded_rectangle((0, 0, S - 1, S - 1), radius=112, fill=255)
img.putalpha(mask)

d = ImageDraw.Draw(img)

# ---------- 视频卡片轮廓（短剧） ----------
card = (128, 116, 384, 316)
d.rounded_rectangle(card, radius=26, outline=(255, 255, 255, 92), width=6)
# 播放三角
cx, cy = 256, 216
d.polygon([(cx - 30, cy - 44), (cx - 30, cy + 44), (cx + 48, cy)], fill=(255, 255, 255, 235))
# 卡片底部进度条（视频感）
d.rounded_rectangle((158, 288, 354, 296), radius=4, fill=(255, 255, 255, 70))
d.rounded_rectangle((158, 288, 268, 296), radius=4, fill=(255, 255, 255, 200))

# ---------- 上滑箭头（主体） ----------
# 粗白箭头，从下往上，带圆润描边
line_w = 26
# 箭杆
d.line([(256, 372), (256, 322)], fill=(255, 255, 255, 255), width=line_w)
# 箭头两翼
d.line([(196, 368), (256, 306)], fill=(255, 255, 255, 255), width=line_w)
d.line([(316, 368), (256, 306)], fill=(255, 255, 255, 255), width=line_w)
# 圆润端点
for (x, y) in [(256, 372), (196, 368), (316, 368), (256, 306)]:
    d.ellipse((x - line_w // 2, y - line_w // 2, x + line_w // 2, y + line_w // 2),
              fill=(255, 255, 255, 255))

# ---------- 名称：上滑助手 ----------
font = ImageFont.truetype(FONT_BD, 60)
text = "上滑助手"
bbox = d.textbbox((0, 0), text, font=font)
tw = bbox[2] - bbox[0]
# 文字放卡片上方区域（y≈52），避免与箭头重叠；仍是圆形安全区内
d.text(((S - tw) / 2, 44), text, font=font, fill=(255, 255, 255, 255))

img.convert("RGB").save(PREVIEW)

# ---------- 生成五档 mipmap ----------
sizes = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}
for folder, sz in sizes.items():
    small = img.resize((sz, sz), Image.LANCZOS)
    path = os.path.join(OUT, folder, "ic_launcher.png")
    small.convert("RGB").save(path)
    print(folder, sz, path)

print("preview:", PREVIEW)
