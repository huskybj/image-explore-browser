# -*- coding: utf-8 -*-
"""临时验证：相对作品链接 / 转义链接 / 延时补扫 / 外域过滤。"""
import os, sys, ctypes, json, threading, tempfile

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Form, Application, DockStyle
from System.Drawing import Size
from Microsoft.Web.WebView2.WinForms import WebView2

html = """<!doctype html><meta charset="utf-8"><body>
<a href="/artworks/111">A</a>
<a href="/en/artworks/222">B</a>
<div data-url="https:\\/\\/www.pixiv.net\\/artworks\\/333">C</div>
<a href="https://example.com/artworks/999">X</a>
<a href="/users/777">U</a>
<script>window.__x = {"u":"https:\\/\\/www.pixiv.net\\/artworks\\/444"};</script>
</body>"""
path = os.path.join(tempfile.gettempdir(), "url_explore_test.html")
with open(path, "w", encoding="utf-8") as f:
    f.write(html)
url = "file:///" + path.replace("\\", "/")
print("URL", url, flush=True)

form = Form()
form.Size = Size(900, 600)
wvb = WebView2()
wvb.Dock = DockStyle.Fill
form.Controls.Add(wvb)

def on_msg(s, e):
    try:
        msg = json.loads(str(e.WebMessageAsJson))
        if msg.get("action") == "url_explore_result":
            ids = sorted(x.get("id", "") for x in msg.get("urls", []))
            print("IDS", ids, flush=True)
            print("DBG", msg.get("dbg"), flush=True)
            print("EXPECT", ["111", "222", "333", "444"], flush=True)
    except Exception as ex:
        print("MSGERR", repr(ex), flush=True)

def on_nav(s, e):
    if getattr(on_nav, "done", False):
        return
    on_nav.done = True
    print("NAV done", flush=True)
    try:
        wvb.CoreWebView2.ExecuteScriptAsync(m.URL_EXPLORE_JS)
    except Exception as ex:
        print("INJECTERR", repr(ex), flush=True)

def on_init(s, e):
    print("CORE init", flush=True)
    core = wvb.CoreWebView2
    core.WebMessageReceived += on_msg
    core.NavigationCompleted += on_nav
    core.Navigate(url)

wvb.CoreWebView2InitializationCompleted += on_init
wvb.EnsureCoreWebView2Async(None)

threading.Timer(7, lambda: os._exit(0)).start()
form.Show()
Application.Run(form)
