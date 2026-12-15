# -*- coding: utf-8 -*-
"""24点计算游戏 - 界面草图（确认用，非最终代码）"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1760, 1120
BG = "#EEF2F7"
NAVY = "#1A237E"
NAVY2 = "#283593"
ORANGE = "#FF7043"
GREEN = "#2E7D32"
RED = "#C62828"
GRAY = "#546E7A"
LIGHT = "#F5F7FA"
LINE = "#CFD8DC"

FB = "C:/Windows/Fonts/msyhbd.ttc"
FR = "C:/Windows/Fonts/msyh.ttc"
FS = "C:/Windows/Fonts/simsun.ttc"

def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

f_title = font(FB, 40)
f_screen = font(FB, 24)
f_cap = font(FR, 19)
f_body = font(FB, 20)
f_small = font(FR, 16)
f_num = font(FB, 30)
f_suit = font("C:/Windows/Fonts/seguisym.ttf", 26)
f_eq = font(FS, 21)
f_eqb = font(FB, 21)
f_btn = font(FB, 20)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.text((40, 20), "24点计算游戏 — 界面草图 v0.1（待大爷确认）", font=f_title, fill=NAVY)
d.text((44, 72), "四则 + 乘方  |  难度 1-9  |  随机 / 破纪录  |  答案按钮展开全部解法（标准运算符显示）", font=f_cap, fill=GRAY)


def phone(x, y, title, w=380, h=900):
    d.rounded_rectangle((x, y, x+w, y+h), radius=26, fill="white", outline=NAVY, width=3)
    d.rounded_rectangle((x+8, y+8, x+w-8, y+44), radius=12, fill=NAVY)
    d.text((x+20, y+15), title, font=f_screen, fill="white")


def btn(x, y, w, h, text, fill, txt="white", f=f_btn, r=10):
    d.rounded_rectangle((x, y, x+w, y+h), radius=r, fill=fill)
    tw = d.textlength(text, font=f)
    th = d.textbbox((0, 0), "字", font=f)[3]
    d.text((x+(w-tw)/2, y+(h-th)/2-2), text, font=f, fill=txt)


def card(x, y, num, suit, red):
    w, h = 74, 106
    col = RED if red else "#212121"
    d.rounded_rectangle((x, y, x+w, y+h), radius=8, fill="white", outline=LINE, width=2)
    d.text((x+7, y+3), str(num), font=f_num, fill=col)
    d.text((x+8, y+34), suit, font=f_suit, fill=col)
    d.text((x+w//2-13, y+h//2-12), suit, font=font("C:/Windows/Fonts/seguisym.ttf", 40), fill=col)


# ================= 屏1：主页面 =================
x, y = 40, 130
phone(x, y, "主页面")
d.text((x+52, y+72), "24 点计算游戏", font=font(FB, 32), fill=NAVY)
d.text((x+70, y+116), "四张牌 · 算出 24", font=f_cap, fill=GRAY)

d.text((x+34, y+166), "选择模式", font=f_body, fill=NAVY)
btn(x+30, y+198, 150, 58, "随机模式", NAVY2)
btn(x+200, y+198, 150, 58, "破纪录模式", ORANGE)
d.text((x+30, y+266), "随机随时退 · 破纪录错一局结束", font=f_small, fill=GRAY)

d.text((x+34, y+312), "难度（1 易 → 9 难）", font=f_body, fill=NAVY)
for i in range(9):
    bx = x + 30 + i*37
    c = GREEN if i < 3 else (ORANGE if i < 6 else RED)
    d.rounded_rectangle((bx, y+350, bx+32, y+388), radius=8, fill=c)
    d.text((bx+9, y+355), str(i+1), font=f_body, fill="white")
d.text((x+30, y+400), "1-3级：四则·解法多", font=f_small, fill=GRAY)
d.text((x+30, y+424), "4-6级：四则·解法少", font=f_small, fill=GRAY)
d.text((x+30, y+448), "7-9级：含乘方·解法极少", font=f_small, fill=GRAY)

btn(x+80, y+500, 220, 68, "开始游戏", NAVY, f=font(FB, 26))

d.text((x+34, y+610), "历史最高连续纪录", font=f_body, fill=NAVY)
d.rounded_rectangle((x+30, y+644, x+350, y+716), radius=12, fill=LIGHT, outline=LINE)
d.text((x+50, y+658), "0 题", font=font(FB, 34), fill=ORANGE)

d.text((x+34, y+770), "设计者：散步的哈士奇", font=f_small, fill=GRAY)
d.text((x+34, y+800), "退出时自动清空后台程序", font=f_small, fill=GRAY)


# ================= 屏2：游戏页 =================
x2, y2 = 460, 130
phone(x2, y2, "游戏页（随机模式示意）")
d.text((x2+22, y2+56), "随机 · 难度5", font=f_small, fill=GRAY)
d.text((x2+270, y2+56), "第 7 题", font=f_small, fill=GRAY)
btn(x2+18, y2+56, 70, 34, "返回", GRAY, f=f_small, r=8)
btn(x2+300, y2+56, 66, 34, "暂停", NAVY2, f=f_small, r=8)

d.text((x2+34, y2+118), "算出 24 的四张牌", font=f_cap, fill=NAVY)
# 四张牌（缩小靠左），题目右侧留出显示区
card(x2+26,  y2+158, 3, "♠", False)
card(x2+94,  y2+158, 3, "♥", True)
card(x2+162, y2+158, 9, "♦", True)
card(x2+230, y2+158, 5, "♣", False)
# 题目右侧：解法和答案按钮
d.rounded_rectangle((x2+306, y2+158, x2+356, y2+232), radius=10, fill="#E8F5E9", outline=GREEN, width=2)
d.text((x2+313, y2+170), "共", font=f_small, fill=GREEN)
d.text((x2+321, y2+190), "6", font=font(FB, 30), fill=GREEN)
d.text((x2+313, y2+214), "种算法", font=f_small, fill=GREEN)
btn(x2+306, y2+242, 50, 30, "答案", ORANGE, f=f_small, r=8)

d.text((x2+34, y2+300), "输入运算式（点答案可看全部解法）", font=f_small, fill=GRAY)
d.rounded_rectangle((x2+30, y2+332, x2+350, y2+390), radius=10, fill="white", outline=NAVY, width=2)
d.text((x2+44, y2+346), "(3+3)×(9-5)", font=f_eq, fill="#263238")

# 虚拟键盘
keys = [
    ["7", "8", "9", "÷"],
    ["4", "5", "6", "×"],
    ["1", "2", "3", "-"],
    ["(", "0", ")", "+"],
    ["^", "⌫", "清空", "提交"],
]
ky0 = y2 + 408
for ri, row in enumerate(keys):
    for ci, k in enumerate(row):
        kx = x2 + 30 + ci*82
        kyy = ky0 + ri*56
        if k == "提交":
            col = ORANGE
        elif k in "÷×-+^":
            col = NAVY2
        elif k in ("⌫", "清空", "(", ")"):
            col = GRAY
        else:
            col = LIGHT
        txt_col = "white" if col in (ORANGE, NAVY2, GRAY) else "#263238"
        d.rounded_rectangle((kx, kyy, kx+76, kyy+50), radius=8, fill=col,
                            outline=LINE if col == LIGHT else col, width=1)
        tw = d.textlength(k, font=f_btn)
        d.text((kx+(76-tw)/2, kyy+12), k, font=f_btn, fill=txt_col)


# ================= 屏3：答案弹窗 =================
x3, y3 = 880, 130
phone(x3, y3, "答案（全部计算式）")
d.text((x3+34, y3+72), "本题共有 6 种算法", font=font(FB, 26), fill=NAVY)
d.line((x3+34, y3+116, x3+346, y3+116), fill=LINE, width=2)
d.text((x3+34, y3+126), "点击「答案」按钮后弹出 · 标准运算符", font=f_small, fill=GRAY)

solutions = [
    "1. (3 + 3) × (9 - 5) = 24",
    "2. (9 - 3) × (5 - 1) = 24",
    "3. (5 + 3) × (9 ÷ 3) = 24",
    "4. 3 × 9 - (5 - 1) = 24",
    "5. 2³ × (9 - 5) + 8 = 24",
    "6. (9 + 3) × (5 - 3) = 24",
]
for i, s in enumerate(solutions):
    yy = y3 + 170 + i*58
    d.rounded_rectangle((x3+26, yy-8, x3+354, yy+40), radius=8,
                        fill=LIGHT if i % 2 == 0 else "white")
    d.text((x3+38, yy), s, font=f_eq, fill="#263238")

d.text((x3+34, y3+560), "运算符说明：", font=f_body, fill=NAVY)
d.text((x3+34, y3+592), "乘 ×   除 ÷   乘方 ³（如 2³）", font=f_small, fill=GRAY)
d.text((x3+34, y3+618), "不用 * / 等编程符号，按日常书写显示", font=f_small, fill=GRAY)
btn(x3+90, y3+690, 200, 62, "关闭", NAVY2)


# ================= 屏4：破纪录结算 =================
x4, y4 = 1300, 130
phone(x4, y4, "破纪录模式 · 本局结束")
d.text((x4+96, y4+110), "答错啦！", font=font(FB, 36), fill=RED)
d.text((x4+44, y4+180), "本局连续答对", font=f_body, fill=NAVY)
d.rounded_rectangle((x4+40, y4+216, x4+340, y4+308), radius=14, fill="#FFF3E0", outline=ORANGE, width=2)
d.text((x4+128, y4+234), "7 题", font=font(FB, 48), fill=ORANGE)
d.text((x4+44, y4+340), "历史最高纪录", font=f_body, fill=NAVY)
d.rounded_rectangle((x4+40, y4+376, x4+340, y4+468), radius=14, fill="#E8F5E9", outline=GREEN, width=2)
d.text((x4+126, y4+394), "12 题", font=font(FB, 48), fill=GREEN)
d.text((x4+80, y4+500), "★ 新纪录！", font=font(FB, 28), fill=ORANGE)
btn(x4+40, y4+570, 300, 66, "再来一局", NAVY)
btn(x4+40, y4+658, 300, 58, "返回主页", GRAY)


# ================= 底部说明 =================
d.text((40, 1070), "补充：暂停时弹出深色半透明遮罩盖住牌面与算式，白字「已暂停 · 点击继续」（延续舒尔特方格风格）；答案按钮在每道题常驻，点击展开全部解法；所有算式统一显示为 × ÷ ³ 等标准运算符。", font=f_small, fill=GRAY)

out = "F:/workbuddy/2026-11-01-09-22-25/TwentyFourGameAndroid/layout_preview.png"
img.save(out)
print("saved:", out, img.size)
