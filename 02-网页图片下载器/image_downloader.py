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
from urllib.parse import quote, urlparse, parse_qs
import re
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
    CheckBox, PictureBox, PictureBoxSizeMode, BorderStyle,
)
from System import Decimal as SysDecimal
from System.Drawing import Size, Point, Color, Font, Image as SysImage
from Microsoft.Web.WebView2.WinForms import WebView2

# ---------------- 常量 ----------------
AUTHOR = "散步的哈士奇"
BANNER = "作者：散步的哈士奇，只为你最简单的需求而做！"
APP_TITLE = "网页图片下载器"
VERSION = "1.2"

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", tempfile.gettempdir()), "ImageDownloader")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
PIXIV_COOKIE_FILE = os.path.join(CONFIG_DIR, "pixiv_cookie.json")
LOG_FILE = r"F:\Users\Administrator\Desktop\网页图片下载器-日志.txt"
IMG_FORMATS = ["全部", "jpg", "jpeg", "png", "gif", "webp", "bmp"]
PIXIV_HOME = "https://www.pixiv.net/"
PIXIV_LOGIN_URL = "https://www.pixiv.net/login.php"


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


# ---------------- Pixiv 模式：登录 cookie / 链接解析 / 接口 ----------------
# 说明：完全自研实现，不复制 Powerful Pixiv Downloader 的任何源码（其为 GPL-3.0）。
# 思路：让用户在可见的 WebView2 里登录一次，取回 cookie 存本地；之后用隐藏 WebView2
# 在 pixiv.net 域内 fetch 官方 ajax 接口，解析出原图 URL，交给现有下载内核。

PIXIV_COOKIE = ""       # 形如 "PHPSESSID=xxx; ..."
PIXIV_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def load_pixiv_cookie():
    global PIXIV_COOKIE
    data = load_json(PIXIV_COOKIE_FILE, {})
    PIXIV_COOKIE = data.get("cookie", "")
    return PIXIV_COOKIE


def save_pixiv_cookie(cookie):
    global PIXIV_COOKIE
    PIXIV_COOKIE = cookie or ""
    save_json(PIXIV_COOKIE_FILE, {"cookie": PIXIV_COOKIE})
    dlog("pixiv cookie saved len=%d" % len(PIXIV_COOKIE))


def pixiv_cookie_headers(extra=None):
    h = {"User-Agent": PIXIV_UA, "Referer": PIXIV_HOME}
    if PIXIV_COOKIE:
        h["Cookie"] = PIXIV_COOKIE
    if extra:
        h.update(extra)
    return h


def pixiv_parse_link(url):
    """把用户粘贴的链接解析成任务 dict。
    返回 {kind, id, arg} 或 None。
      kind: illust(单作品) / user(画师全部) / bookmarks(我的收藏) / ranking(排行榜) / search(搜索)
    """
    url = (url or "").strip()
    if not url:
        return None
    m = re.search(r"pixiv\.net/(?:i|artworks)/(\d+)", url)
    if m:
        return {"kind": "illust", "id": m.group(1), "arg": ""}
    m = re.search(r"pixiv\.net/(?:users/|member\.php\?id=)(\d+)", url)
    if m:
        return {"kind": "user", "id": m.group(1), "arg": ""}
    if "bookmark" in url.lower():
        return {"kind": "bookmarks", "id": "", "arg": ""}
    if "ranking" in url.lower():
        q = parse_qs(urlparse(url).query)
        mode = (q.get("mode") or ["daily"])[0]
        return {"kind": "ranking", "id": "", "arg": mode}
    if "search.php" in url.lower() or "/search/" in url.lower():
        q = parse_qs(urlparse(url).query)
        word = (q.get("word") or q.get("q") or [""])[0]
        if not word:
            m = re.search(r"/search/(?:artworks|illustrations)/([^?/]+)", url)
            if m:
                word = m.group(1)
        return {"kind": "search", "id": "", "arg": word}
    # 纯数字当作作品 id
    if url.isdigit():
        return {"kind": "illust", "id": url, "arg": ""}
    return None


def pixiv_task_desc(task):
    names = {"illust": "单个作品", "user": "画师全部作品", "bookmarks": "我的收藏",
             "ranking": "排行榜", "search": "搜索"}
    return "%s%s" % (names.get(task.get("kind"), "Pixiv"),
                     ("：" + str(task.get("arg"))) if task.get("arg") else "")


# 注入到 pixiv.net 页面：fetch 官方 ajax 接口，把原图 URL 列表 postMessage 回传。
# 全部字符串用 unicode 转义，避免中文在脚本注入时的编码问题。
PIXIV_FETCH_JS = r"""
(function(){
  var TASK = __TASK__;
  var MAX = __MAX__;
  function post(images, err){
    if(window.chrome&&window.chrome.webview)
      window.chrome.webview.postMessage({action:'pixiv_result', images:images, err:err||''});
  }
  function getJSON(u){
    return fetch(u, {credentials:'include', headers:{'accept':'application/json'}})
      .then(function(r){ return r.json(); });
  }
  function extOf(u){
    var base=(u||'').split('?')[0].split('#')[0];
    var mm=base.match(/\.([a-zA-Z0-9]+)$/);
    return mm?mm[1].toLowerCase():'jpg';
  }
  function add(out, seen, u, w, h){
    u=String(u||'');
    if(!u || u.indexOf('data:')===0 || seen[u]) return;
    seen[u]=1;
    out.push({u:u, w:w||0, h:h||0, e:extOf(u)});
  }
  // 取一个作品：详情拿宽高/类型，pages 拿每页原图
  function getIllust(id, out, seen){
    return getJSON('/ajax/illust/'+id).then(function(j){
      if(!j || j.error || !j.body) return;
      var b=j.body;
      if(b.illustType===2) return; // ugoira 动图是 zip，跳过
      var w=b.width||0, h=b.height||0;
      return getJSON('/ajax/illust/'+id+'/pages').then(function(pj){
        if(pj && !pj.error && pj.body && pj.body.length){
          for(var i=0;i<pj.body.length;i++){
            var urls=pj.body[i].urls||{};
            add(out, seen, urls.original, w, h);
          }
        } else if(b.urls && b.urls.original){
          add(out, seen, b.urls.original, w, h);
        }
      });
    }).catch(function(){});
  }
  function chainIds(ids, out, seen, idx){
    idx = idx||0;
    if(idx>=ids.length || out.length>=MAX*6) return Promise.resolve();
    return getIllust(ids[idx], out, seen).then(function(){
      return new Promise(function(r){ setTimeout(r, 60); });
    }).then(function(){ return chainIds(ids, out, seen, idx+1); });
  }
  var out=[], seen={};
  function run(){
    var kind=TASK.kind;
    if(kind==='illust'){
      return getIllust(TASK.id, out, seen);
    }
    if(kind==='user'){
      return getJSON('/ajax/user/'+TASK.id+'/profile/all').then(function(j){
        if(!j || j.error || !j.body) return;
        var ill=j.body.illusts||{}, mg=j.body.manga||{};
        var ids=Object.keys(ill).concat(Object.keys(mg));
        ids=ids.slice(0, MAX);
        return chainIds(ids, out, seen, 0);
      });
    }
    if(kind==='bookmarks'){
      return getJSON('/ajax/user/'+TASK.id+'/illusts/bookmarks?tag=&offset=0&limit=100&rest=show&lang=zh')
        .then(function(j){
          if(!j || j.error || !j.body || !j.body.works) return;
          var ids=j.body.works.map(function(x){ return x.id; }).slice(0, MAX);
          return chainIds(ids, out, seen, 0);
        });
    }
    if(kind==='ranking'){
      return getJSON('/ajax/top/illust?mode='+encodeURIComponent(TASK.arg||'daily'))
        .then(function(j){
          if(!j || j.error || !j.body || !j.body.illusts) return;
          var ids=j.body.illusts.map(function(x){ return String(x.id); }).slice(0, MAX);
          return chainIds(ids, out, seen, 0);
        });
    }
    if(kind==='search'){
      var w=TASK.arg||'';
      return getJSON('/ajax/search/artworks/'+encodeURIComponent(w)+'?word='+encodeURIComponent(w)+'&mode=all')
        .then(function(j){
          if(!j || j.error || !j.body || !j.body.illustManga || !j.body.illustManga.data) return;
          var ids=j.body.illustManga.data.map(function(x){ return String(x.id); }).slice(0, MAX);
          return chainIds(ids, out, seen, 0);
        });
    }
    return Promise.resolve();
  }
  run().then(function(){ post(out, ''); })
       .catch(function(e){ post([], String(e&&e.message||e)); });
})();
"""


def pixiv_build_js(task):
    """把任务 dict 与上限注入脚本模板。"""
    js = PIXIV_FETCH_JS.replace("__TASK__", json.dumps(task, ensure_ascii=False))
    js = js.replace("__MAX__", str(int(PIXIV_MAX_WORKS)))
    return js


def pixiv_start(url):
    """Pixiv 模式入口：解析链接 -> 导航到 pixiv.net -> 注入 fetch 脚本。"""
    global PIXIV_TASK, PIXIV_NAV_ARMED, SCAN_BUSY, CURRENT_URL
    task = pixiv_parse_link(url)
    if task is None:
        MessageBox.Show("没能识别这个 Pixiv 链接。\n\n支持：\n"
                        "· 单个作品：pixiv.net/artworks/数字\n"
                        "· 画师全部：pixiv.net/users/数字\n"
                        "· 我的收藏 / 排行榜 / 搜索页\n"
                        "· 直接粘贴纯数字作品ID",
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    PIXIV_TASK = task
    CURRENT_URL = url
    if not PIXIV_COOKIE:
        MessageBox.Show("还没登录 Pixiv。\n\n请先点右上角的“登录Pixiv”，"
                        "在打开的窗口里登录一次，回到本窗口点“登录完成”。",
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    SCAN_BUSY = True
    PIXIV_NAV_ARMED = True
    set_status("Pixiv %s：正在打开页面…" % pixiv_task_desc(task))
    try:
        core = WVB.CoreWebView2
        if core is None:
            PENDING_URL = PIXIV_HOME
            dlog("pixiv core not ready, nav pending")
        else:
            core.Navigate(PIXIV_HOME)
    except Exception as e:
        SCAN_BUSY = False
        PIXIV_NAV_ARMED = False
        set_status("打开 Pixiv 失败：" + str(e)[:60])
        dlog("pixiv start err " + repr(e))


def pixiv_on_result(images, err=""):
    global SCAN_BUSY, PIXIV_NAV_ARMED
    PIXIV_NAV_ARMED = False
    images = images or []
    dlog("pixiv result count=%d err=%s" % (len(images), err[:80]))
    if err and not images:
        SCAN_BUSY = False
        set_status("Pixiv 抓取失败：" + err[:40])
        MessageBox.Show("Pixiv 抓取失败：%s\n\n若提示未登录，请重新登录；"
                        "若作品较多，可把“最多”调小再试。" % err[:120],
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Warning)
        if BTN_START is not None:
            BTN_START.Enabled = True
        if BTN_STOP is not None:
            BTN_STOP.Enabled = False
        return
    if not images:
        SCAN_BUSY = False
        set_status("Pixiv 没抓到符合条件的原图")
        MessageBox.Show("这次没抓到原图。\n\n可能原因：未登录/登录过期、链接类型不支持、"
                        "作品是动图、或本机访问 pixiv 不通。",
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        if BTN_START is not None:
            BTN_START.Enabled = True
        if BTN_STOP is not None:
            BTN_STOP.Enabled = False
        return
    # 用现有规则筛选 + 去重
    seen = set()
    picked = []
    for x in images:
        if not img_pass_rule(x):
            continue
        key = (x.get("u") or "").split("?")[0]
        if key in seen:
            continue
        seen.add(key)
        picked.append(x)
    set_status("Pixiv 抓到 %d 张原图，符合规则 %d 张" % (len(images), len(picked)))
    if not picked:
        SCAN_BUSY = False
        MessageBox.Show("抓到 %d 张，但没有符合当前下载条件的。\n当前规则：%s" %
                        (len(images), img_rules_summary()),
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        if BTN_START is not None:
            BTN_START.Enabled = True
        if BTN_STOP is not None:
            BTN_STOP.Enabled = False
        return
    add_grid_row("—", " Pixiv", "%s，%d 张" % (pixiv_task_desc(PIXIV_TASK or {}), len(picked)))
    start_download(picked, PIXIV_HOME)


def pixiv_login_click(sender=None, args=None):
    """打开可见 WebView2 登录窗口；登录后导出 cookie 存本地。"""
    global PIXIV_LOGIN_FORM, PIXIV_LOGIN_WVB
    try:
        if PIXIV_LOGIN_FORM is not None:
            PIXIV_LOGIN_FORM.BringToFront()
            return
        frm = Form()
        frm.Text = "登录 Pixiv（登录一次即可）"
        frm.Size = Size(1024, 720)
        frm.StartPosition = FormStartPosition.CenterScreen
        lab = Label()
        lab.Text = "请在这里登录 Pixiv，登录成功后点下面的“登录完成”。"
        lab.Location = Point(14, 10); lab.Size = Size(980, 24)
        lab.Font = Font("Microsoft YaHei", 10)
        frm.Controls.Add(lab)
        wv = WebView2()
        wv.Location = Point(14, 40); wv.Size = Size(980, 600)
        frm.Controls.Add(wv)
        btn = Button(); btn.Text = "登录完成，保存登录状态"
        btn.Location = Point(14, 650); btn.Size = Size(240, 34)
        btn.Click += lambda s, a: pixiv_login_done()
        frm.Controls.Add(btn)
        tip = Label(); tip.Text = "登录信息只保存在本机，不会上传。"
        tip.Location = Point(270, 658); tip.Size = Size(400, 24)
        frm.Controls.Add(tip)
        def _closed(s, a):
            global PIXIV_LOGIN_FORM, PIXIV_LOGIN_WVB
            PIXIV_LOGIN_FORM = None
            PIXIV_LOGIN_WVB = None
        frm.FormClosed += _closed
        PIXIV_LOGIN_FORM = frm
        PIXIV_LOGIN_WVB = wv
        try:
            wv.EnsureCoreWebView2Async(None)
        except Exception:
            pass
        # 等内核就绪后再导航（UI 定时器）
        nav = WinFormsTimer(); nav.Interval = 1200
        def _nav(s, a):
            nav.Stop()
            try:
                if wv.CoreWebView2 is not None:
                    wv.CoreWebView2.Navigate(PIXIV_LOGIN_URL)
            except Exception as e:
                dlog("pixiv login nav err " + repr(e))
        nav.Tick += _nav; nav.Start()
        frm.Show()
        dlog("pixiv login form shown")
    except Exception as e:
        dlog("pixiv login open err " + repr(e))
        MessageBox.Show("打不开登录窗口：" + str(e)[:80], APP_TITLE,
                        MessageBoxButtons.OK, MessageBoxIcon.Warning)


def pixiv_login_done():
    """从登录窗口导出 cookie，验证登录，保存后关闭窗口。"""
    global PIXIV_LOGIN_FORM, PIXIV_LOGIN_WVB
    try:
        wv = PIXIV_LOGIN_WVB
        if wv is None or wv.CoreWebView2 is None:
            MessageBox.Show("登录窗口还没准备好，请稍等几秒再点。", APP_TITLE,
                            MessageBoxButtons.OK, MessageBoxIcon.Information)
            return
        task = wv.CoreWebView2.CookieManager.GetCookiesAsync(PIXIV_HOME)
        # 放到 UI 泵里轮询，避免同步等待死锁
        PIXIV_COOKIE_PENDING.append((task,))
        set_status("正在读取 Pixiv 登录状态…")
        wake_pump()
    except Exception as e:
        dlog("pixiv login done err " + repr(e))
        MessageBox.Show("读取登录状态失败：" + str(e)[:80], APP_TITLE,
                        MessageBoxButtons.OK, MessageBoxIcon.Warning)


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
PIC_BOX = None
PIC_LABEL = None
ROW_FILES = []          # 进度行号 -> 已下载文件完整路径（点行回看预览）
SCAN_STAGE = "idle"     # idle / main / deep-page
DEEP_URLS = []          # 二级页面（作品入口）地址列表
DEEP_IMAGES = []        # 主页面 + 各二级页面扫到的图片汇总
DEEP_INDEX = 0
INJECT_TIMER = None     # 一次性注入定时器（UI 线程）
SCAN_WATCHDOG = None    # 扫描超时兜底（UI 线程）
MODE = "general"        # general=通用网页 / pixiv=Pixiv 专用模式
PIXIV_NAV_ARMED = False # Pixiv：已导航到 pixiv.net，等待注入 fetch
PIXIV_MAX_WORKS = 30    # Pixiv：单个链接最多展开多少个作品（每个作品再取全部页）
PIXIV_TASK = None       # Pixiv：当前解析出的任务 dict
PIXIV_LOGIN_FORM = None # Pixiv 登录窗口
PIXIV_LOGIN_WVB = None  # Pixiv 登录窗口里的 WebView2
PIXIV_LOGIN_CHECK = None
PIXIV_COOKIE_PENDING = []  # cookie 异步任务轮询队列
PIXIV_COOKIE_TICKS = [0]   # 轮询计数，超时兜底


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



# 注入网页：自动点击“查看全部 / View all / すべて表示”这类展开按钮
EXPAND_JS = r"""
(function(){
  // 中文/日文写成 Unicode 转义，避免脚本注入时的编码差异
  var words=['\u67e5\u770b\u5168\u90e8','\u663e\u793a\u5168\u90e8','\u5c55\u5f00\u5168\u90e8',
             '\u770b\u5168\u90e8','View all','Show all','See all',
             '\u3059\u3079\u3066\u8868\u793a','\u5168\u3066\u8868\u793a','Ver todos','Ver tudo'];
  var els=document.querySelectorAll('button,a,[role=button],span,div');
  var clicked=0, samples=[];
  for(var i=0;i<els.length && clicked<8;i++){
    try{
      var el=els[i];
      var t=(el.innerText||el.textContent||'').trim();
      if(!t || t.length>24) continue;
      if(samples.length<12) samples.push(t);
      var hit=false;
      for(var w=0;w<words.length;w++){ if(t.indexOf(words[w])>=0){ hit=true; break; } }
      if(!hit){
        var id=(el.id||'').toLowerCase(), cls=(el.className||'').toLowerCase();
        if(/view[-_ ]?all|show[-_ ]?all|see[-_ ]?all/.test(id+' '+cls)) hit=true;
      }
      if(hit){ el.click(); clicked++; }
    }catch(e){}
  }
  if(window.chrome&&window.chrome.webview)
    window.chrome.webview.postMessage({action:'expand_result',clicked:clicked,samples:samples});
})();
"""

# 注入网页：收集带缩略图的链接，作为二级页面（作品页）入口
LINK_SCAN_JS = r"""
(function(){
  var out=[], seen={};
  var origin=location.protocol+'//'+location.host;
  function add(u){
    u=String(u||'').trim();
    if(!u || u.charAt(0)==='#') return;
    if(/^(javascript|mailto|tel):/i.test(u)) return;
    try{ u=new URL(u, location.href).href; }catch(e){ return; }
    if(u.indexOf(origin)!==0) return;       // 只探测同源，避免跳到外站
    if(seen[u]) return;
    seen[u]=1;
    out.push(u);
  }
  var as=document.querySelectorAll('a[href]');
  for(var i=0;i<as.length;i++){
    var a=as[i];
    var im=a.querySelector('img');
    if(im){
      var w=im.naturalWidth||0, h=im.naturalHeight||0;
      var aw=parseInt(im.getAttribute('width')||'0',10)||0;
      var ah=parseInt(im.getAttribute('height')||'0',10)||0;
      if(w>=80 || h>=80 || aw>=80 || ah>=80) add(a.href);
    }
  }
  if(out.length<3){
    for(var j=0;j<as.length && out.length<60;j++){
      var p='';
      try{ p=new URL(as[j].href, location.href).pathname; }catch(e){}
      if(/(artworks|illustration|works|post|detail|item|photo|image|picture|\/links\/|\d{6,})/i.test(p)) add(as[j].href);
    }
  }
  if(window.chrome&&window.chrome.webview)
    window.chrome.webview.postMessage({action:'link_scan_result',links:out.slice(0,60)});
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
                if MODE == "pixiv":
                    headers = pixiv_cookie_headers()
                else:
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ImageDownloader/1.0",
                        "Referer": referer or "",
                    }
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                if len(data) < minkb * 1024:
                    skipped += 1
                    DL_EVENTS.append(("progress", i + 1, total, "跳过(过小)", "", ""))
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
                DL_EVENTS.append(("progress", i + 1, total, "已保存", os.path.basename(path), path))
                DL_EVENTS.append(("preview", path, os.path.basename(path)))
            except Exception as e:
                failed += 1
                dlog("img dl fail %s %s" % (url[:60], repr(e)))
                DL_EVENTS.append(("progress", i + 1, total, "失败", url[:60], ""))
        DL_EVENTS.append(("done", ok, skipped, failed, savedir, DL_CANCEL))
    finally:
        DL_ACTIVE = False


def wake_pump():
    try:
        if UI_PUMP is not None and not UI_PUMP.Enabled:
            UI_PUMP.Start()
    except Exception as e:
        dlog("wake pump err " + repr(e))


def poll_pixiv_cookie():
    """轮询 GetCookiesAsync 任务（.NET Task 不能同步等，避免 UI 死锁）。"""
    if not PIXIV_COOKIE_PENDING:
        return
    PIXIV_COOKIE_TICKS[0] += 1
    task = PIXIV_COOKIE_PENDING[0][0]
    try:
        if task.IsCompleted:
            PIXIV_COOKIE_PENDING.clear()
            coll = task.GetAwaiter().GetResult()
            pairs = []
            for c in coll:
                try:
                    pairs.append("%s=%s" % (c.Name, c.Value))
                except Exception:
                    pass
            cookie = "; ".join(pairs)
            save_pixiv_cookie(cookie)
            good = bool(PIXIV_COOKIE) and ("PHPSESSID=" in cookie)
            dlog("pixiv cookie exported pairs=%d good=%s" % (len(pairs), good))
            if PIXIV_LOGIN_FORM is not None:
                try:
                    PIXIV_LOGIN_FORM.Close()
                except Exception:
                    pass
            if good:
                if LB_PIXIV is not None:
                    LB_PIXIV.Text = "Pixiv：已登录"
                set_status("Pixiv 登录已保存，可以开始下载了。")
                MessageBox.Show("Pixiv 登录状态已保存。\n\n以后粘贴作品/画师链接直接点“开始下载”即可。",
                                APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
            else:
                MessageBox.Show("没读到有效的 Pixiv 登录信息（PHPSESSID）。\n\n"
                                "请确认已在窗口里登录成功，再点一次“登录完成”。",
                                APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Warning)
            return
    except Exception as e:
        PIXIV_COOKIE_PENDING.clear()
        dlog("pixiv cookie poll err " + repr(e))
        MessageBox.Show("读取 cookie 出错：" + str(e)[:80], APP_TITLE,
                        MessageBoxButtons.OK, MessageBoxIcon.Warning)
        return
    if PIXIV_COOKIE_TICKS[0] > 250:  # 约 37 秒兜底
        PIXIV_COOKIE_PENDING.clear()
        dlog("pixiv cookie poll timeout")
        MessageBox.Show("读取登录状态超时，请重试。", APP_TITLE,
                        MessageBoxButtons.OK, MessageBoxIcon.Warning)


def add_grid_row(no, state, name, path=""):
    global ROW_FILES
    try:
        if GRID is None:
            return
        GRID.Rows.Add(str(no), str(state), str(name))
        ROW_FILES.append(path or "")
        GRID.FirstDisplayedScrollingRowIndex = GRID.RowCount - 1
    except Exception:
        pass


def show_preview(path, name=""):
    """右侧预览：显示最新下载的图片（图片较大时用 Zoom 缩放）。"""
    try:
        if not path or not os.path.isfile(path):
            return
        img = SysImage.FromFile(path)
    except Exception as e:
        dlog("preview load fail " + repr(e))
        return
    try:
        old = PIC_BOX.Image if PIC_BOX is not None else None
        if PIC_BOX is not None:
            PIC_BOX.Image = img
        if PIC_LABEL is not None:
            PIC_LABEL.Text = name or os.path.basename(path)
        dlog("preview shown " + (name or os.path.basename(path)))
        if old is not None:
            old.Dispose()
    except Exception as e:
        dlog("preview set fail " + repr(e))


def on_grid_cell(sender=None, args=None):
    """点进度列表任意一行，回看那张已下载图片的预览。"""
    try:
        r = args.RowIndex
        if r < 0 or r >= len(ROW_FILES):
            return
        path = ROW_FILES[r]
        if path and os.path.isfile(path):
            show_preview(path, os.path.basename(path))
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
    if PIXIV_COOKIE_PENDING:
        poll_pixiv_cookie()
    while DL_EVENTS:
        ev = DL_EVENTS.pop(0)
        if ev[0] == "progress":
            _, i, total, state, name, path = ev
            add_grid_row(i, state, name, path)
            set_status("下载 %d/%d  %s" % (i, total, state))
        elif ev[0] == "preview":
            show_preview(ev[1], ev[2])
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
        if not DL_ACTIVE and not DL_EVENTS and not PIXIV_COOKIE_PENDING:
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


def finish_scan():
    """汇总主页面 + 各二级页面结果，按规则筛选后启动下载。"""
    global SCAN_BUSY, SCAN_STAGE
    stop_scan_watchdog()
    SCAN_BUSY = False
    SCAN_STAGE = "idle"
    images = list(DEEP_IMAGES)
    seen = set()
    picked = []
    for x in images:
        if not img_pass_rule(x):
            continue
        key = (x.get("u") or "").split("?")[0]
        if key in seen:
            continue
        seen.add(key)
        picked.append(x)
    set_status("共扫描 %d 张，符合规则 %d 张" % (len(images), len(picked)))
    if not picked:
        MessageBox.Show("共扫描到 %d 张图片，但没有符合当前规则的。\n当前规则：%s\n\n"
                        "尺寸未知（0×0）的图片不会被自动下载。" %
                        (len(images), img_rules_summary()),
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        if BTN_START is not None:
            BTN_START.Enabled = True
        if BTN_STOP is not None:
            BTN_STOP.Enabled = False
        return
    add_grid_row("—", "符合规则", "%d 张，开始下载" % len(picked))
    start_download(picked, CURRENT_URL)


def visit_deep_page(idx):
    """导航到第 idx 个二级页面（作品页）并准备抓图。"""
    global DEEP_INDEX, NAV_ARMED
    if idx >= len(DEEP_URLS):
        finish_scan()
        return
    DEEP_INDEX = idx
    NAV_ARMED = True
    set_status("二级页面 %d/%d：打开中…" % (idx + 1, len(DEEP_URLS)))
    try:
        WVB.CoreWebView2.Navigate(DEEP_URLS[idx])
    except Exception as e:
        dlog("deep nav err " + repr(e))
        finish_scan()


def on_scan_result(images, err=""):
    global SCAN_BUSY, DEEP_IMAGES, SCAN_STAGE
    stop_scan_watchdog()
    images = images or []
    dlog("scan result count=%d err=%s stage=%s" % (len(images), err[:60], SCAN_STAGE))
    if err:
        set_status("扫描出错：" + err[:40])
        if BTN_START is not None:
            BTN_START.Enabled = True
        if BTN_STOP is not None:
            BTN_STOP.Enabled = False
        return
    if SCAN_STAGE == "deep-page":
        DEEP_IMAGES.extend(images)
        set_status("二级页面 %d/%d 已抓到 %d 张，累计 %d 张" %
                   (DEEP_INDEX + 1, len(DEEP_URLS), len(images), len(DEEP_IMAGES)))
        visit_deep_page(DEEP_INDEX + 1)
        return
    # 主页面：结果先存起来，再看要不要探测二级页面
    DEEP_IMAGES[:] = list(images)
    if chk_deep is not None and chk_deep.Checked and DEEP_URLS:
        # 列表页的小图只是入口，不是要下载的目标图；探测模式下丢弃它们
        DEEP_IMAGES[:] = []
        SCAN_STAGE = "deep-page"
        set_status("主页面发现 %d 个作品入口，开始逐个探测（列表页缩略图不下载）…" % len(DEEP_URLS))
        visit_deep_page(0)
    else:
        finish_scan()


def on_web_message(sender, args):
    global DEEP_URLS
    try:
        msg = json.loads(str(args.WebMessageAsJson))
        action = msg.get("action")
        if action == "pixiv_result":
            pixiv_on_result(msg.get("images", []), msg.get("err", ""))
        elif action == "img_scan_result":
            on_scan_result(msg.get("images", []), msg.get("err", ""))
        elif action == "expand_result":
            dlog("expand clicked=%s samples=%s" % (msg.get("clicked", 0), str(msg.get("samples", []))[:200]))
        elif action == "link_scan_result":
            links = [x for x in (msg.get("links") or []) if isinstance(x, str)]
            DEEP_URLS[:] = links[:dec_int(nu_max.Value)] if nu_max is not None else links[:12]
            dlog("link scan result %d (kept %d)" % (len(links), len(DEEP_URLS)))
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


def inject_after(js_or_cb, ms=1500):
    """用一次性 UI 定时器延迟注入（给“查看全部”展开留时间）。可传脚本或回调。"""
    global INJECT_TIMER
    INJECT_TIMER = WinFormsTimer()
    INJECT_TIMER.Interval = ms
    def _go(sender=None, args=None):
        INJECT_TIMER.Stop()
        try:
            if callable(js_or_cb):
                js_or_cb()
            else:
                WVB.CoreWebView2.ExecuteScriptAsync(js_or_cb)
        except Exception as e:
            dlog("delayed inject err " + repr(e))
    INJECT_TIMER.Tick += _go
    INJECT_TIMER.Start()


def start_scan_watchdog():
    """扫描 45 秒还没回结果就兜底收尾，避免界面一直卡在“扫描中”。"""
    global SCAN_WATCHDOG
    stop_scan_watchdog()
    SCAN_WATCHDOG = WinFormsTimer()
    SCAN_WATCHDOG.Interval = 45000
    def _timeout(sender=None, args=None):
        stop_scan_watchdog()
        if SCAN_BUSY:
            dlog("scan watchdog timeout")
            set_status("扫描超时，已按现有结果收尾")
            finish_scan()
    SCAN_WATCHDOG.Tick += _timeout
    SCAN_WATCHDOG.Start()


def stop_scan_watchdog():
    global SCAN_WATCHDOG
    try:
        if SCAN_WATCHDOG is not None:
            SCAN_WATCHDOG.Stop()
            SCAN_WATCHDOG = None
    except Exception:
        pass


def on_nav_done(sender, args):
    global NAV_ARMED, PIXIV_NAV_ARMED
    try:
        # Pixiv 模式：导航到 pixiv.net 完成后注入 fetch 脚本
        if PIXIV_NAV_ARMED:
            PIXIV_NAV_ARMED = False
            if not SCAN_BUSY:
                return
            try:
                js = pixiv_build_js(PIXIV_TASK or {})
                WVB.CoreWebView2.ExecuteScriptAsync(js)
                set_status("Pixiv %s：正在读取原图列表…" % pixiv_task_desc(PIXIV_TASK or {}))
                dlog("pixiv fetch injected task=%s" % str(PIXIV_TASK))
            except Exception as e:
                dlog("pixiv inject err " + repr(e))
            return
        if not NAV_ARMED:
            return
        NAV_ARMED = False
        if not SCAN_BUSY:
            return
        core = WVB.CoreWebView2
        is_main = (SCAN_STAGE == "main")
        set_status("网页已载入，正在自动扫描整页图片…" if is_main else
                   "二级页面已载入，正在展开并抓图…")
        do_expand = (chk_expand is not None and chk_expand.Checked)
        if do_expand:
            core.ExecuteScriptAsync(EXPAND_JS)
        # 主页面还要抓链接，供二级探测使用；两个脚本分开注入，避免互相影响
        need_links = (is_main and chk_deep is not None and chk_deep.Checked)
        def _inject_all():
            try:
                core.ExecuteScriptAsync(IMG_SCAN_JS)
                if need_links:
                    core.ExecuteScriptAsync(LINK_SCAN_JS)
                start_scan_watchdog()
            except Exception as e:
                dlog("inject all err " + repr(e))
        if do_expand:
            inject_after(_inject_all, 1500)
        else:
            _inject_all()
        dlog("scan injected stage=%s expand=%s links=%s url=%s" %
             (SCAN_STAGE, do_expand, need_links, str(WVB.Source)[:100]))
    except Exception as e:
        dlog("nav done err " + repr(e))


def on_pixiv_mode_changed(sender=None, args=None):
    """切换模式：更新全局 MODE 与状态提示。"""
    global MODE
    MODE = "pixiv" if (chk_pixiv is not None and chk_pixiv.Checked) else "general"
    dlog("mode changed to " + MODE)
    if MODE == "pixiv":
        set_status("Pixiv 模式：粘画师主页/作品链接，点“开始下载”自动下原图。")
    else:
        set_status("通用模式：粘贴网页地址后点“开始下载”。")


def commit_settings(sender=None, args=None):
    """任一设置控件变化即写回配置文件。"""
    try:
        SETTINGS["img_fmt"] = str(cb_fmt.SelectedItem) if cb_fmt.SelectedItem else "全部"
        SETTINGS["img_min_w"] = dec_int(nu_w.Value)
        SETTINGS["img_min_h"] = dec_int(nu_h.Value)
        SETTINGS["img_min_kb"] = dec_int(nu_kb.Value)
        SETTINGS["img_dir"] = tb_dir.Text
        SETTINGS["expand_all"] = bool(chk_expand.Checked) if chk_expand is not None else True
        SETTINGS["deep_probe"] = bool(chk_deep.Checked) if chk_deep is not None else False
        SETTINGS["deep_max"] = dec_int(nu_max.Value) if nu_max is not None else 12
        SETTINGS["pixiv_mode"] = bool(chk_pixiv.Checked) if chk_pixiv is not None else False
        SETTINGS["pixiv_max"] = dec_int(nu_pixiv_max.Value) if nu_pixiv_max is not None else 30
        global PIXIV_MAX_WORKS
        PIXIV_MAX_WORKS = max(1, min(200, SETTINGS["pixiv_max"]))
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
    global SCAN_BUSY, NAV_ARMED, CURRENT_URL, PENDING_URL, SCAN_STAGE, DEEP_INDEX
    raw = (URL_BOX.Text or "").strip()
    url = raw if MODE == "pixiv" else normalize_url(raw)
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
    # Pixiv 专用模式：走独立的链接解析 + ajax 接口流程
    if MODE == "pixiv":
        pixiv_start(url)
        return

    CURRENT_URL = url
    SCAN_BUSY = True
    NAV_ARMED = True
    SCAN_STAGE = "main"
    DEEP_URLS[:] = []
    DEEP_IMAGES[:] = []
    DEEP_INDEX = 0
    ROW_FILES[:] = []
    BTN_START.Enabled = False
    BTN_STOP.Enabled = True
    GRID.Rows.Clear()
    if PIC_BOX is not None:
        PIC_BOX.Image = None
    if PIC_LABEL is not None:
        PIC_LABEL.Text = ""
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
    global SCAN_BUSY, DL_CANCEL, NAV_ARMED, SCAN_STAGE, PIXIV_NAV_ARMED
    DL_CANCEL = True
    PIXIV_NAV_ARMED = False
    if SCAN_BUSY:
        SCAN_BUSY = False
        NAV_ARMED = False
        SCAN_STAGE = "idle"
        if BTN_START is not None:
            BTN_START.Enabled = True
        if BTN_STOP is not None:
            BTN_STOP.Enabled = False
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
    SETTINGS.setdefault("expand_all", True)
    SETTINGS.setdefault("deep_probe", False)
    SETTINGS.setdefault("deep_max", 12)
    SETTINGS.setdefault("pixiv_mode", False)
    SETTINGS.setdefault("pixiv_max", 30)
    global PIXIV_MAX_WORKS, MODE
    PIXIV_MAX_WORKS = max(1, min(200, dec_int(SETTINGS["pixiv_max"])))
    MODE = "pixiv" if SETTINGS.get("pixiv_mode") else "general"
    load_pixiv_cookie()
    if SETTINGS.get("img_dir"):
        save_json(SETTINGS_FILE, SETTINGS)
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
nu_max = None
chk_expand = None
chk_deep = None
tb_dir = None
chk_pixiv = None
LB_PIXIV = None
nu_pixiv_max = None


def build_ui(form):
    global UI_PUMP, WVB, GRID, STATUS, URL_BOX, BTN_START, BTN_STOP
    global cb_fmt, nu_w, nu_h, nu_kb, nu_max, chk_expand, chk_deep, tb_dir
    global PIC_BOX, PIC_LABEL, chk_pixiv, LB_PIXIV, nu_pixiv_max

    form.Text = "%s v%s" % (APP_TITLE, VERSION)
    form.Size = Size(1100, 744)
    form.StartPosition = FormStartPosition.CenterScreen
    form.MinimumSize = Size(1000, 664)

    head = Label()
    head.Text = BANNER
    head.Location = Point(16, 12)
    head.Size = Size(1060, 24)
    head.Font = Font("Microsoft YaHei", 10)
    form.Controls.Add(head)

    # ---- 网址区 ----
    lb_url = Label(); lb_url.Text = "网页地址："; lb_url.Location = Point(16, 48); lb_url.Size = Size(76, 24)
    URL_BOX = TextBox(); URL_BOX.Location = Point(92, 45); URL_BOX.Size = Size(780, 28)
    URL_BOX.Font = Font("Microsoft YaHei", 10)
    BTN_START = Button(); BTN_START.Text = "开始下载"; BTN_START.Location = Point(880, 43)
    BTN_START.Size = Size(76, 32); BTN_START.Click += start_click
    BTN_STOP = Button(); BTN_STOP.Text = "停止"; BTN_STOP.Location = Point(964, 43)
    BTN_STOP.Size = Size(60, 32); BTN_STOP.Enabled = False; BTN_STOP.Click += stop_click
    for c in (lb_url, URL_BOX, BTN_START, BTN_STOP):
        form.Controls.Add(c)

    # ---- 设置区（标签与数字框不再重叠） ----
    box = Panel(); box.Location = Point(16, 88); box.Size = Size(1060, 148)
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

    def mk_num(x, label, key, label_w=48, num_w=64):
        lb = Label(); lb.Text = label; lb.Location = Point(x, 10); lb.Size = Size(label_w, 22)
        nu = NumericUpDown(); nu.Location = Point(x + label_w + 8, 6); nu.Size = Size(num_w, 26)
        nu.Minimum = SysDecimal(0); nu.Maximum = SysDecimal(100000)
        nu.Value = SysDecimal(max(0, min(100000, dec_int(img_setting(key, 0)))))
        nu.ValueChanged += commit_settings
        box.Controls.Add(lb); box.Controls.Add(nu)
        return nu

    nu_w = mk_num(190, "最小宽", "img_min_w")
    nu_h = mk_num(322, "最小高", "img_min_h")
    nu_kb = mk_num(454, "最小KB", "img_min_kb", 52)

    chk_expand = CheckBox(); chk_expand.Text = "展开“查看全部”"
    chk_expand.Location = Point(600, 8); chk_expand.Size = Size(150, 26)
    chk_expand.Checked = bool(img_setting("expand_all", True))
    chk_expand.CheckedChanged += commit_settings
    box.Controls.Add(chk_expand)

    chk_deep = CheckBox(); chk_deep.Text = "探测二级页面"
    chk_deep.Location = Point(760, 8); chk_deep.Size = Size(120, 26)
    chk_deep.Checked = bool(img_setting("deep_probe", False))
    chk_deep.CheckedChanged += commit_settings
    box.Controls.Add(chk_deep)

    lb_max = Label(); lb_max.Text = "最多"; lb_max.Location = Point(886, 10); lb_max.Size = Size(36, 22)
    nu_max = NumericUpDown(); nu_max.Location = Point(922, 6); nu_max.Size = Size(58, 26)
    nu_max.Minimum = SysDecimal(1); nu_max.Maximum = SysDecimal(100)
    nu_max.Value = SysDecimal(max(1, min(100, dec_int(img_setting("deep_max", 12)))))
    nu_max.ValueChanged += commit_settings
    for c in (lb_max, nu_max):
        box.Controls.Add(c)

    lb_dir = Label(); lb_dir.Text = "保存目录："; lb_dir.Location = Point(8, 62); lb_dir.Size = Size(76, 22)
    tb_dir = TextBox(); tb_dir.Location = Point(84, 59); tb_dir.Size = Size(890, 26)
    tb_dir.ReadOnly = True; tb_dir.Text = img_setting("img_dir", "")
    bn_dir = Button(); bn_dir.Text = "浏览…"; bn_dir.Location = Point(984, 57); bn_dir.Size = Size(76, 30)
    bn_dir.Click += browse_dir
    for c in (lb_dir, tb_dir, bn_dir):
        box.Controls.Add(c)

    # ---- Pixiv 模式行 ----
    chk_pixiv = CheckBox(); chk_pixiv.Text = "Pixiv 专用模式"
    chk_pixiv.Location = Point(8, 96); chk_pixiv.Size = Size(130, 26)
    chk_pixiv.Checked = bool(img_setting("pixiv_mode", False))
    chk_pixiv.CheckedChanged += on_pixiv_mode_changed
    box.Controls.Add(chk_pixiv)

    bn_login = Button(); bn_login.Text = "登录Pixiv"
    bn_login.Location = Point(146, 93); bn_login.Size = Size(110, 30)
    bn_login.Click += pixiv_login_click
    box.Controls.Add(bn_login)

    LB_PIXIV = Label()
    LB_PIXIV.Text = "Pixiv：已登录" if PIXIV_COOKIE else "Pixiv：未登录"
    LB_PIXIV.Location = Point(264, 99); LB_PIXIV.Size = Size(130, 24)
    box.Controls.Add(LB_PIXIV)

    lb_pmax = Label(); lb_pmax.Text = "最多作品"; lb_pmax.Location = Point(402, 99); lb_pmax.Size = Size(64, 24)
    nu_pixiv_max = NumericUpDown(); nu_pixiv_max.Location = Point(466, 95); nu_pixiv_max.Size = Size(60, 26)
    nu_pixiv_max.Minimum = SysDecimal(1); nu_pixiv_max.Maximum = SysDecimal(200)
    nu_pixiv_max.Value = SysDecimal(max(1, min(200, dec_int(img_setting("pixiv_max", 30)))))
    nu_pixiv_max.ValueChanged += commit_settings
    for c in (lb_pmax, nu_pixiv_max):
        box.Controls.Add(c)

    lb_phint = Label(); lb_phint.Text = "Pixiv：粘画师主页/作品/收藏/排行榜/搜索链接，自动下原图（动图跳过）"
    lb_phint.Location = Point(540, 99); lb_phint.Size = Size(512, 24)
    box.Controls.Add(lb_phint)

    # ---- 进度列表 ----
    lb_log = Label(); lb_log.Text = "下载进度："; lb_log.Location = Point(16, 244); lb_log.Size = Size(120, 22)
    form.Controls.Add(lb_log)
    GRID = DataGridView()
    GRID.Location = Point(16, 268)
    GRID.Size = Size(830, 400)
    GRID.RowHeadersVisible = False
    GRID.AllowUserToAddRows = False
    GRID.AllowUserToDeleteRows = False
    GRID.ReadOnly = True
    GRID.Font = Font("Microsoft YaHei", 9)
    GRID.CellClick += on_grid_cell
    col1 = DataGridViewTextBoxColumn(); col1.HeaderText = "序号"; col1.Width = 60
    col2 = DataGridViewTextBoxColumn(); col2.HeaderText = "状态"; col2.Width = 110
    col3 = DataGridViewTextBoxColumn(); col3.HeaderText = "文件名 / 说明"; col3.Width = 650
    for c in (col1, col2, col3):
        GRID.Columns.Add(c)
    form.Controls.Add(GRID)

    # ---- 右侧图片预览 ----
    prev = Panel(); prev.Location = Point(856, 268); prev.Size = Size(220, 400)
    prev.BorderStyle = BorderStyle.FixedSingle
    form.Controls.Add(prev)
    lb_prev = Label(); lb_prev.Text = "图片预览"; lb_prev.Location = Point(14, 10); lb_prev.Size = Size(190, 22)
    prev.Controls.Add(lb_prev)
    PIC_BOX = PictureBox(); PIC_BOX.Location = Point(20, 40); PIC_BOX.Size = Size(180, 180)
    PIC_BOX.SizeMode = PictureBoxSizeMode.Zoom
    PIC_BOX.BorderStyle = BorderStyle.FixedSingle
    prev.Controls.Add(PIC_BOX)
    PIC_LABEL = Label(); PIC_LABEL.Text = ""; PIC_LABEL.Location = Point(20, 232); PIC_LABEL.Size = Size(180, 60)
    prev.Controls.Add(PIC_LABEL)
    lb_tip = Label(); lb_tip.Text = "点左侧进度行可回看"; lb_tip.Location = Point(20, 320); lb_tip.Size = Size(180, 40)
    prev.Controls.Add(lb_tip)

    STATUS = Label(); STATUS.Text = "就绪。粘贴网页地址后点“开始下载”。"
    STATUS.Location = Point(16, 700); STATUS.Size = Size(1060, 24)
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
    ck("版本号", VERSION == "1.2")
    ck("WebView2程序集", os.path.exists(_dll("Microsoft.Web.WebView2.Core.dll")), _dll("Microsoft.Web.WebView2.Core.dll"))
    ck("网址规范化", normalize_url("www.gov.cn").startswith("https://"))
    ck("本地地址保留", normalize_url("http://127.0.0.1:8000/a.html").startswith("http://127.0.0.1"))
    ck("扫描脚本", "img_scan_result" in IMG_SCAN_JS and "window.scrollTo" in IMG_SCAN_JS)
    ck("尺寸补测", "function fillSizes" in IMG_SCAN_JS and "new Image()" in IMG_SCAN_JS)
    ck("展开全部脚本", "\\u67e5\\u770b\\u5168\\u90e8" in EXPAND_JS and
                       "View all" in EXPAND_JS and "\\u3059\\u3079\\u3066\\u8868\\u793a" in EXPAND_JS)
    ck("二级页面探测", "link_scan_result" in LINK_SCAN_JS and "a[href]" in LINK_SCAN_JS)
    # 默认值检查不受用户当前配置影响：临时移去 key 只看缺省值
    _sv = {k: SETTINGS.pop(k, None) for k in ("deep_probe", "pixiv_mode")}
    ck("默认不探测二级", SETTINGS.get("deep_probe", False) is False)
    ck("Pixiv链接-作品", (pixiv_parse_link("https://www.pixiv.net/artworks/12345") or {}).get("kind") == "illust")
    ck("Pixiv链接-画师", (pixiv_parse_link("https://www.pixiv.net/users/999") or {}).get("kind") == "user")
    ck("Pixiv链接-纯数字", (pixiv_parse_link("12345678") or {}).get("kind") == "illust")
    ck("Pixiv链接-排行榜", (pixiv_parse_link("https://www.pixiv.net/ranking.php?mode=weekly") or {}).get("arg") == "weekly")
    ck("Pixiv链接-搜索", (pixiv_parse_link("https://www.pixiv.net/search.php?word=test") or {}).get("kind") == "search")
    ck("Pixiv脚本-接口", "/ajax/illust/" in PIXIV_FETCH_JS and "/ajax/user/" in PIXIV_FETCH_JS and
                          "postMessage" in PIXIV_FETCH_JS)
    ck("Pixiv脚本-跳动图", "illustType===2" in PIXIV_FETCH_JS)
    ck("Pixiv模板注入", '"kind": "illust"' in pixiv_build_js({"kind": "illust", "id": "1", "arg": ""}))
    ck("Pixiv默认关", SETTINGS.get("pixiv_mode", False) is False)
    for k, v in _sv.items():
        if v is not None:
            SETTINGS[k] = v
    ck("图片预览逻辑", callable(show_preview) and callable(on_grid_cell))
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
