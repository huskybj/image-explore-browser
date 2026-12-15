# -*- coding: utf-8 -*-
"""英语学习闯关 专属图标：绿色渐变底 + 打开的书 + ABC/单词元素"""
from PIL import Image, ImageDraw, ImageFont
import os

S = 512
def font(sz, bold=True):
    for p in (["C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
               "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"]):
        try: return ImageFont.truetype(p, sz)
        except Exception: pass
    return ImageFont.load_default()

im = Image.new("RGBA",(S,S),(0,0,0,0))
d = ImageDraw.Draw(im)
# 渐变底
for y in range(S):
    t=y/S
    r=int(26+(46-26)*t); g=int(35+(125-35)*t); b=int(126+(52-126)*t)
    d.line((0,y,S,y),fill=(r,g,b,255))
# 圆角外框（自适应）
d.rounded_rectangle((18,18,S-18,S-18),radius=96,outline=(255,255,255,90),width=6)

# 打开的书（两页）
white=(255,255,255,255)
d.polygon([(90,300),(246,270),(246,410),(90,435)],fill=white)
d.polygon([(422,300),(266,270),(266,410),(422,435)],fill=(232,245,233,255))
d.line((256,268,256,414),fill=(26,35,126,255),width=8)
# 书页横线
for yy in [315,342,369]:
    d.line((110,yy,232,yy-10),fill=(187,222,191,255),width=6)
    d.line((280,yy-10,402,yy),fill=(187,222,191,255),width=6)

# 上方 ABC + 单词标记
d.text((S//2,175),"ABC",font=font(104,True),fill=(255,202,40,255),anchor="mm")

im.convert("RGB").save("icon_preview.png")

BASE="app/src/main/res"
for name,size in [("mipmap-mdpi",48),("mipmap-hdpi",72),("mipmap-xhdpi",96),("mipmap-xxhdpi",144),("mipmap-xxxhdpi",192)]:
    p=os.path.join(BASE,name); os.makedirs(p,exist_ok=True)
    im.resize((size,size),Image.LANCZOS).convert("RGB").save(os.path.join(p,"ic_launcher.png"))
print("icon done")
