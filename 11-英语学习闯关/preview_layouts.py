# -*- coding: utf-8 -*-
"""英语背单词+语法游戏 界面草图：6 屏预览"""
from PIL import Image, ImageDraw, ImageFont

W, H = 430, 860
BG = "#F5F7FA"
NAVY = "#1A237E"
BLUE = "#3949AB"
GREEN = "#2E7D32"
ORANGE = "#EF6C00"
RED = "#C62828"
PURPLE = "#6A1B9A"
GRAY = "#546E7A"
LIGHT = "#FFFFFF"

def font(size, bold=False):
    paths = ["C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
             "C:/Windows/Fonts/simhei.ttf"]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

def rr(d, box, r, fill, outline=None, w=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=w)

def txt(d, xy, s, size, color, bold=False, anchor=None):
    d.text(xy, s, font=font(size, bold), fill=color, anchor=anchor)

def status(d, title):
    d.rectangle((0, 0, W, 40), fill=NAVY)
    txt(d, (16, 20), "9:41", 15, "#FFFFFF", True)
    txt(d, (W//2, 20), title, 17, "#FFFFFF", True, anchor="mm")
    txt(d, (W-16, 20), "▮▮▮", 14, "#FFFFFF", anchor="ra")

screens = []

# ---------- 屏1 主页 ----------
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
status(d, "英语学习闯关")
txt(d, (W//2, 92), "英语闯关王", 34, NAVY, True, anchor="mm")
txt(d, (W//2, 130), "高考词汇 · 语法闯关", 17, GRAY, anchor="mm")
# 词库信息
rr(d, (24, 158, W-24, 214), 12, "#E3F2FD", BLUE, 1)
txt(d, (W//2, 178), "词库：3500大纲 + 400新增 + 1000障碍词", 14, BLUE, True, anchor="mm")
txt(d, (W//2, 200), "共 4900 词 · 中英互译 · 全拼输入", 13, GRAY, anchor="mm")
# 四个入口
items = [
    ("每日打卡背单词", "自选10/15/20词 · 连打10天得小红花", GREEN),
    ("单词无限闯关", "每关5词 · 零点结算 · 挑战最高关", ORANGE),
    ("语法课堂", "知识点讲解 + 单选题 · 自由练习", PURPLE),
    ("成绩查询", "打卡天数 / 小红花 / 最高关 / 正确率", BLUE),
]
y = 236
for title, sub, col in items:
    rr(d, (24, y, W-24, y+96), 14, "#FFFFFF", col, 2)
    d.rounded_rectangle((38, y+18, 92, y+72), 10, fill=col)
    txt(d, (65, y+45), "★", 26, "#FFFFFF", True, anchor="mm")
    txt(d, (108, y+30), title, 19, col, True)
    txt(d, (108, y+62), sub, 12, GRAY)
    y += 112
txt(d, (W//2, H-56), "设计者：散步的哈士奇", 14, GRAY, anchor="mm")
txt(d, (W//2, H-32), "退出自动清空后台 · 不占资源", 12, GRAY, anchor="mm")
screens.append(im)

# ---------- 屏2 每日打卡：学习阶段 ----------
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
status(d, "每日打卡 · 学习")
txt(d, (W//2, 76), "今日任务 3 / 15", 22, NAVY, True, anchor="mm")
rr(d, (30, 100, W-30, 116), 8, "#E0E0E0")
rr(d, (30, 100, 30+(W-60)*3//15, 116), 8, GREEN)
txt(d, (W//2, 142), "先熟悉单词释义，学完开始背诵", 14, GRAY, anchor="mm")
# 单词卡
rr(d, (24, 170, W-24, 470), 16, "#FFFFFF", GREEN, 2)
txt(d, (W//2, 215), "abundant", 40, NAVY, True, anchor="mm")
txt(d, (W//2, 255), "/əˈbʌndənt/", 17, GRAY, anchor="mm")
d.line((60, 285, W-60, 285), fill="#E0E0E0", width=1)
txt(d, (48, 310), "adj. 丰富的；充裕的", 20, BLACK if False else "#212121", True)
txt(d, (48, 350), "例句：We have abundant time.", 15, GRAY)
txt(d, (48, 382), "我们有充裕的时间。", 15, GRAY)
txt(d, (48, 425), "词类：高考大纲 · 高频", 13, GREEN)
# 按钮
rr(d, (24, 500, 200, 556), 12, "#E8F5E9", GREEN, 2)
txt(d, (112, 528), "← 上一个", 18, GREEN, True, anchor="mm")
rr(d, (W-200, 500, W-24, 556), 12, "#E8F5E9", GREEN, 2)
txt(d, (W-112, 528), "下一个 →", 18, GREEN, True, anchor="mm")
rr(d, (24, 580, W-24, 640), 12, GREEN)
txt(d, (W//2, 610), "学完了，开始背诵打卡", 20, "#FFFFFF", True, anchor="mm")
txt(d, (W//2, 676), "连续打卡 7 天 · 已得 0 朵小红花", 14, ORANGE, True, anchor="mm")
txt(d, (W//2, 706), "满 10 天奖励 1 朵小红花 ×", 13, GRAY, anchor="mm")
screens.append(im)

# ---------- 屏3 每日打卡：背诵测试 ----------
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
status(d, "每日打卡 · 背诵")
txt(d, (W//2, 76), "背诵测试 4 / 15", 22, NAVY, True, anchor="mm")
txt(d, (W//2, 118), "看中文，输入英文单词（全拼）", 14, GRAY, anchor="mm")
# 中文提示卡
rr(d, (24, 150, W-24, 270), 16, "#FFF8E1", ORANGE, 2)
txt(d, (W//2, 185), "adj. 丰富的；充裕的", 24, "#212121", True, anchor="mm")
txt(d, (W//2, 230), "（提示：a _ _ _ _ _ _ _ t）", 15, GRAY, anchor="mm")
# 输入框
rr(d, (24, 300, W-24, 370), 12, "#FFFFFF", BLUE, 2)
txt(d, (44, 335), "输入英文答案...", 18, "#B0BEC5")
# 反馈
rr(d, (24, 390, W-24, 470), 12, "#E8F5E9", GREEN, 1)
txt(d, (W//2, 415), "正确！abundant", 20, GREEN, True, anchor="mm")
txt(d, (W//2, 448), "拼写完全正确（忽略大小写）", 13, GRAY, anchor="mm")
# 键盘示意
ky = 500
keys = ["a b c d e", "f g h i j k", "l m n o p q", "r s t u v w", "x y z  ⌫  ✓提交"]
for i, k in enumerate(keys):
    rr(d, (24, ky+i*54, W-24, ky+i*54+46), 8, "#FFFFFF", "#CFD8DC", 1)
    txt(d, (W//2, ky+i*54+23), k, 17, GRAY, anchor="mm")
screens.append(im)

# ---------- 屏4 无限闯关 ----------
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
status(d, "单词无限闯关")
txt(d, (W//2, 78), "第 12 关", 30, ORANGE, True, anchor="mm")
txt(d, (W//2, 118), "本关第 3 / 5 词 · 今日已闯 12 关", 14, GRAY, anchor="mm")
# 顶部按钮
rr(d, (24, 146, 150, 190), 10, "#ECEFF1", GRAY, 1)
txt(d, (87, 168), "暂停", 16, GRAY, True, anchor="mm")
rr(d, (W-150, 146, W-24, 190), 10, "#ECEFF1", GRAY, 1)
txt(d, (W-87, 168), "结束结算", 16, GRAY, True, anchor="mm")
# 中文提示
rr(d, (24, 214, W-24, 330), 16, "#FFF8E1", ORANGE, 2)
txt(d, (W//2, 250), "n. 环境；周围事物", 23, "#212121", True, anchor="mm")
txt(d, (W//2, 295), "（中译英，5词一关）", 14, GRAY, anchor="mm")
# 输入
rr(d, (24, 356, W-24, 426), 12, "#FFFFFF", BLUE, 2)
txt(d, (44, 391), "输入英文答案...", 18, "#B0BEC5")
rr(d, (W-160, 440, W-24, 494), 12, BLUE)
txt(d, (W-92, 467), "提交答案", 18, "#FFFFFF", True, anchor="mm")
# 关卡进度点
txt(d, (44, 540), "本关进度：", 14, GRAY)
for i in range(5):
    col = GREEN if i < 3 else "#CFD8DC"
    d.ellipse((130+i*52, 534, 158+i*52, 562), fill=col)
txt(d, (W//2, 610), "每关 5 词 · 全对进下一关", 14, GRAY, anchor="mm")
rr(d, (24, 646, W-24, 700), 10, "#FFF3E0", ORANGE, 1)
txt(d, (W//2, 673), "! 每天 24:00 强制结算当日闯关", 14, ORANGE, True, anchor="mm")
txt(d, (W//2, 726), "未点结束也自动记录，次日重开", 13, GRAY, anchor="mm")
screens.append(im)

# ---------- 屏5 语法课堂 ----------
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
status(d, "语法课堂")
txt(d, (W//2, 76), "语法知识点 · 练习", 22, PURPLE, True, anchor="mm")
txt(d, (W//2, 110), "非必打卡 · 自由学习", 13, GRAY, anchor="mm")
# 知识点标签
txt(d, (30, 146), "知识点：", 14, GRAY, True)
tags = ["时态", "定语从句", "非谓语", "虚拟语气"]
x = 96
for t in tags:
    w = 14*len(t)+20
    rr(d, (x, 138, x+w, 172), 8, "#F3E5F5", PURPLE, 1)
    txt(d, (x+w//2, 155), t, 13, PURPLE, True, anchor="mm")
    x += w+10
# 讲解卡
rr(d, (24, 190, W-24, 400), 14, "#FFFFFF", PURPLE, 2)
txt(d, (44, 212), "定语从句", 20, PURPLE, True)
d.line((44, 246, W-44, 246), fill="#EDE7F6", width=1)
txt(d, (44, 262), "修饰名词的句子，由关系词引导。", 15, "#212121")
txt(d, (44, 294), "• 指人：who / whom / whose", 15, "#212121")
txt(d, (44, 324), "• 指物：which / that", 15, "#212121")
txt(d, (44, 354), "• 状语关系：where / when / why", 15, "#212121")
# 单选题
txt(d, (30, 424), "练一练（单选题）", 16, PURPLE, True)
rr(d, (24, 456, W-24, 570), 12, "#FFFFFF", "#CE93D8", 1)
txt(d, (44, 478), "The book ___ I bought is useful.", 16, "#212121", True)
opts = ["A. who", "B. which", "C. whom", "D. what"]
x = 44
for i, o in enumerate(opts):
    xx = 44 + (i%2)*170; yy = 510 + (i//2)*36
    txt(d, (xx, yy), o, 15, "#212121")
rr(d, (24, 590, W-24, 644), 12, PURPLE)
txt(d, (W//2, 617), "提交答案", 19, "#FFFFFF", True, anchor="mm")
txt(d, (W//2, 680), "答对继续下一题 · 答错看解析", 13, GRAY, anchor="mm")
screens.append(im)

# ---------- 屏6 成绩查询 ----------
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
status(d, "成绩查询")
txt(d, (W//2, 76), "学习成就", 24, NAVY, True, anchor="mm")
# 四个统计卡
stats = [
    ("连续打卡", "7 天", GREEN),
    ("小红花", "2 朵", RED),
    ("单词最高关", "23 关", ORANGE),
    ("语法正确率", "78 %", PURPLE),
]
y = 120
for label, val, col in stats:
    rr(d, (24, y, W-24, y+104), 12, "#FFFFFF", col, 2)
    txt(d, (44, y+30), label, 15, GRAY)
    txt(d, (44, y+68), val, 26, col, True)
    y += 118
# 打卡日历
txt(d, (30, y+8), "近 14 天打卡：", 15, NAVY, True)
cal_y = y+40
import random
random.seed(3)
for i in range(14):
    c = GREEN if random.random() > 0.3 else "#CFD8DC"
    col_i = i % 7; row_i = i // 7
    xx = 30 + col_i*54; yy = cal_y + row_i*48
    d.ellipse((xx, yy, xx+40, yy+40), fill=c)
    txt(d, (xx+20, yy+20), "对" if c == GREEN else "·", 16, "#FFFFFF", True, anchor="mm")
txt(d, (W//2, cal_y+120), "连续 10 天 = 1 朵小红花", 14, RED, True, anchor="mm")
screens.append(im)

# ---------- 拼图 ----------
cols, rows = 3, 2
gap = 24
canvas = Image.new("RGB", (cols*W + (cols+1)*gap, rows*H + (rows+1)*gap), "#ECEFF1")
for i, s in enumerate(screens):
    r_, c_ = divmod(i, cols)
    canvas.paste(s, (gap + c_*(W+gap), gap + r_*(H+gap)))
canvas.save("layout_preview.png")
print("saved layout_preview.png", canvas.size)
