# -*- coding: utf-8 -*-
"""临时验证：v1.2 后台逐页扫描（token/index 去重、每页一次结果、Referer 透传）。"""
import os, sys, ctypes, json, base64, threading, tempfile

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Form, Application, DockStyle
from System.Drawing import Size
from Microsoft.Web.WebView2.WinForms import WebView2

tmp = tempfile.mkdtemp(prefix="explore_flow_")
png = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")
for n in ("a.png", "b.png", "c.png"):
    with open(os.path.join(tmp, n), "wb") as f:
        f.write(png)

pages = []
for name, imgs in (("p0.html", ["a.png", "b.png"]), ("p1.html", ["c.png"])):
    p = os.path.join(tmp, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write("<meta charset='utf-8'><body>" +
                "".join('<img src="%s" width="8" height="8">' % x for x in imgs) +
                "</body>")
    pages.append("file:///" + p.replace("\\", "/"))

form = Form(); form.Size = Size(900, 600)
wvb = WebView2(); wvb.Dock = DockStyle.Fill; form.Controls.Add(wvb)
results = []

def on_msg(s, e):
    try:
        d = json.loads(str(e.WebMessageAsJson))
        if d.get("action") == "img_scan_result":
            results.append((d.get("token"), d.get("index"), len(d.get("images", []))))
            print("PAGE_RESULT", results[-1], flush=True)
            if state["i"] < len(pages):
                wvb.CoreWebView2.Navigate(pages[state["i"]])
    except Exception as ex:
        print("MSGERR", repr(ex), flush=True)

state = {"i": 0}
def on_nav(s, e):
    i = state["i"]
    if i >= len(pages):
        return
    state["i"] += 1
    core = wvb.CoreWebView2
    core.ExecuteScriptAsync("window.__SB_SCAN_TOKEN=7;window.__SB_SCAN_INDEX=%d;" % i)
    core.ExecuteScriptAsync(m.IMG_SCAN_JS)

def on_init(s, e):
    core = wvb.CoreWebView2
    core.WebMessageReceived += on_msg
    core.NavigationCompleted += on_nav
    core.Navigate(pages[0])

wvb.CoreWebView2InitializationCompleted += on_init
wvb.EnsureCoreWebView2Async(None)

# Python 侧去重逻辑单测（不依赖 UI 泵）
def py_dedupe_test():
    m.EXPLORE_BUSY = True
    m.EXPLORE_CANCEL = False
    m.EXPLORE_TOKEN = 7
    m.EXPLORE_INDEX = 0
    m.EXPLORE_PAGE_URL = "https://www.pixiv.net/artworks/1"
    m.EXPLORE_QUEUE = ["p0", "p1"]
    m.EXPLORE_SEEN_MSGS = set()
    m.EXPLORE_RETRY = 0
    m.EXPLORED_PAGE_IMAGES = []
    m.EXPLORE_DONE_EVENTS = []
    payload = {"action": "img_scan_result", "token": 7, "index": 0,
               "images": [{"u": "http://img/a.png", "w": 8, "h": 8, "e": "png"}], "err": ""}
    class A:
        WebMessageAsJson = json.dumps(payload)
    m.on_explore_web_message(None, A())
    first = (m.EXPLORE_INDEX, len(m.EXPLORED_PAGE_IMAGES))
    m.EXPLORE_INDEX = 0   # 模拟迟到的同一页重复消息
    m.on_explore_web_message(None, A())
    second = (m.EXPLORE_INDEX, len(m.EXPLORED_PAGE_IMAGES))
    ref = m.EXPLORED_PAGE_IMAGES[0]["images"][0].get("referer") if m.EXPLORED_PAGE_IMAGES else ""
    print("PY_DEDUPE", first, second, "REF", ref, flush=True)
    print("PY_EXPECT", (1, 1), (0, 1), "https://www.pixiv.net/artworks/1", flush=True)
    m.EXPLORE_BUSY = False

threading.Timer(12, py_dedupe_test).start()
threading.Timer(16, lambda: os._exit(0)).start()
form.Show()
Application.Run(form)
