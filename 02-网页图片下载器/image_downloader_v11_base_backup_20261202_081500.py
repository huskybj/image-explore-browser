# -*- coding: utf-8 -*-
"""
网页图片下载器 v1.0（WebView2 版）
作者：散步的哈士奇，只为你最简单的需求而做！

基于简单浏览器 v2.5 的图片扫描/下载内核。
用法：粘贴一个网页地址 → 程序自动扫描整页图片 → 按设定条件批量下载。
网页在后台静默加载，不显示浏览器窗口；不碰不运行，没有常驻后台。
"""
import os
import sys
import json
import time
import threading
import ctypes
import tempfile
import urllib.request
from urllib.parse import quote, urlparse
from datetime import datetime

import clr
import webview as _webview


def _dll(name):
    """从 webview 包定位 WebView2 .NET 程序集（打包后自包含）。"""
    base = os.path.dirname(_webview.__file__)
    candidates = [
        os.path.join(base, "lib", name),
        os.path.join(getattr(sys, "_MEIPASS", base), "lib", name),
        os.path.join(getattr(sys, "_MEIPASS", base), name),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    try:
        from webview.platforms.edgechromium import interop_dll_path
        return interop_dll_path(name)
    except Exception:
        return name


clr.AddReference(_dll("Microsoft.Web.WebView2.Core.dll"))
clr.AddReference(_dll("Microsoft.Web.WebView2.WinForms.dll"))
clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")

from System.Windows.Forms import (
    Form, Application, Label, Button, TextBox, ComboBox, Panel, DataGridView,
    DataGridViewTextBoxColumn, DockStyle, MessageBox, MessageBoxButtons,
    MessageBoxIcon, DialogResult, FolderBrowserDialog, NumericUpDown,
    ComboBoxStyle, Timer as WinFormsTimer, FormStartPosition, AnchorStyles,
)
from System import Decimal as SysDecimal
from System.Drawing import Size, Point, Color, Font
from Microsoft.Web.WebView2.WinForms import WebView2

# ---------------- 常量 ----------------
AUTHOR = "散步的哈士奇"
BANNER = "作者：散步的哈士奇，只为你最简单的需求而做！"
APP_TITLE = "网页图片下载器"
VERSION = "1.0"

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", tempfile.gettempdir()), "ImageDownloader")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
LOG_FILE = r"F:\Users\Administrator\Desktop\网页图片下载器-日志.txt"
IMG_FORMATS = ["全部", "jpg", "jpeg", "png", "gif", "webp", "bmp"]


def dlog(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (datetime.now().strftime("%H:%M:%S"), msg))
    except Exception:
        pass


def _real_desktop():
    preferred = r"F:\Users\Administrator\Desktop"
    if os.path.isdir(preferred):
        return preferred
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
        p = os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])
        winreg.CloseKey(k)
        if os.path.isdir(p):
            return p
    except Exception:
        pass
    return os.path.join(os.environ.get("USERPROFILE", tempfile.gettempdir()), "Desktop")


def ensure_dir():
    os.makedirs(CONFIG_DIR, exist_ok=True)


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def normalize_url(text):
    text = (text or "").strip()
    if not text:
        return ""
    low = text.lower()
    if low.startswith(("http://", "https://", "file://")):
        return text
    if "." in text and " " not in text:
        return "https://" + text
    return "https://www.baidu.com/s?wd=" + quote(text)


def dec_int(v):
    """pythonnet 的 NumericUpDown.Value 是 System.Decimal，必须先转字符串。"""
    try:
        return int(str(v))
    except Exception:
        return 0


def open_folder(path):
    try:
        target = path if path and os.path.isdir(path) else (os.path.dirname(path) if path else "")
        if target and os.path.isdir(target):
            os.startfile(target)
        else:
            set_status("目录不存在：" + str(path))
    except Exception as e:
        set_status("打开文件夹失败：" + str(e)[:40])


# ---------------- 全局状态 ----------------
SETTINGS = {}
UI_PUMP = None
DL_EVENTS = []
DL_ACTIVE = False
DL_CANCEL = False
SCAN_BUSY = False
NAV_ARMED = False
CURRENT_URL = ""
PENDING_URL = ""
FORM = None
WVB = None
GRID = None
STATUS = None
URL_BOX = None
BTN_START = None
BTN_STOP = None
AUTO_TIMER = None


IMG_SCAN_JS = r"""
(function(){
  if(window.__SB_IMG_SCAN_RUNNING__) return;
  window.__SB_IMG_SCAN_RUNNING__ = true;
  var posted = false;
  var T0 = Date.now();
  var LIMIT = 22000;          // 单次扫描硬上限，防止无限滚动页面卡死
  var out = [], seen = Object.create(null);

  function post(images, err){
    if(posted) return;
    posted = true;
    window.__SB_IMG_SCAN_RUNNING__ = false;
    try{
      if(window.chrome && window.chrome.webview)
        window.chrome.webview.postMessage({action:'img_scan_result',images:images||[],err:err||''});
    }catch(e){}
  }
  function abs(u){
    u = String(u||'').trim();
    if(!u || u.indexOf('data:')===0 || u.indexOf('blob:')===0) return '';
    if(u.indexOf('//')===0) u = (location.protocol==='https:'?'https:':'http:')+u;
    try{ u = new URL(u, document.baseURI||location.href).href; }catch(e){}
    return u;
  }
  function extOf(u){
    var p = String(u||'').split('#')[0].split('?')[0];
    var e = (p.split('.').pop()||'').toLowerCase();
    return /^[a-z0-9]{2,5}$/.test(e) ? e : '';
  }
  function add(u,w,h,src){
    u = abs(u);
    if(!u) return;
    var key = u.split('#')[0].split('?')[0];
    if(seen[key]) return;
    seen[key] = 1;
    out.push({u:u, w:Math.max(0,Math.round(w||0)), h:Math.max(0,Math.round(h||0)), e:extOf(u), s:src||''});
  }
  function pickSrcset(ss){
    ss = String(ss||'').trim();
    if(!ss) return '';
    var best = '', bw = -1;
    var parts = ss.split(',');
    for(var i=0;i<parts.length;i++){
      var bits = parts[i].trim().split(/\s+/);
      if(!bits.length || !bits[0]) continue;
      var w = 0;
      for(var j=1;j<bits.length;j++){
        var m = /^(\d+(?:\.\d+)?)w$/.exec(bits[j]);
        if(m) w = parseFloat(m[1]);
      }
      if(w >= bw){ bw = w; best = bits[0]; }
    }
    return best;
  }
  var LAZY_ATTRS = ['data-src','data-original','data-lazy-src','data-echo',
                    'data-url','data-image','data-big','data-full','data-lazy',
                    'data-original-src','data-srcset','data-lazyload'];

  function forceImages(root){
    var scope = root || document;
    var imgs = scope.querySelectorAll('img');
    for(var i=0;i<imgs.length;i++){
      var im = imgs[i];
      try{ im.loading = 'eager'; im.setAttribute('loading','eager'); }catch(e){}
      var lazy = '', chosen = '';
      for(var a=0;a<LAZY_ATTRS.length;a++){
        var v = im.getAttribute(LAZY_ATTRS[a]);
        if(v && String(v).indexOf('data:')!==0){ lazy = String(v); chosen = LAZY_ATTRS[a]; break; }
      }
      if(lazy){
        var u = (chosen==='data-srcset' || lazy.indexOf(' ')>=0) ? pickSrcset(lazy) : lazy;
        if(u){
          var full = abs(u);
          if(full && full !== im.getAttribute('src')){
            try{ im.src = full; }catch(e){}
          }
        }
      }
      try{ if(typeof im.decode === 'function') im.decode().catch(function(){}); }catch(e){}
    }
    var srcs = scope.querySelectorAll('source[srcset],source[data-srcset]');
    for(var k=0;k<srcs.length;k++){
      var s = srcs[k];
      var ss = s.getAttribute('srcset') || s.getAttribute('data-srcset') || '';
      var best = pickSrcset(ss);
      if(best) add(best,0,0,'source');
      var par = s.parentNode;
      if(par && par.tagName === 'PICTURE'){
        var pimg = par.querySelector('img');
        if(pimg && best && !pimg.getAttribute('src')){
          try{ pimg.src = abs(best) || best; }catch(e){}
        }
      }
    }
  }

  function findScrollers(){
    var arr = [];
    var all = document.querySelectorAll('body *');
    for(var i=0;i<all.length;i++){
      try{
        var el = all[i];
        if(el.scrollHeight - el.clientHeight > 150 &&
           /(auto|scroll)/.test(getComputedStyle(el).overflowY)){
          arr.push({el:el, y:0, max:el.scrollHeight-el.clientHeight});
        }
      }catch(e){}
    }
    return arr.slice(0,20);
  }

  var doc = document.scrollingElement || document.documentElement || document.body;
  var y0 = window.pageYOffset || doc.scrollTop || 0;
  var step = Math.max(250, Math.floor((window.innerHeight||800)*0.75));
  var scrollers = findScrollers();
  var y0s = scrollers.map(function(s){ return s.el.scrollTop; });
  var tick = 0;
  var timer = setInterval(function(){
    if(Date.now()-T0 > LIMIT){ finish(); return; }
    try{ forceImages(document); }catch(e){}
    var maxY = Math.max(0, (doc.scrollHeight||document.body.scrollHeight||0)-(window.innerHeight||0));
    try{
      window.scrollTo(0, Math.min(tick*step, maxY));
      for(var i=0;i<scrollers.length;i++){
        var s = scrollers[i];
        s.el.scrollTop = Math.min(s.y, s.max);
        s.y += Math.max(200, Math.floor((s.el.clientHeight||400)*0.8));
      }
    }catch(e){}
    tick++;
    if(tick > 120 || (tick > 3 && tick*step > maxY)){
      clearInterval(timer);
      setTimeout(finish, 400);
    }
  }, 150);

  function finish(){
    clearInterval(timer);
    try{
      window.scrollTo(0, y0);
      for(var i=0;i<scrollers.length;i++){
        try{ scrollers[i].el.scrollTop = y0s[i]; }catch(e){}
      }
    }catch(e){}
    var t1 = Date.now();
    var wt = setInterval(function(){
      try{ forceImages(document); }catch(e){}
      var pending = 0, imgs = document.querySelectorAll('img');
      for(var i=0;i<imgs.length;i++){ if(!imgs[i].complete) pending++; }
      if(pending === 0 || Date.now()-t1 > 5000 || Date.now()-T0 > LIMIT){
        clearInterval(wt);
        collect();
      }
    }, 180);
  }

  // 尺寸未知（srcset 候选 / CSS 背景 / 懒加载未完成）的条目，用内存图片再取一次真实宽高，
  // 避免列表里出现 0x0、也避免规则无法判断而误勾选。最多补 150 张，6.5 秒兜底。
  function fillSizes(cb){
    var need = out.filter(function(x){ return !x.w || !x.h; }).slice(0,150);
    if(!need.length){ cb(); return; }
    var left = need.length, finished = false;
    var guard = setTimeout(done, 6500);
    function done(){
      if(finished) return;
      finished = true;
      clearTimeout(guard);
      cb();
    }
    need.forEach(function(x){
      var settled = false;
      function settle(w,h){
        if(settled) return;
        settled = true;
        if(w>0 && h>0){ x.w = w; x.h = h; }
        if(--left <= 0) done();
      }
      try{
        var im = new Image();
        im.onload = function(){ settle(im.naturalWidth||0, im.naturalHeight||0); };
        im.onerror = function(){ settle(0,0); };
        im.src = x.u;
        setTimeout(function(){ settle(0,0); }, 3000);
      }catch(e){ settle(0,0); }
    });
  }

  function collect(){
    try{
      var imgs = document.querySelectorAll('img');
      for(var i=0;i<imgs.length;i++){
        var im = imgs[i];
        try{ add(im.currentSrc || im.src, im.naturalWidth, im.naturalHeight, 'img'); }catch(e){}
        var ss = im.getAttribute('srcset') || im.getAttribute('data-srcset') || '';
        if(ss){ var b = pickSrcset(ss); if(b) add(b,0,0,'srcset'); }
      }
      var all = document.querySelectorAll('body *');
      for(var j=0;j<all.length;j++){
        try{
          var bg = getComputedStyle(all[j]).backgroundImage;
          if(bg && bg !== 'none'){
            var re = /url\(\s*(['"]?)(.*?)\1\s*\)/g, m;
            while((m = re.exec(bg))) add(m[2],0,0,'bg');
          }
        }catch(e){}
      }
      var frames = document.querySelectorAll('iframe');
      for(var k=0;k<frames.length;k++){
        try{
          var d = frames[k].contentDocument;
          if(!d) continue;
          var fi = d.querySelectorAll('img');
          for(var n=0;n<fi.length;n++){
            var u = fi[n].currentSrc || fi[n].src;
            if(u){
              try{ u = new URL(u, d.baseURI || location.href).href; }catch(e){}
              add(u, fi[n].naturalWidth, fi[n].naturalHeight, 'iframe');
            }
          }
        }catch(e){}
      }
      if(out.length > 600) out = out.slice(0,600);
      fillSizes(function(){ post(out, ''); });
    }catch(e){ post([], String(e)); }
  }
})();
"""



# ---------------- 图片规则与下载内核（沿用简单浏览器 v2.5） ----------------
def img_setting(key, default):
    return SETTINGS.get(key, default)


def img_rules_summary():
    return "格式=%s 最小尺寸=%dx%d 最小大小=%dKB" % (
        img_setting("img_fmt", "全部"), img_setting("img_min_w", 0),
        img_setting("img_min_h", 0), img_setting("img_min_kb", 0))


def _ext_of(item):
    e = (item.get("e") or "").lower()
    if e in ("jpeg", "jpg", "png", "gif", "webp", "bmp"):
        return "jpg" if e == "jpeg" else e
    return ""


def img_pass_rule(item):
    """格式/最小尺寸筛选；宽高为 0 表示尺寸未知，规则无法判断，直接跳过。"""
    fmt = img_setting("img_fmt", "全部")
    ext = _ext_of(item)
    if fmt != "全部" and ext and ext != fmt:
        return False
    try:
        w = int(item.get("w", 0) or 0)
        h = int(item.get("h", 0) or 0)
    except Exception:
        w = h = 0
    if w <= 0 or h <= 0:
        return False
    try:
        if w < img_setting("img_min_w", 0) or h < img_setting("img_min_h", 0):
            return False
    except Exception:
        pass
    return True


def _safe_filename(url, idx):
    name = os.path.basename(urlparse(url).path) or ("image_%03d" % idx)
    name = os.path.splitext(name)[0][:40]
    for ch in ('\\', '/', ':', '*', '?', '"', '<', '>', '|'):
        name = name.replace(ch, "_")
    return name or ("image_%03d" % idx)


def download_images_worker(items, referer):
    """后台线程批量下载，按规则+体积过滤，事件推给 UI 泵。"""
    global DL_ACTIVE
    try:
        savedir = img_setting("img_dir", "")
        if not savedir or not os.path.isdir(savedir):
            DL_EVENTS.append(("error", "保存目录无效，请重新设置"))
            return
        minkb = img_setting("img_min_kb", 0)
        ok = skipped = failed = 0
        total = len(items)
        for i, it in enumerate(items):
            if DL_CANCEL:
                break
            url = it.get("u", "")
            try:
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ImageDownloader/1.0",
                    "Referer": referer or "",
                })
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                if len(data) < minkb * 1024:
                    skipped += 1
                    DL_EVENTS.append(("progress", i + 1, total, "跳过(过小)", ""))
                    continue
                ext = _ext_of(it) or "jpg"
                fname = "%s_%03d.%s" % (_safe_filename(url, i + 1), i + 1, ext)
                path = os.path.join(savedir, fname)
                n = 1
                while os.path.exists(path):
                    path = os.path.join(savedir, "%s_%03d_%d.%s" % (_safe_filename(url, i + 1), i + 1, n, ext))
                    n += 1
                with open(path, "wb") as f:
                    f.write(data)
                ok += 1
                DL_EVENTS.append(("progress", i + 1, total, "已保存", os.path.basename(path)))
            except Exception as e:
                failed += 1
                dlog("img dl fail %s %s" % (url[:60], repr(e)))
                DL_EVENTS.append(("progress", i + 1, total, "失败", url[:60]))
        DL_EVENTS.append(("done", ok, skipped, failed, savedir, DL_CANCEL))
    finally:
        DL_ACTIVE = False


def wake_pump():
    try:
        if UI_PUMP is not None and not UI_PUMP.Enabled:
            UI_PUMP.Start()
    except Exception as e:
        dlog("wake pump err " + repr(e))


def add_grid_row(*values):
    try:
        if GRID is None:
            return
        GRID.Rows.Add(*[str(v) for v in values])
        GRID.FirstDisplayedScrollingRowIndex = GRID.RowCount - 1
    except Exception:
        pass


def set_status(text):
    try:
        if STATUS is not None:
            STATUS.Text = text
    except Exception:
        pass
    dlog("status " + str(text)[:100])


def drain_events(sender=None, args=None):
    """按需 UI 泵：消费下载事件，队列空且无任务时自动停。"""
    while DL_EVENTS:
        ev = DL_EVENTS.pop(0)
        if ev[0] == "progress":
            _, i, total, state, name = ev
            add_grid_row(i, state, name)
            set_status("下载 %d/%d  %s" % (i, total, state))
        elif ev[0] == "error":
            set_status(ev[1])
            MessageBox.Show(ev[1], APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Warning)
        elif ev[0] == "done":
            _, ok, skipped, failed, savedir, cancelled = ev
            set_status("完成：成功 %d，跳过 %d，失败 %d%s" %
                       (ok, skipped, failed, "（已停止）" if cancelled else ""))
            if BTN_START is not None:
                BTN_START.Enabled = True
            if BTN_STOP is not None:
                BTN_STOP.Enabled = False
            if "--exitwhendone" in sys.argv:
                dlog("AUTOTEST done ok=%d skipped=%d failed=%d" % (ok, skipped, failed))
                os._exit(0)
            res = MessageBox.Show(
                "下载完成！\n\n成功：%d 张\n跳过：%d 张\n失败：%d 张\n\n保存目录：%s\n\n现在打开这个文件夹？" %
                (ok, skipped, failed, savedir),
                APP_TITLE, MessageBoxButtons.YesNo, MessageBoxIcon.Information)
            if res == DialogResult.Yes:
                open_folder(savedir)
    try:
        if not DL_ACTIVE and not DL_EVENTS:
            UI_PUMP.Stop()
    except Exception:
        pass


def start_download(items, referer):
    global DL_ACTIVE, DL_CANCEL
    if not items:
        set_status("没有符合规则的图片")
        return
    DL_ACTIVE = True
    DL_CANCEL = False
    wake_pump()
    threading.Thread(target=download_images_worker, args=(list(items), referer), daemon=True).start()
    set_status("开始下载 %d 张图片到 %s" % (len(items), img_setting("img_dir", "未设置")))


def on_scan_result(images, err=""):
    global SCAN_BUSY
    SCAN_BUSY = False
    images = images or []
    dlog("scan result count=%d err=%s" % (len(images), err[:60]))
    if err:
        set_status("扫描出错：" + err[:40])
        if BTN_START is not None:
            BTN_START.Enabled = True
        return
    picked = [x for x in images if img_pass_rule(x)]
    set_status("扫描到 %d 张，符合规则 %d 张" % (len(images), len(picked)))
    if not picked:
        MessageBox.Show("扫描到 %d 张图片，但没有符合当前规则的。\n当前规则：%s\n\n"
                        "尺寸未知（0×0）的图片不会被自动下载。" %
                        (len(images), img_rules_summary()),
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        if BTN_START is not None:
            BTN_START.Enabled = True
        return
    add_grid_row("—", "符合规则", "%d 张，开始下载" % len(picked))
    start_download(picked, CURRENT_URL)


def on_web_message(sender, args):
    try:
        msg = json.loads(str(args.WebMessageAsJson))
        if msg.get("action") == "img_scan_result":
            on_scan_result(msg.get("images", []), msg.get("err", ""))
    except Exception as e:
        dlog("webmessage err " + repr(e))


def on_core_init(sender, args):
    global PENDING_URL
    try:
        if not args.IsSuccess:
            set_status("内核初始化失败")
            dlog("core init FAILED %s" % args.InitializationException)
            return
        core = WVB.CoreWebView2
        core.Settings.EnableJavaScript = True
        core.WebMessageReceived += on_web_message
        dlog("core init ok")
        if PENDING_URL:
            u = PENDING_URL
            PENDING_URL = ""
            core.Navigate(u)
    except Exception as e:
        dlog("core init hook err " + repr(e))


def on_nav_done(sender, args):
    global NAV_ARMED
    try:
        if not NAV_ARMED:
            return
        NAV_ARMED = False
        if not SCAN_BUSY:
            return
        set_status("网页已载入，正在自动扫描整页图片…")
        WVB.CoreWebView2.ExecuteScriptAsync(IMG_SCAN_JS)
        dlog("scan injected url=%s" % CURRENT_URL[:100])
    except Exception as e:
        dlog("nav done err " + repr(e))


def commit_settings(sender=None, args=None):
    """任一设置控件变化即写回配置文件。"""
    try:
        SETTINGS["img_fmt"] = str(cb_fmt.SelectedItem) if cb_fmt.SelectedItem else "全部"
        SETTINGS["img_min_w"] = dec_int(nu_w.Value)
        SETTINGS["img_min_h"] = dec_int(nu_h.Value)
        SETTINGS["img_min_kb"] = dec_int(nu_kb.Value)
        SETTINGS["img_dir"] = tb_dir.Text
        save_json(SETTINGS_FILE, SETTINGS)
        dlog("settings saved " + img_rules_summary())
    except Exception as e:
        dlog("commit settings err " + repr(e))


def browse_dir(sender=None, args=None):
    dlg = FolderBrowserDialog()
    dlg.Description = "选择图片保存目录"
    dlg.SelectedPath = tb_dir.Text if os.path.isdir(tb_dir.Text) else _real_desktop()
    if dlg.ShowDialog() == DialogResult.OK:
        tb_dir.Text = dlg.SelectedPath
        commit_settings()
    dlg.Dispose()


def start_click(sender=None, args=None):
    global SCAN_BUSY, NAV_ARMED, CURRENT_URL, PENDING_URL
    url = normalize_url(URL_BOX.Text)
    if not url:
        MessageBox.Show("请先粘贴一个网页地址。", APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    if SCAN_BUSY or DL_ACTIVE:
        MessageBox.Show("上一个任务还在进行中，请等它完成或点“停止”。",
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    savedir = img_setting("img_dir", "")
    if not savedir or not os.path.isdir(savedir):
        MessageBox.Show("保存目录无效，请先在下面选一个文件夹。",
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Warning)
        return
    CURRENT_URL = url
    SCAN_BUSY = True
    NAV_ARMED = True
    BTN_START.Enabled = False
    BTN_STOP.Enabled = True
    GRID.Rows.Clear()
    set_status("正在打开网页…")
    dlog("START url=%s" % url[:120])
    try:
        core = WVB.CoreWebView2
        if core is None:
            # 内核还没就绪：记下来，等初始化完成回调里再导航，避免重复 Ensure 报错
            PENDING_URL = url
            dlog("core not ready, nav pending")
        else:
            core.Navigate(url)
    except Exception as e:
        SCAN_BUSY = False
        NAV_ARMED = False
        BTN_START.Enabled = True
        set_status("打开网页失败：" + str(e)[:60])
        dlog("start err " + repr(e))


def stop_click(sender=None, args=None):
    global SCAN_BUSY, DL_CANCEL, NAV_ARMED
    DL_CANCEL = True
    if SCAN_BUSY:
        SCAN_BUSY = False
        NAV_ARMED = False
        try:
            if WVB and WVB.CoreWebView2:
                WVB.CoreWebView2.Navigate("about:blank")
        except Exception:
            pass
    set_status("已发出停止指令…")


def init_defaults():
    """首次运行设定默认目录与规则（用户已设置过不覆盖）。"""
    ensure_dir()
    global SETTINGS
    SETTINGS = load_json(SETTINGS_FILE, {})
    if SETTINGS.get("img_dir"):
        return
    out_root = r"I:\workbuddy工作文件夹\02-桌面交付产出"
    default_dir = os.path.join(out_root, "网页图片")
    if not os.path.isdir(out_root):
        default_dir = os.path.join(_real_desktop(), "网页图片")
    os.makedirs(default_dir, exist_ok=True)
    SETTINGS["img_dir"] = default_dir
    SETTINGS.setdefault("img_fmt", "全部")
    SETTINGS.setdefault("img_min_w", 0)
    SETTINGS.setdefault("img_min_h", 0)
    SETTINGS.setdefault("img_min_kb", 0)
    save_json(SETTINGS_FILE, SETTINGS)
    dlog("defaults set dir=" + default_dir)


cb_fmt = None
nu_w = nu_h = nu_kb = None
tb_dir = None


def build_ui(form):
    global UI_PUMP, WVB, GRID, STATUS, URL_BOX, BTN_START, BTN_STOP
    global cb_fmt, nu_w, nu_h, nu_kb, tb_dir

    form.Text = "%s v%s" % (APP_TITLE, VERSION)
    form.Size = Size(880, 680)
    form.StartPosition = FormStartPosition.CenterScreen
    form.MinimumSize = Size(760, 560)

    head = Label()
    head.Text = BANNER
    head.Location = Point(16, 12)
    head.Size = Size(840, 24)
    head.Font = Font("Microsoft YaHei", 10)
    form.Controls.Add(head)

    # ---- 网址区 ----
    lb_url = Label(); lb_url.Text = "网页地址："; lb_url.Location = Point(16, 48); lb_url.Size = Size(76, 24)
    URL_BOX = TextBox(); URL_BOX.Location = Point(92, 45); URL_BOX.Size = Size(600, 28)
    URL_BOX.Font = Font("Microsoft YaHei", 10)
    BTN_START = Button(); BTN_START.Text = "开始下载"; BTN_START.Location = Point(704, 43)
    BTN_START.Size = Size(76, 32); BTN_START.Click += start_click
    BTN_STOP = Button(); BTN_STOP.Text = "停止"; BTN_STOP.Location = Point(788, 43)
    BTN_STOP.Size = Size(60, 32); BTN_STOP.Enabled = False; BTN_STOP.Click += stop_click
    for c in (lb_url, URL_BOX, BTN_START, BTN_STOP):
        form.Controls.Add(c)

    # ---- 设置区 ----
    box = Panel(); box.Location = Point(16, 88); box.Size = Size(832, 92)
    form.Controls.Add(box)
    lb_rule = Label(); lb_rule.Text = "下载条件："; lb_rule.Location = Point(8, 10); lb_rule.Size = Size(76, 22)
    box.Controls.Add(lb_rule)

    cb_fmt = ComboBox(); cb_fmt.Location = Point(84, 6); cb_fmt.Size = Size(90, 26)
    cb_fmt.DropDownStyle = ComboBoxStyle.DropDownList
    for f in IMG_FORMATS:
        cb_fmt.Items.Add(f)
    fmt = img_setting("img_fmt", "全部")
    cb_fmt.SelectedItem = fmt if fmt in IMG_FORMATS else "全部"
    cb_fmt.SelectedIndexChanged += commit_settings
    box.Controls.Add(cb_fmt)

    def mk_num(x, label, key):
        lb = Label(); lb.Text = label; lb.Location = Point(x, 10); lb.Size = Size(66, 22)
        nu = NumericUpDown(); nu.Location = Point(x + 62, 6); nu.Size = Size(72, 26)
        nu.Minimum = SysDecimal(0); nu.Maximum = SysDecimal(100000)
        nu.Value = SysDecimal(max(0, min(100000, dec_int(img_setting(key, 0)))))
        nu.ValueChanged += commit_settings
        box.Controls.Add(lb); box.Controls.Add(nu)
        return nu

    nu_w = mk_num(186, "最小宽", "img_min_w")
    nu_h = mk_num(330, "最小高", "img_min_h")
    nu_kb = mk_num(474, "最小KB", "img_min_kb")

    lb_dir = Label(); lb_dir.Text = "保存目录："; lb_dir.Location = Point(8, 52); lb_dir.Size = Size(76, 22)
    tb_dir = TextBox(); tb_dir.Location = Point(84, 49); tb_dir.Size = Size(650, 26)
    tb_dir.ReadOnly = True; tb_dir.Text = img_setting("img_dir", "")
    bn_dir = Button(); bn_dir.Text = "浏览…"; bn_dir.Location = Point(744, 47); bn_dir.Size = Size(76, 30)
    bn_dir.Click += browse_dir
    for c in (lb_dir, tb_dir, bn_dir):
        box.Controls.Add(c)

    # ---- 进度列表 ----
    lb_log = Label(); lb_log.Text = "下载进度："; lb_log.Location = Point(16, 188); lb_log.Size = Size(120, 22)
    form.Controls.Add(lb_log)
    GRID = DataGridView()
    GRID.Location = Point(16, 212)
    GRID.Size = Size(832, 380)
    GRID.RowHeadersVisible = False
    GRID.AllowUserToAddRows = False
    GRID.AllowUserToDeleteRows = False
    GRID.ReadOnly = True
    GRID.Font = Font("Microsoft YaHei", 9)
    col1 = DataGridViewTextBoxColumn(); col1.HeaderText = "序号"; col1.Width = 60
    col2 = DataGridViewTextBoxColumn(); col2.HeaderText = "状态"; col2.Width = 110
    col3 = DataGridViewTextBoxColumn(); col3.HeaderText = "文件名 / 说明"; col3.Width = 650
    for c in (col1, col2, col3):
        GRID.Columns.Add(c)
    form.Controls.Add(GRID)

    STATUS = Label(); STATUS.Text = "就绪。粘贴网页地址后点“开始下载”。"
    STATUS.Location = Point(16, 606); STATUS.Size = Size(832, 24)
    form.Controls.Add(STATUS)

    # 隐藏的 WebView2：只用来加载页面、执行扫描脚本，不显示网页
    hidden = Panel()
    hidden.Size = Size(1024, 768)
    hidden.Location = Point(-4000, -4000)
    hidden.Visible = False
    form.Controls.Add(hidden)
    WVB = WebView2()
    WVB.Dock = DockStyle.Fill
    hidden.Controls.Add(WVB)
    WVB.CoreWebView2InitializationCompleted += on_core_init
    WVB.NavigationCompleted += on_nav_done
    WVB.EnsureCoreWebView2Async(None)

    # 按需 UI 泵：只在有下载事件时运行
    UI_PUMP = WinFormsTimer()
    UI_PUMP.Interval = 150
    UI_PUMP.Tick += drain_events
    # 此处不调用 Start()


def self_check():
    checks = []

    def ck(name, cond, extra=""):
        checks.append((name, "OK" if cond else "FAIL", extra))

    ck("软件名", APP_TITLE == "网页图片下载器")
    ck("作者声明", "散步的哈士奇" in BANNER and "最简单的需求" in BANNER)
    ck("版本号", VERSION == "1.0")
    ck("WebView2程序集", os.path.exists(_dll("Microsoft.Web.WebView2.Core.dll")), _dll("Microsoft.Web.WebView2.Core.dll"))
    ck("网址规范化", normalize_url("www.gov.cn").startswith("https://"))
    ck("本地地址保留", normalize_url("http://127.0.0.1:8000/a.html").startswith("http://127.0.0.1"))
    ck("扫描脚本", "img_scan_result" in IMG_SCAN_JS and "window.scrollTo" in IMG_SCAN_JS)
    ck("尺寸补测", "function fillSizes" in IMG_SCAN_JS and "new Image()" in IMG_SCAN_JS)
    old = {k: SETTINGS.get(k) for k in ("img_fmt", "img_min_w", "img_min_h")}
    SETTINGS.update(img_fmt="全部", img_min_w=0, img_min_h=0)
    try:
        ck("0x0不自动下载", not img_pass_rule({"u": "x", "w": 0, "h": 0, "e": "jpg"}) and
                            img_pass_rule({"u": "y", "w": 800, "h": 600, "e": "jpg"}))
        SETTINGS["img_fmt"] = "png"
        ck("格式筛选", not img_pass_rule({"u": "j", "w": 800, "h": 600, "e": "jpg"}) and
                       img_pass_rule({"u": "p", "w": 800, "h": 600, "e": "png"}))
    finally:
        for k, v in old.items():
            if v is None:
                SETTINGS.pop(k, None)
            else:
                SETTINGS[k] = v
    # 源码级检查只在源码环境做；打包后 __file__ 不是 .py，跳过即可
    try:
        with open(__file__, encoding="utf-8") as f:
            src = f.read()
        ck("隐藏WebView2", "hidden.Visible = False" in src)
        ck("按需UI泵(不常驻)", "UI_PUMP.Stop()" in src)
    except Exception:
        pass
    fail = [c for c in checks if c[1] == "FAIL"]
    for n, s, e in checks:
        print("[%s] %s %s" % (s, n, e))
        dlog("SELFCHECK %s %s %s" % (s, n, e))
    print("TOTAL %d FAIL %d" % (len(checks), len(fail)))
    return 0 if not fail else 1


def smoke_thread():
    form = Form()
    build_ui(form)
    form.Show()
    dlog("SMOKE form shown")
    threading.Thread(target=lambda: (time.sleep(6), os._exit(0)), daemon=True).start()
    Application.Run(form)


def app_thread():
    """正常启动。--url= 仅用于自动化测试，必须由 UI 线程定时器触发。"""
    global AUTO_TIMER
    form = Form()
    build_ui(form)
    autourl = ""
    for arg in sys.argv[1:]:
        if arg.startswith("--url="):
            autourl = arg.split("=", 1)[1]
    if autourl:
        URL_BOX.Text = autourl
        AUTO_TIMER = WinFormsTimer()
        AUTO_TIMER.Interval = 1500
        def _go(sender=None, args=None):
            AUTO_TIMER.Stop()
            start_click()
        AUTO_TIMER.Tick += _go
        AUTO_TIMER.Start()
    Application.Run(form)


def main():
    try:
        ctypes.windll.ole32.CoInitializeEx(None, 0x2)  # STA
    except Exception:
        pass
    init_defaults()
    dlog("=" * 40)
    dlog("网页图片下载器 v%s 启动" % VERSION)
    if "--selfcheck" in sys.argv:
        sys.exit(self_check())
    if "--smoke" in sys.argv:
        smoke_thread()
        sys.exit(0)
    app_thread()


if __name__ == "__main__":
    main()
