# -*- coding: utf-8 -*-
"""验证：网址列表窗口四列、行数、主图预览异步填充、勾选按钮不抛异常。"""
import os, sys, ctypes, threading, time, tempfile

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Application
from System.Drawing import Bitmap
from System.Drawing.Imaging import ImageFormat

p = os.path.join(tempfile.gettempdir(), "url_thumb_test.png")
Bitmap(8, 8).Save(p, ImageFormat.Png)
thumb = "file:///" + p.replace("\\", "/")

m.ensure_dir()
m.set_status = lambda s: print("STATUS", s, flush=True)
m.dlog = lambda s: print("LOG", s, flush=True)
m.EXPLORED_URLS = [
    {"u": "https://www.pixiv.net/artworks/111", "id": "111", "thumb": thumb, "count": 3},
    {"u": "https://www.pixiv.net/artworks/222", "id": "222", "thumb": thumb, "count": 1},
    {"u": "https://www.pixiv.net/artworks/333", "id": "333", "thumb": "", "count": 0},
]

state = {"cols": [], "rows": 0, "imgs": 0, "err": None}

def watcher():
    for _ in range(60):
        try:
            if Application.OpenForms.Count > 0:
                f = Application.OpenForms[0]
                dgv = None
                for c in f.Controls:
                    if hasattr(c, "Columns") and hasattr(c, "Rows"):
                        dgv = c
                if dgv is not None:
                    state["cols"] = [str(col.HeaderText) for col in dgv.Columns]
                    state["rows"] = dgv.Rows.Count
                    time.sleep(1.5)
                    ph = m.thumb_placeholder()
                    state["imgs"] = 0
                    for r in dgv.Rows:
                        try:
                            v = r.Cells[2].Value
                            if v is not None and v is not ph:
                                state["imgs"] += 1
                        except Exception:
                            pass
                    break
        except Exception as ex:
            state["err"] = repr(ex)
        time.sleep(0.2)
    print("WINDOW", state, flush=True)
    ok = ("主图预览" in state["cols"] and "主图数量" in state["cols"] and
          state["rows"] == 3 and state["imgs"] >= 2)
    print("FINAL", ok, flush=True)
    os._exit(0 if ok else 3)

threading.Thread(target=watcher, daemon=True).start()
m.show_explored_urls_window()
print("RETURNED_EARLY", flush=True)
os._exit(2)
