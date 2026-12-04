# -*- coding: utf-8 -*-
"""临时验证 v1.6 PIXIV_API_JS：
   场景1 页面 URL 不含 /artworks/数字，作品 ID 由 Python 传入，ajax 正常 -> 拿到原图；
   场景2 ajax 被强制失败 -> 从页面 __NEXT_DATA__ 里挖出 i.pximg.net 原图。
"""
import os, sys, ctypes, json, threading, tempfile

ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_explore_browser as m

from System.Windows.Forms import Form, Application, DockStyle, Timer as WinFormsTimer
from System.Drawing import Size
from Microsoft.Web.WebView2.WinForms import WebView2

tmp = tempfile.mkdtemp(prefix="pixiv_api_")
# 注意：页面故意不放在 /artworks/数字 路径下，验证 ID 完全靠 Python 传入
page = os.path.join(tmp, "plain_page.html")
with open(page, "w", encoding="utf-8") as f:
    f.write("""<meta charset="utf-8"><body>
<img src="logo.png" width="96" height="96">
<script type="application/json" id="__NEXT_DATA__">
{"illust":{"urls":{"original":"https:\\/\\/i.pximg.net\\/img-original\\/img\\/2026\\/12\\/03\\/x_p0.jpg"}},
 "pages":[{"urls":{"original":"https:\\/\\/i.pximg.net\\/img-original\\/img\\/2026\\/12\\/03\\/x_p1.png"}}]}
</script>
<script>
window.fetch = function(u){
  if(window.__SB_FORCE_AJAX_FAIL__) return Promise.reject(new Error('mock 403'));
  var meta = {error:false, body:{width:1200,height:1600}};
  var pages = {error:false, body:[
    {width:1200,height:1600,urls:{original:'https://i.pximg.net/img-original/img/2026/12/03/a_p0.jpg',regular:'https://i.pximg.net/c/600x1200_90/img-master/img/a_p0.jpg'}},
    {width:1000,height:800,urls:{original:'https://i.pximg.net/img-original/img/2026/12/03/a_p1.png',regular:'https://i.pximg.net/c/600x1200_90/img-master/img/a_p1.png'}}
  ]};
  var body = (String(u).indexOf('/pages')>=0) ? pages : meta;
  return Promise.resolve({ok:true, status:200, json:function(){return Promise.resolve(body);}});
};
</script></body>""")
url = "file:///" + page.replace("\\", "/")

form = Form(); form.Size = Size(800, 500)
wvb = WebView2(); wvb.Dock = DockStyle.Fill; form.Controls.Add(wvb)
core_ref = [None]
ok1 = [False]; ok2 = [False]

def second():
    c = core_ref[0]
    c.ExecuteScriptAsync("window.__SB_ARTWORK_ID__='999';window.__SB_SCAN_TOKEN=3;"
                         "window.__SB_SCAN_INDEX=2;window.__SB_FORCE_AJAX_FAIL__=true;")
    c.ExecuteScriptAsync(m.PIXIV_API_JS)

def on_msg(s, e):
    try:
        d = json.loads(str(e.WebMessageAsJson))
        if d.get("action") != "img_scan_result":
            return
        idx = d.get("index")
        imgs = d.get("images", [])
        print("TEST%s src=%s err=%s dbg=%s imgs=%s" %
              (idx, d.get("source"), d.get("err"), str(d.get("dbg"))[:110],
               [x.get("u") for x in imgs]), flush=True)
        if idx == 1:
            ok1[0] = (d.get("source") == "pixiv_api" and len(imgs) == 2 and
                      d.get("dbg", {}).get("id") == "999" and
                      all(x.get("w", 0) > 0 for x in imgs))
            second()
        elif idx == 2:
            ok2[0] = (d.get("source") == "pixiv_api" and len(imgs) >= 2 and
                      all("i.pximg.net" in x.get("u", "") for x in imgs))
            print("FINAL test1=%s test2=%s" % (ok1[0], ok2[0]), flush=True)
            os._exit(0 if (ok1[0] and ok2[0]) else 2)
    except Exception as ex:
        print("MSGERR", repr(ex), flush=True)

def on_init(s, e):
    core = wvb.CoreWebView2
    core_ref[0] = core
    core.WebMessageReceived += on_msg
    core.Navigate(url)
    tm = WinFormsTimer(); tm.Interval = 1200
    def go(s=None, e=None):
        try:
            tm.Stop(); tm.Dispose()
        except Exception:
            pass
        core.ExecuteScriptAsync("window.__SB_ARTWORK_ID__='999';window.__SB_SCAN_TOKEN=3;"
                                "window.__SB_SCAN_INDEX=1;window.__SB_FORCE_AJAX_FAIL__=false;")
        core.ExecuteScriptAsync(m.PIXIV_API_JS)
    tm.Tick += go
    tm.Start()

wvb.CoreWebView2InitializationCompleted += on_init
wvb.EnsureCoreWebView2Async(None)
threading.Timer(20, lambda: (print("TIMEOUT", flush=True), os._exit(3))).start()
form.Show()
Application.Run(form)
