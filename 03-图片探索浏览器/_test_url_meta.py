# -*- coding: utf-8 -*-
"""验证：网址探索回传附带 thumb/count，且网址发现结果不受影响。"""
import os, sys, ctypes, json, threading, tempfile

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Form, Application, DockStyle
from System.Drawing import Size
from Microsoft.Web.WebView2.WinForms import WebView2

html = """<!doctype html><meta charset="utf-8"><body>
<div class="card">
  <a href="/artworks/111">
    <img src="https://i.pximg.net/c/250x250_80_a2/custom-thumb/img/111_p0_custom1200.jpg">
    <div class="pageCount"><span>3</span></div>
  </a>
</div>
<div class="card">
  <a href="/en/artworks/222"><img data-src="https://i.pximg.net/c/48x48/img/222_p0.jpg"></a>
</div>
<div class="card">
  <a href="/artworks/333"><img src="https://s.pximg.net/common/images/logo.png"></a>
</div>
<a href="https://example.com/artworks/999">X</a>
<script>window.__x={"u":"https:\\/\\/www.pixiv.net\\/artworks\\/444"};</script>
</body>"""
path = os.path.join(tempfile.gettempdir(), "url_meta_test.html")
with open(path, "w", encoding="utf-8") as f:
    f.write(html)
url = "file:///" + path.replace("\\", "/")

form = Form()
form.Size = Size(900, 600)
wvb = WebView2()
wvb.Dock = DockStyle.Fill
form.Controls.Add(wvb)

result = {}

def on_msg(s, e):
    try:
        msg = json.loads(str(e.WebMessageAsJson))
        if msg.get("action") != "url_explore_result":
            return
        rows = msg.get("urls", [])
        result["rows"] = {x.get("id", ""): x for x in rows}
        ids = sorted(result["rows"])
        print("IDS", ids, flush=True)
        for k in ids:
            r = result["rows"][k]
            print("ROW", k, "thumb=", r.get("thumb", ""), "count=", r.get("count", 0), flush=True)
        print("DBG", msg.get("dbg"), flush=True)
        ok = (ids == ["111", "222", "333", "444"] and
              "i.pximg.net" in result["rows"]["111"].get("thumb", "") and
              int(result["rows"]["111"].get("count", 0)) == 3 and
              "i.pximg.net" in result["rows"]["222"].get("thumb", "") and
              not result["rows"]["333"].get("thumb", "") and
              not result["rows"]["444"].get("thumb", ""))
        print("FINAL", ok, flush=True)
        os._exit(0 if ok else 3)
    except Exception as ex:
        print("MSGERR", repr(ex), flush=True)
        os._exit(4)

def on_nav(s, e):
    if getattr(on_nav, "done", False):
        return
    on_nav.done = True
    try:
        wvb.CoreWebView2.ExecuteScriptAsync(m.URL_EXPLORE_JS)
    except Exception as ex:
        print("INJECTERR", repr(ex), flush=True)
        os._exit(5)

def on_init(s, e):
    core = wvb.CoreWebView2
    core.WebMessageReceived += on_msg
    core.NavigationCompleted += on_nav
    core.Navigate(url)

wvb.CoreWebView2InitializationCompleted += on_init
wvb.EnsureCoreWebView2Async(None)

threading.Timer(8, lambda: (print("TIMEOUT", flush=True), os._exit(6))).start()
form.Show()
Application.Run(form)
