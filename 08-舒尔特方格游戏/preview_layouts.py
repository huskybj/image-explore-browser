# -*- coding: utf-8 -*-
"""生成三种布局的真实预览图，供大爷确认第三项'形状点缀'的正确含义。"""
import random, math
from PIL import Image, ImageDraw, ImageFont

def clip(poly, a, b, c):
    if not poly: return []
    out = []; n = len(poly)
    for i in range(n):
        cur = poly[i]; nxt = poly[(i+1) % n]
        dc = a*cur[0] + b*cur[1] - c
        dn = a*nxt[0] + b*nxt[1] - c
        ci = dc <= 1e-6; ni = dn <= 1e-6
        if ci: out.append(cur)
        if ci != ni:
            t = dc / (dc-dn)
            out.append((cur[0]+t*(nxt[0]-cur[0]), cur[1]+t*(nxt[1]-cur[1])))
    return out

def area(poly):
    if len(poly) < 3: return 0.0
    return abs(sum(poly[i][0]*poly[(i+1)%len(poly)][1] - poly[(i+1)%len(poly)][0]*poly[i][1]
                   for i in range(len(poly)))) / 2

def centroid(poly):
    if len(poly) < 3: return poly[0]
    a = cx = cy = 0
    for i in range(len(poly)):
        x1,y1 = poly[i]; x2,y2 = poly[(i+1)%len(poly)]
        cr = x1*y2 - x2*y1; a += cr; cx += (x1+x2)*cr; cy += (y1+y2)*cr
    a *= 0.5
    return (cx/(6*a), cy/(6*a)) if abs(a) > 1e-6 else poly[0]

def grid_cells(n, size=1000.0):
    """真正的等分网格：经典舒尔特方格"""
    cols = max(1, math.ceil(math.sqrt(n)))
    rows = max(1, math.ceil(n/cols))
    cells = []
    for r in range(rows):
        cnt = min(cols, n - r*cols)
        if cnt <= 0: break
        cw = size/cols; ch = size/rows
        for c in range(cnt):
            x0 = c*cw; x1 = x0 + cw; y0 = r*ch; y1 = y0 + ch
            cells.append([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    return cells

def split(n, size_var, shape_var, rng, size=1000.0):
    if size_var <= 0 and shape_var <= 0:
        return grid_cells(n, size)   # 最左端=真正等分小方格
    cells = [[(0,0),(size,0),(size,size),(0,size)]]
    min_area = size*size/n*0.10
    guard = 0
    while len(cells) < n and guard < n*60:
        guard += 1
        ws = [area(p)**0.35 for p in cells]
        idx = rng.choices(range(len(cells)), weights=ws)[0]
        poly = cells[idx]
        if area(poly) < min_area*2.3: continue
        cx = sum(p[0] for p in poly)/len(poly); cy = sum(p[1] for p in poly)/len(poly)
        span = math.sqrt(area(poly))
        # 第三项 shape_var: 概率决定这一刀是否用任意角度(产生斜边多边形)
        if rng.random() < shape_var:
            theta = rng.random()*2*math.pi
        else:
            theta = 0.0 if rng.random() < 0.5 else math.pi/2
        a = math.cos(theta); b = math.sin(theta)
        # 第二项 size_var: 偏移幅度决定大小差异
        off = (rng.random()*2-1)*span*0.30*size_var
        c = a*cx + b*cy + off
        p1 = clip(poly, a, b, c); p2 = clip(poly, -a, -b, -c)
        if len(p1) >= 3 and len(p2) >= 3 and area(p1) >= min_area and area(p2) >= min_area:
            cells[idx] = p1; cells.append(p2)
    return cells

PANEL = 380
GAP = 30
TOP = 70
W = PANEL*3 + GAP*4
H = PANEL + TOP + 60

img = Image.new('RGB', (W, H), '#F4F6FB')
draw = ImageDraw.Draw(img)
try:
    f_title = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 22)
    f_sub = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
    f_num = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 20)
except Exception:
    f_title = f_sub = f_num = ImageFont.load_default()

panels = [
    ('A 最简单：等分小方格', '块大小=最左  形状=最左', 0.0, 0.0, 111),
    ('B 中间：大小不一、仍是四边形', '块大小=最右  形状=最左', 0.95, 0.0, 222),
    ('C 最难：大小不一 + 多种形状', '块大小=最右  形状=最右（无缝铺满）', 0.95, 1.0, 333),
]

colors = ['#FFFFFF', '#EEF3FF', '#F7F1E6', '#EAF6F0', '#FBF0F0']

for pi, (title, sub, sv, shv, seed) in enumerate(panels):
    ox = GAP + pi*(PANEL+GAP)
    draw.text((ox, 12), title, font=f_title, fill='#26324A')
    draw.text((ox, 40), sub, font=f_sub, fill='#8492AC')
    cells = split(25, sv, shv, random.Random(seed))
    nums = list(range(1, 26)); random.Random(seed+7).shuffle(nums)
    for k, poly in enumerate(cells):
        pts = [(ox+x*PANEL/1000, TOP+y*PANEL/1000) for x,y in poly]
        draw.polygon(pts, fill=colors[k % len(colors)], outline='#9FB2D4')
        c = centroid(poly)
        # 数字字号跟随块大小
        fsz = max(11, min(26, int(math.sqrt(area(poly))*PANEL/1000*0.42)))
        nf = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', fsz)
        draw.text((ox+c[0]*PANEL/1000, TOP+c[1]*PANEL/1000), str(nums[k]),
                  font=nf, fill='#26324A', anchor='mm')
    draw.rectangle([ox, TOP, ox+PANEL, TOP+PANEL], outline='#3F6FE8', width=2)

draw.text((GAP, H-40), '关键点：三幅图里所有块都严丝合缝铺满正方形，块与块的边缘互相贴住、没有缝隙；变的只是「大小」和「块的形状种类」。',
          font=f_sub, fill='#44516B')

out = 'F:/workbuddy/2026-11-01-09-22-25/SchulteGridAndroid/layout_preview.png'
img.save(out)
print('saved', out, img.size)
