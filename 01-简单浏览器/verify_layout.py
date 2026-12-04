# -*- coding: utf-8 -*-
"""验证真实布局：菜单行和网页是否重叠，网页视口是否完整。"""
import sys, os, time, ctypes
ctypes.windll.ole32.CoInitializeEx(None, 0x2)
sys.argv = ["probe"]
import simple_browser_v2 as sb
from System.Windows.Forms import Form, Application, Timer as WinFormsTimer

form = Form()
form.Size = sb.Size(1280, 800)
form.StartPosition = sb.FormStartPosition.CenterScreen
sb.FORM = form
sb.build_ui(form)
form.Show()

# 打印各控件几何
for name, ctl in [("menu(菜单行)", None)]:
    pass
sb.dlog("LAYOUT form client=({},{})".format(form.ClientSize.Width, form.ClientSize.Height))
for ctl in form.Controls:
    try:
        sb.dlog("LAYOUT ctrl name={} type={} Y={} H={} Dock={}".format(
            ctl.Name, ctl.GetType().Name, ctl.Location.Y, ctl.Height, ctl.Dock))
    except Exception as e:
        sb.dlog("LAYOUT ctrl err " + repr(e))
sb.dlog("LAYOUT tabctl Y={} H={}".format(sb.tabctl.Location.Y, sb.tabctl.Height))
try:
    pg = sb.tabctl.SelectedTab
    sb.dlog("LAYOUT tabpage H={} webview H={}".format(pg.Height, tab.wv.Height if False else 0))
except Exception as e:
    sb.dlog("LAYOUT pg err " + repr(e))

tab = sb.current_tab_obj()
# 加载一个本地测试页：顶部有巨大红条标记
test_html = """<!doctype html><html><head><meta charset=utf-8></head>
<body style="margin:0">
<div id=topmark style="height:120px;background:#e00;color:#fff;font-size:40px">WEBPAGE TOP MARKER</div>
<div style="height:3000px;background:#eee">content</div>
</body></html>"""
tp = os.path.join(os.path.dirname(__file__), "layout_test.html")
with open(tp, "w", encoding="utf-8") as f:
    f.write(test_html)
tab.navigate("file:///" + tp.replace("\\", "/"))

js = """(function(){var m=document.getElementById('topmark');var r=m?m.getBoundingClientRect():{top:-999};
return JSON.stringify({markerTop:r.top, markerH:r.height, innerH:window.innerHeight, scrollY:window.scrollY});})()"""
state = {"task": None}
def on_nav(s, e):
    try:
        core = tab.wv.CoreWebView2
        if core is not None:
            state["task"] = core.ExecuteScriptAsync(js)
    except Exception as ex:
        sb.dlog("LAYOUT nav err " + repr(ex))
tab.wv.NavigationCompleted += on_nav

poll = WinFormsTimer(); poll.Interval = 400; done = {"v": False}
def on_tick(s, e):
    t = state["task"]
    if t is not None and t.IsCompleted and not done["v"]:
        done["v"] = True
        sb.dlog("LAYOUT RESULT " + str(t.Result))
        sb.dlog("LAYOUT webview Bounds Y={} H={}".format(tab.wv.Location.Y, tab.wv.Height))
        os._exit(0)
poll.Tick += on_tick; poll.Start()
Application.Run(form)
