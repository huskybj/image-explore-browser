# -*- coding: utf-8 -*-
"""为『视频 AI 识别分析器』生成专属图标：深青紫渐变 + 取景框 + AI 扫描眼 + 识别点。"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
PREVIEW = os.path.join(BASE, "icon_preview.png")
ICO = os.path.join(BASE, "app.ico")
S = 512
FONT_BD = "C:/Windows/Fonts/msyhbd.ttc"

# ---------- 背景：青紫渐变圆角方形 ----------
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = img.load()
top = (34, 211, 238)     # 青
bot = (86, 46, 168)      # 紫
for y in range(S):
    t = (y / (S - 1)) ** 0.9
    r = int(top[0] + (bot[0] - top[0]) * t)
    g = int(top[1] + (bot[1] - top[1]) * t)
    b = int(top[2] + (bot[2] - top[2]) * t)
    for x in range(S):
        px[x, y] = (r, g, b, 255)

# 柔光斑
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((-80, -140, 300, 200), fill=(255, 255, 255, 50))
glow = glow.filter(ImageFilter.GaussianBlur(62))
img = Image.alpha_composite(img, glow)

# 圆角遮罩
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=112, fill=255)
img.putalpha(mask)

d = ImageDraw.Draw(img)

# ---------- 取景框（四角） ----------
c = (255, 255, 255, 245)
L, T, R, B = 96, 120, 416, 356
seg = 46
w = 12
for (x, y, dx, dy) in [(L, T, 1, 1), (R, T, -1, 1), (L, B, 1, -1), (R, B, -1, -1)]:
    d.line((x, y, x + dx * seg, y), fill=c, width=w)
    d.line((x, y, x, y + dy * seg), fill=c, width=w)

# ---------- 中央 AI 眼（扫描线 + 瞳孔） ----------
cx, cy = 256, 238
d.ellipse((cx - 92, cy - 92, cx + 92, cy + 92), outline=(255, 255, 255, 235), width=11)
d.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=(255, 255, 255, 240))
d.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=(20, 30, 70, 255))
# 扫描横线
d.line((cx - 150, cy, cx + 150, cy), fill=(120, 255, 210, 220), width=6)

# ---------- 识别目标点（四色小框，呼应四类） ----------
dots = [(150, 176, (255, 96, 96, 255)), (350, 172, (96, 200, 255, 255)),
        (160, 305, (140, 240, 150, 255)), (352, 300, (255, 210, 110, 255))]
for (x, y, col) in dots:
    d.rounded_rectangle((x - 15, y - 15, x + 15, y + 15), radius=5, outline=col, width=6)

# ---------- 底部文字 ----------
try:
    f1 = ImageFont.truetype(FONT_BD, 46)
    f2 = ImageFont.truetype(FONT_BD, 26)
except Exception:
    f1 = f2 = ImageFont.load_default()
d.rounded_rectangle((56, 392, 456, 470), radius=22, fill=(8, 14, 40, 205))
d.text((256, 414), "视频AI识别", font=f1, fill=(255, 255, 255, 255), anchor="mm")
d.text((256, 452), "VIDEO ANALYZER", font=f2, fill=(150, 230, 245, 230), anchor="mm")

img.convert("RGB").save(PREVIEW)
# 生成多尺寸 ico
sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
base = img.convert("RGBA")
base.save(ICO, sizes=sizes)
print("preview:", PREVIEW)
print("ico:", ICO)
