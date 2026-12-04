# -*- coding: utf-8 -*-
"""临时验证：探索结果勾选窗能正常打开（不抛 SplitterDistance 异常）。
   故意把 explore_split 设成历史越界值 500，检验程序会自己钳制。
"""
import os, sys, ctypes, threading, time

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Application

m.ensure_dir()
m.SETTINGS["explore_split"] = 500
m.set_status = lambda s: print("STATUS", s, flush=True)
m.dlog = lambda s: print("LOG", s, flush=True)

m.EXPLORED_PAGE_IMAGES = [
    {"url": "https://www.pixiv.net/artworks/111", "images": [
        {"u": "https://i.pximg.net/img-original/img/a_p0.jpg", "w": 1200, "h": 1600, "e": "jpg"}]},
    {"url": "https://www.pixiv.net/artworks/222", "images": [
        {"u": "https://i.pximg.net/img-original/img/b_p0.png", "w": 900, "h": 900, "e": "png"}]},
]

state = {"opened": False}

def watcher():
    # 窗口一旦出现就说明 Shown 已完成、SplitterDistance 设置成功
    for _ in range(40):
        try:
            if Application.OpenForms.Count > 0:
                state["opened"] = True
                break
        except Exception:
            pass
        time.sleep(0.1)
    time.sleep(1.0)
    print("FINAL opened=%s" % state["opened"], flush=True)
    os._exit(0 if state["opened"] else 3)

threading.Thread(target=watcher, daemon=True).start()
m.open_explore_picker()
# 正常情况 ShowDialog 会阻塞；能走到这里说明函数抛异常后返回了
print("RETURNED_EARLY", flush=True)
os._exit(2)
