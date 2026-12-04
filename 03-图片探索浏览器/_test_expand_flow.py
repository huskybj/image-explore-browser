# -*- coding: utf-8 -*-
"""临时验证：后台页自动点“查看全部”后，IMG_SCAN_JS 能抓到全部图片。"""
import os, sys, ctypes, json, base64, threading, tempfile

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Form, Application, DockStyle, Timer as WinFormsTimer
from System.Drawing import Size
from Microsoft.Web.WebView2.WinForms import WebView2

tmp = tempfile.mkdtemp(prefix="expand_flow_")
png = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")
for n in ("a.png", "b.png", "c.png"):
    with open(os.path.join(tmp, n), "wb") as f:
        f.write(png)
page = os.path.join(tmp, "art.html")
with open(page, "w", encoding="utf-8") as f:
    f.write("""<meta charset="utf-8"><body>
<button>10+</button><button>light</button><button>免费升级 pixiv Premium</button>
<img src="a.png" width="8" height="8">
<button id="more">查看全部</button>
<script>
document.getElementById('more').onclick=function(){
  var d=document.createElement('div');
  d.innerHTML='<img src="b.png" width="8" height="8"><img src="c.png" width="8" height="8">';
  document.body.appendChild(d); this.style.display='none';
};
</script></body>""")
url = "file:///" + page.replace("\\", "/")

form = Form(); form.Size = Size(900, 600)
wvb = WebView2(); wvb.Dock = DockStyle.Fill; form.Controls.Add(wvb)
results = []

def on_msg(s, e):
    try:
        d = json.loads(str(e.WebMessageAsJson))
        if d.get("action") == "expand_result":
            print("EXPAND", d.get("clicked"), d.get("clickedTexts"), flush=True)
        elif d.get("action") == "img_scan_result":
            results.append((d.get("token"), d.get("index"), len(d.get("images", []))))
            print("RESULT", results[-1], flush=True)
    except Exception as ex:
        print("MSGERR", repr(ex), flush=True)

def on_nav(s, e):
    if getattr(on_nav, "done", False):
        return
    on_nav.done = True
    core = wvb.CoreWebView2
    core.ExecuteScriptAsync(m.EXPAND_JS)
    tm = WinFormsTimer(); tm.Interval = 1500
    def scan(s=None, e=None):
        try:
            tm.Stop(); tm.Dispose()
        except Exception:
            pass
        core.ExecuteScriptAsync("window.__SB_SCAN_TOKEN=9;window.__SB_SCAN_INDEX=0;")
        core.ExecuteScriptAsync(m.IMG_SCAN_JS)
    tm.Tick += scan
    tm.Start()

def on_init(s, e):
    core = wvb.CoreWebView2
    core.WebMessageReceived += on_msg
    core.NavigationCompleted += on_nav
    core.Navigate(url)

wvb.CoreWebView2InitializationCompleted += on_init
wvb.EnsureCoreWebView2Async(None)

threading.Timer(14, lambda: os._exit(0)).start()
form.Show()
Application.Run(form)
