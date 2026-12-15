# -*- coding: utf-8 -*-
"""翻牌记忆游戏界面草图：首页 / 游戏页 / 暂停 / 结算 + 四类图案样式"""
from PIL import Image, ImageDraw, ImageFont

FB = "C:/Windows/Fonts/msyhbd.ttc"
FR = "C:/Windows/Fonts/msyh.ttc"
SEGU = "C:/Windows/Fonts/seguisym.ttf"

def font(p, s):
    try:
        return ImageFont.truetype(p, s)
    except Exception:
        return ImageFont.load_default()

W, H = 1500, 1180
img = Image.new("RGB", (W, H), "#EEF2F7")
d = ImageDraw.Draw(img)

NAVY = "#1A237E"
NAVY2 = "#283593"
ORANGE = "#FF7043"
GREEN = "#2E7D32"
RED = "#C62828"
GRAY = "#546E7A"
LIGHT = "#F5F7FA"
CARD_BG = "#42A5F5"
CARD_BG2 = "#1E88E5"

d.text((40, 22), "翻牌记忆游戏 · 界面草图（v0 设计稿）", font=font(FB, 30), fill=NAVY)
d.text((40, 60), "4 类图案 · 自选 1-4 类混合 · 2×2 到 10×10 正方形 · 计时/无限双模式 · 暂停遮盖", font=font(FR, 16), fill=GRAY)

SW, SH = 340, 700          # 单屏宽高
xs = [40, 400, 760, 1120]
ys = 100

def phone(x, title):
    d.rounded_rectangle((x, ys, x+SW, ys+SH), radius=22, fill="white", outline="#B0BEC5", width=3)
    d.rounded_rectangle((x, ys, x+SW, ys+44), radius=22, fill=NAVY2)
    d.rectangle((x, ys+22, x+SW, ys+44), fill=NAVY2)
    d.text((x+16, ys+9), title, font=font(FB, 19), fill="white")

# ================= 屏1：首页 =================
phone(xs[0], "主页面")
x = xs[0]
d.text((x+18, ys+60), "翻牌记忆游戏", font=font(FB, 26), fill=NAVY)
d.text((x+18, ys+96), "翻开两张，找出相同的图案配对", font=font(FR, 13), fill=GRAY)

d.text((x+18, ys+132), "① 选择图案（可多选 1-4 类）", font=font(FB, 15), fill=NAVY)
libs = [("♠ 扑克牌", RED, False), ("🀄 麻将牌", GREEN, True), ("🐑 羊了个羊风格", ORANGE, True), ("🍎 蔬菜水果", NAVY2, False)]
for i, (name, col, on) in enumerate(libs):
    yy = ys+164+i*40
    d.rounded_rectangle((x+18, yy, x+SW-18, yy+34), radius=8,
                        fill=col if on else LIGHT, outline=col, width=2)
    d.text((x+28, yy+7), ("✓ " if on else "○ ")+name, font=font(FR, 15), fill="white" if on else GRAY)

d.text((x+18, ys+340), "② 总图大小（正方形）", font=font(FB, 15), fill=NAVY)
sizes = ["2²","3²","4²","5²","6²","7²","8²","9²","10²"]
for i, s in enumerate(sizes):
    r, c = divmod(i, 5)
    bx = x+18+c*62; by = ys+372+r*40
    sel = (s == "4²")
    d.rounded_rectangle((bx, by, bx+54, by+32), radius=6,
                        fill=ORANGE if sel else LIGHT, outline=ORANGE, width=2)
    d.text((bx+9, by+5), s, font=font(FB, 15), fill="white" if sel else GRAY)
d.text((x+18, ys+460), "已选 4×4，共 8 对 + 中心主题牌", font=font(FR, 12), fill=GRAY)

d.text((x+18, ys+492), "③ 游戏模式", font=font(FB, 15), fill=NAVY)
d.rounded_rectangle((x+18, ys+524, x+155, ys+562), radius=8, fill=NAVY2)
d.text((x+34, ys+533), "计时模式", font=font(FB, 15), fill="white")
d.rounded_rectangle((x+170, ys+524, x+SW-18, ys+562), radius=8, fill=LIGHT, outline=GRAY, width=2)
d.text((x+186, ys+533), "无限模式", font=font(FB, 15), fill=GRAY)

d.rounded_rectangle((x+18, ys+584, x+SW-18, ys+634), radius=10, fill=GREEN)
d.text((x+100, ys+599), "开始游戏", font=font(FB, 21), fill="white")
d.text((x+70, ys+648), "4×4 计时最佳纪录：--", font=font(FR, 13), fill=ORANGE)
d.text((x+92, ys+672), "设计者：散步的哈士奇", font=font(FR, 12), fill=GRAY)

# ================= 屏2：游戏页 =================
phone(xs[1], "游戏页（4×4 示例）")
x = xs[1]
d.text((x+16, ys+58), "‹ 主页", font=font(FB, 14), fill=GRAY)
d.text((x+130, ys+58), "第 1 局", font=font(FB, 15), fill=NAVY)
d.rounded_rectangle((x+SW-90, ys+52, x+SW-20, ys+84), radius=8, fill=NAVY2)
d.text((x+SW-78, ys+58), "暂停", font=font(FB, 14), fill="white")
d.text((x+16, ys+96), "⏱ 00:38    已配对 3 / 8", font=font(FB, 15), fill=NAVY)

# 4x4 网格
gx, gy, cell, gap = x+22, ys+130, 68, 6
faces = [
    ("♠",RED,True),("?",None,False),("?",None,False),("🍎",GREEN,True),
    ("?",None,False),("🐑",ORANGE,True),("?",None,False),("?",None,False),
    ("?",None,False),("?",None,False),("🀄",NAVY2,True),("?",None,False),
    ("🍎",GREEN,True),("?",None,False),("♠",RED,True),("★",ORANGE,"center"),
]
for r in range(4):
    for c in range(4):
        idx = r*4+c
        fx = gx+c*(cell+gap); fy = gy+r*(cell+gap)
        face, col, shown = faces[idx]
        if shown == "center":
            d.rounded_rectangle((fx,fy,fx+cell,fy+cell), radius=8, fill="#FFF3E0", outline=ORANGE, width=3)
            d.text((fx+18,fy+18), face, font=font(FR,30), fill=ORANGE)
            d.text((fx+4,fy+50), "主题", font=font(FR,10), fill=ORANGE)
        elif shown:
            d.rounded_rectangle((fx,fy,fx+cell,fy+cell), radius=8, fill="white", outline=GREEN, width=3)
            d.text((fx+16,fy+12), face, font=font(SEGU if face in "♠♥♦♣" else FR,32), fill=col)
        else:
            d.rounded_rectangle((fx,fy,fx+cell,fy+cell), radius=8, fill=CARD_BG2, outline=CARD_BG, width=2)
            d.text((fx+22,fy+20), "?", font=font(FB,26), fill="white")

d.text((x+18, ys+130+4*(cell+gap)+6), "绿色框=已配对；蓝色=未翻开；橙框★=中心固定牌（免配对）", font=font(FR,11), fill=GRAY)
d.text((x+18, ys+130+4*(cell+gap)+30), "翻两张：相同则配对成功，不同则盖回。", font=font(FR,12), fill=GRAY)

# ================= 屏3：暂停遮罩 =================
phone(xs[2], "暂停（遮盖主画面）")
x = xs[2]
# 底下隐约的游戏画面
d.text((x+16, ys+58), "‹ 主页        第 1 局        暂停", font=font(FB,14), fill="#B0BEC5")
for r in range(4):
    for c in range(4):
        fx = x+26+c*76; fy = ys+130+r*76
        d.rounded_rectangle((fx,fy,fx+66,fy+66), radius=8, fill="#BBDEFB")
# 遮罩层
d.rounded_rectangle((x+3, ys+47, x+SW-3, ys+SH-3), radius=20, fill="#1A2233")
d.text((x+92, ys+290), "已 暂 停", font=font(FB,36), fill="white")
d.text((x+70, ys+350), "游戏画面已遮盖", font=font(FR,16), fill="#CFD8DC")
d.rounded_rectangle((x+80, ys+400, x+SW-80, ys+448), radius=10, fill=ORANGE)
d.text((x+118, ys+412), "点击继续", font=font(FB,18), fill="white")
d.text((x+52, ys+480), "计时模式暂停时停止计时", font=font(FR,13), fill="#CFD8DC")

# ================= 屏4：结算 =================
phone(xs[3], "完成结算")
x = xs[3]
d.text((x+70, ys+90), "🎉 全部配对完成!", font=font(FB,22), fill=GREEN)
d.rounded_rectangle((x+30, ys+150, x+SW-30, ys+250), radius=12, fill=LIGHT)
d.text((x+58, ys+170), "本局用时", font=font(FR,15), fill=GRAY)
d.text((x+110, ys+200), "01:12.5", font=font(FB,34), fill=NAVY)
d.text((x+60, ys+280), "★ 新纪录！", font=font(FB,20), fill=ORANGE)
d.text((x+48, ys+320), "最佳纪录 01:12.5", font=font(FR,15), fill=GRAY)
d.rounded_rectangle((x+30, ys+380, x+SW-30, ys+430), radius=10, fill=NAVY2)
d.text((x+112, ys+393), "再来一局", font=font(FB,18), fill="white")
d.rounded_rectangle((x+30, ys+446, x+SW-30, ys+496), radius=10, fill=LIGHT, outline=GRAY, width=2)
d.text((x+112, ys+459), "返回主页", font=font(FB,18), fill=GRAY)
d.text((x+40, ys+560), "无限模式完成后不计时、不记纪录，", font=font(FR,13), fill=GRAY)
d.text((x+70, ys+584), "只提示『完成』并可再来一局。", font=font(FR,13), fill=GRAY)

# ================= 底部：四类图案样式 =================
by = 840
d.text((40, by), "四类图案样式示例（牌面用自绘图形，风格统一）", font=font(FB,20), fill=NAVY)
samples = [
    ("扑克牌（♠♥♦♣ + A~K）", ["♠","♥","♦","♣"], [RED,RED,RED,"#212121"], SEGU),
    ("麻将牌（万/条/筒/风）", ["🀇","🀙","🀄","🀀"], [GREEN,GREEN,NAVY2,RED], FR),
    ("羊了个羊风格（通用图形重绘）", ["🥬","🌽","🧶","🔔"], [GREEN,ORANGE,RED,NAVY2], FR),
    ("蔬菜水果", ["🍎","🍌","🍇","🥕"], [RED,ORANGE,NAVY2,ORANGE], FR),
]
for i, (label, faces2, colors, fpath) in enumerate(samples):
    sx = 40+i*365
    d.text((sx, by+34), label, font=font(FR,13), fill=GRAY)
    for j,(fc,col) in enumerate(zip(faces2,colors)):
        fx = sx+j*78; fy = by+62
        d.rounded_rectangle((fx,fy,fx+66,fy+80), radius=8, fill="white", outline=col, width=2)
        d.text((fx+14,fy+18), fc, font=font(fpath,36), fill=col)

d.text((40, H-40), "说明：草图中 🀄/emoji 仅示意，正式版用 Canvas 自绘矢量图形保证各机型一致显示；羊了个羊风格为通用图形重绘、非原版版权素材。", font=font(FR,13), fill=GRAY)

img.save("F:/workbuddy/2026-11-01-09-22-25/MemoryFlipAndroid/layout_preview.png")
print("saved layout_preview.png", img.size)
