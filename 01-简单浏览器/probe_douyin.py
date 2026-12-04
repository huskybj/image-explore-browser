# -*- coding: utf-8 -*-
"""探测：读取抖音页面内部文本与窗口尺寸，判断顶部搜索栏是否渲染。"""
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
form.Activate()

tab = sb.current_tab_obj()
tab.navigate("https://www.douyin.com/")

js = """(function(){
  var t = document.body ? document.body.innerText : '';
  var hasSearch = !!document.querySelector('input[placeholder*="搜索"]');
  var ph = '';
  try { ph = (document.querySelector('input[placeholder*="搜索"]')||{}).placeholder || ''; } catch(e){}
  return JSON.stringify({text:t.substring(0,600), hasSearch:hasSearch, ph:ph,
      w:window.innerWidth, h:window.innerHeight, title:document.title});
})()"""

state = {"task": None, "done": False}
def on_nav(s, e):
    try:
        core = tab.wv.CoreWebView2
        if core is not None:
            sb.dlog("PROBE navdone, executing js")
            state["task"] = core.ExecuteScriptAsync(js)
    except Exception as ex:
        sb.dlog("PROBE nav err " + repr(ex))
tab.wv.NavigationCompleted += on_nav

poll = WinFormsTimer()
poll.Interval = 400
def on_tick(s, e):
    t = state["task"]
    if t is not None and t.IsCompleted and not state["done"]:
        state["done"] = True
        try:
            sb.dlog("PROBE RESULT " + str(t.Result))
        except Exception as ex:
            sb.dlog("PROBE result err " + repr(ex))
        os._exit(0)
poll.Tick += on_tick
poll.Start()

def closer():
    time.sleep(20)
    sb.dlog("PROBE timeout")
    os._exit(0)
import threading as _th
_th.Thread(target=closer, daemon=True).start()
Application.Run(form)
