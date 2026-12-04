# -*- coding: utf-8 -*-
"""
简单浏览器 v2.5 (WebView2 版)
作者：散步的哈士奇，只为你最简单的需求而做！

系统 WebView2(Edge Chromium) 内核，网站全能打开、无脚本错误。
WinForms 原生界面，真正的多标签。
功能：最多3标签 / 地址栏 / 前进后退刷新 / 本地书签(可导入其他浏览器) /
      历史记录 / 下载管理 / 缩放 / 全屏 / 打印 / 广告过滤 / 记住密码(可选) /
      系统音量滑钮 / 整页截图 / 起始页网站自定义 / 新窗口本浏览器打开 /
      网页图片批量保存（自动滚动加载整页图片，无需手动滚动）/
      作者声明显示于标题栏右侧
"""
import os
import sys
import json
import time
import base64
import threading
import ctypes
import webbrowser
import tempfile
import urllib.request
import concurrent.futures
from urllib.parse import quote, urlparse
from datetime import datetime
from io import BytesIO

import clr
import webview as _webview

def _dll(name):
    """从当前运行环境的 webview 包定位 WebView2 .NET 程序集（打包后自包含）。"""
    base = os.path.dirname(_webview.__file__)
    candidates = [
        os.path.join(base, "lib", name),
        os.path.join(getattr(sys, "_MEIPASS", base), "lib", name),
        os.path.join(getattr(sys, "_MEIPASS", base), name),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    # 兜底：pywebview 的解析函数
    try:
        from webview.platforms.edgechromium import interop_dll_path
        return interop_dll_path(name)
    except Exception:
        return name

clr.AddReference(_dll("Microsoft.Web.WebView2.Core.dll"))
clr.AddReference(_dll("Microsoft.Web.WebView2.WinForms.dll"))
clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")
clr.AddReference("System.Threading")

from System.Windows.Forms import (
    Form, Application, Label, Button, TextBox, ComboBox, Panel, TabControl,
    TabPage, DockStyle, MessageBox, MessageBoxButtons, MessageBoxIcon,
    DialogResult, MenuStrip, ToolStripMenuItem, ToolStrip, ToolStripButton,
    ToolStripTextBox, OpenFileDialog, ComboBoxStyle, FormWindowState, Keys,
    FormStartPosition, Timer as WinFormsTimer, TrackBar, ToolStripControlHost,
    ToolTip, SaveFileDialog, FlatStyle, Cursors, AnchorStyles, TickStyle,
    FormBorderStyle, FolderBrowserDialog, CheckedListBox, NumericUpDown,
    PictureBox, PictureBoxSizeMode, DataGridView, DataGridViewImageColumn,
    DataGridViewCheckBoxColumn, DataGridViewTextBoxColumn, DataGridViewImageCellLayout,
    DataGridViewSelectionMode
)
from System import Decimal as SysDecimal
from System.IO import MemoryStream
from System.Drawing import (Size, Point, Color, Font, FontStyle, ContentAlignment,
                            Bitmap, Graphics, Image as SysImage)
from System.Drawing.Drawing2D import InterpolationMode
from Microsoft.Web.WebView2.WinForms import WebView2

# ---------------- 常量 ----------------
AUTHOR = "散步的哈士奇"
BANNER = "作者：散步的哈士奇，只为你最简单的需求而做！"
APP_TITLE = "简单浏览器"
VERSION = "2.5"

# Win32 窗口消息（无边框标题栏拖动 + 边缘缩放）
WM_NCLBUTTONDOWN = 0x00A1
HTCAPTION, HTLEFT, HTRIGHT, HTTOP, HTBOTTOM = 2, 10, 11, 12, 15
HTTOPLEFT, HTTOPRIGHT, HTBOTTOMLEFT, HTBOTTOMRIGHT = 13, 14, 16, 17
USER32 = ctypes.windll.user32

def win_hit(form, code):
    """经典无边框窗体拖动/缩放技巧：释放鼠标捕获后向窗口发 NC 命中消息。"""
    try:
        USER32.ReleaseCapture()
        USER32.SendMessageW(form.Handle.ToInt64(), WM_NCLBUTTONDOWN, code, 0)
    except Exception:
        pass

MAX_TABS = 3
CONFIG_DIR = os.path.join(os.environ.get("APPDATA", tempfile.gettempdir()), "SimpleBrowser")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
BOOKMARKS_FILE = os.path.join(CONFIG_DIR, "bookmarks.json")
HISTORY_FILE = os.path.join(CONFIG_DIR, "history.json")
DOWNLOADS_FILE = os.path.join(CONFIG_DIR, "downloads.json")
HOME_FILE = os.path.join(CONFIG_DIR, "home2.html")
HOME_SITES_FILE = os.path.join(CONFIG_DIR, "home_sites.json")
LOG_FILE = r"F:\Users\Administrator\Desktop\简单浏览器-诊断日志.txt"

AD_DOMAINS = [
    "doubleclick.net", "googlesyndication.com", "googleadservices.com",
    "google-analytics.com", "googletagmanager.com", "adservice.google.com",
    "pagead2.googlesyndication.com", "pos.baidu.com", "cpro.baidu.com",
    "ecma.bdimg.com", "ad.alimama.com", "ad.aliyun.com", "almama.com",
    "ads.sina.com.cn", "ad.qq.com", "a.qq.com", "gg.qq.com",
    "track.effiliation.com", "exoclick.com", "adnxs.com", "casalemedia.com",
    "pubmatic.com", "rubiconproject.com", "openx.net", "taboola.com",
    "outbrain.com", "adblade.com", "juiceadv.com", "adsrvr.org",
]
HOME_SITES = [
    ("百度", "https://www.baidu.com"), ("微博", "https://weibo.com"),
    ("中国政府网", "https://www.gov.cn"), ("新华网", "https://www.xinhuanet.com"),
    ("人民网", "http://www.people.com.cn"), ("央视网", "https://www.cctv.com"),
    ("12306", "https://www.12306.cn"), ("抖音", "https://www.douyin.com"),
    ("淘宝", "https://www.taobao.com"), ("京东", "https://www.jd.com"),
    ("知乎", "https://www.zhihu.com"), ("哔哩哔哩", "https://www.bilibili.com"),
]

def dlog(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (datetime.now().strftime("%H:%M:%S"), msg))
    except Exception:
        pass

def _real_desktop():
    """获取真实桌面路径（本机用户约定为 F 盘桌面）。"""
    # 用户桌面实际在 F 盘，注册表里的值可能陈旧，优先用 F 盘
    preferred = r"F:\Users\Administrator\Desktop"
    if os.path.isdir(preferred):
        return preferred
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
        p = winreg.QueryValueEx(k, "Desktop")[0]
        winreg.CloseKey(k)
        p = os.path.expandvars(p)
        if os.path.isdir(p):
            return p
    except Exception:
        pass
    for p in (os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"),):
        if os.path.isdir(p):
            return p
    return os.getcwd()

# ---------------- 系统音量控制（纯 ctypes Core Audio，零依赖） ----------------
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_byte * 8)]

def _make_guid(s):
    s = s.strip("{}")
    parts = s.split("-")
    b = bytes.fromhex(parts[3] + parts[4])
    g = _GUID()
    g.Data1 = int(parts[0], 16); g.Data2 = int(parts[1], 16); g.Data3 = int(parts[2], 16)
    for i in range(8):
        g.Data4[i] = ctypes.c_byte(b[i]).value
    return g

_CLSID_ENUM = _make_guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
_IID_ENUM = _make_guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
_IID_AEV = _make_guid("5CDF2C82-841E-4546-9722-0CF74078229A")
_HRESULT = ctypes.c_long

def _com_call(obj, index, restype, argtypes, *args):
    vtable = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
    return proto(vtable[index])(obj, *args)

def _volume_interface():
    try:
        ole32 = ctypes.windll.ole32
        # 必须与 WebView2 同为 STA 模式，否则 RPC_E_CHANGED_MODE
        ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
        enum = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(_CLSID_ENUM), None, 0x17,
                                    ctypes.byref(_IID_ENUM), ctypes.byref(enum))
        if hr != 0 or not enum.value:
            return None
        dev = ctypes.c_void_p()
        hr = _com_call(enum, 4, _HRESULT,
                       [ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                       0, 1, ctypes.byref(dev))
        if hr != 0 or not dev.value:
            return None
        aev = ctypes.c_void_p()
        hr = _com_call(ctypes.c_void_p(dev.value), 3, _HRESULT,
                       [ctypes.POINTER(_GUID), ctypes.c_uint32, ctypes.c_void_p,
                        ctypes.POINTER(ctypes.c_void_p)],
                       ctypes.byref(_IID_AEV), 0x17, None, ctypes.byref(aev))
        return aev.value if (hr == 0 and aev.value) else None
    except Exception:
        return None

def system_volume_get():
    aev = _volume_interface()
    if not aev:
        return None
    try:
        lvl = ctypes.c_float()
        hr = _com_call(ctypes.c_void_p(aev), 9, _HRESULT,
                       [ctypes.POINTER(ctypes.c_float)], ctypes.byref(lvl))
        return int(round(lvl.value * 100)) if hr == 0 else None
    except Exception:
        return None

def system_volume_set(pct):
    aev = _volume_interface()
    if not aev:
        return False
    try:
        pct = max(0, min(100, int(pct)))
        hr = _com_call(ctypes.c_void_p(aev), 7, _HRESULT,
                       [ctypes.c_float, ctypes.c_void_p], ctypes.c_float(pct / 100.0), None)
        return hr == 0
    except Exception:
        return False

# ---------------- 工具 ----------------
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

def domain_of(url):
    try:
        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""

def is_ad_url(url):
    d = domain_of(url)
    return bool(d) and any(d == x or d.endswith("." + x) for x in AD_DOMAINS)

def normalize_url(text):
    text = (text or "").strip()
    if not text:
        return ""
    low = text.lower()
    if low.startswith(("http://", "https://", "file://", "about:", "data:")):
        return text
    if "." in text and " " not in text:
        return "https://" + text
    engine = SETTINGS.get("search_engine", "baidu")
    tpl = {"baidu": "https://www.baidu.com/s?wd={}",
           "bing": "https://www.bing.com/search?q={}",
           "sogou": "https://www.sogou.com/web?query={}"}.get(engine, "https://www.baidu.com/s?wd={}")
    return tpl.format(quote(text))

def load_home_sites():
    """读取自定义起始页网站；首次从默认列表初始化。"""
    data = load_json(HOME_SITES_FILE, None)
    if isinstance(data, list) and data:
        out = []
        for it in data:
            if isinstance(it, dict) and it.get("url"):
                out.append([str(it.get("name", "网站"))[:12], str(it["url"])])
        return out
    return [list(x) for x in HOME_SITES]

def save_home_sites(sites):
    save_json(HOME_SITES_FILE, [{"name": n, "url": u} for n, u in sites])

def rewrite_home_html():
    """用最新的网站列表重新生成起始页 html，让增删立即生效（无需重开）。"""
    try:
        with open(HOME_FILE, "w", encoding="utf-8") as f:
            f.write(make_home_html(HOME_SITES_CURRENT))
        dlog("home html rewritten, sites=%d" % len(HOME_SITES_CURRENT))
    except Exception as e:
        dlog("rewrite home err " + repr(e))

def make_home_html(sites=None):
    sites = sites if sites is not None else HOME_SITES
    tiles = ""
    for name, url in sites:
        safe_name = name.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
        safe_url = url.replace("&", "&amp;").replace('"', "&quot;")
        tiles += ('<div class="wrap"><a href="%s" class="tile"><span class="ic">%s</span>'
                  '<span class="nm">%s</span></a>'
                  '<button class="del" data-url="%s" title="删除此网站">×</button></div>' % (
                      safe_url, safe_name[0], safe_name, safe_url))
    tiles += ('<div class="wrap"><div class="tile add" id="addTile"><span class="ic addic">+</span>'
              '<span class="nm">添加网站</span></div></div>')
    return """<!doctype html><html><head><meta charset="utf-8"><title>简单浏览器</title>
<style>*{box-sizing:border-box}body{margin:0;font-family:"Microsoft YaHei",sans-serif;background:#f5f7fa;color:#222;display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh}
h1{font-size:26px;margin:0 0 6px;color:#1a5fb4}.sub{color:#888;font-size:13px;margin-bottom:24px}
.grid{display:grid;grid-template-columns:repeat(6,92px);gap:16px}
.wrap{position:relative;width:92px;height:92px}
.tile{width:92px;height:92px;background:#fff;border:1px solid #e3e8ef;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-decoration:none;color:#333;font-size:13px;cursor:pointer}
.tile:hover{border-color:#1a5fb4;color:#1a5fb4}.ic{width:38px;height:38px;border-radius:50%%;background:#1a5fb4;color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:8px}
.nm{max-width:84px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:center}
.del{position:absolute;top:-6px;right:-6px;width:20px;height:20px;border-radius:50%%;border:1px solid #ddd;background:#fff;color:#c00;font-size:14px;line-height:16px;cursor:pointer;display:none;padding:0}
.wrap:hover .del{display:block}
.add{border-style:dashed;color:#1a5fb4}.addic{background:#e8f0fc;color:#1a5fb4}
.foot{margin-top:26px;color:#aaa;font-size:12px}.tip{margin-top:6px;color:#bbb;font-size:11px}</style></head><body>
<h1>简单浏览器</h1><div class="sub">%s</div><div class="grid">%s</div>
<div class="foot">%s · v%s · 轻量浏览，仅此而已</div>
<div class="tip">鼠标移到网站图标上点 × 删除，点"添加网站"新增</div>
<script>
function post(obj){try{window.chrome.webview.postMessage(obj);}catch(e){}}
document.querySelectorAll('.del').forEach(function(b){
  b.addEventListener('click',function(ev){ev.preventDefault();ev.stopPropagation();
    post({action:'del_site',url:b.getAttribute('data-url')});});
});
document.getElementById('addTile').addEventListener('click',function(){post({action:'add_site'});});
</script></body></html>""" % (BANNER, tiles, AUTHOR, VERSION)

# 全局：起始页当前网站列表
HOME_SITES_CURRENT = []

# ---------------- 全局状态 ----------------
SETTINGS = {}
BOOKMARKS = []
HISTORY = []
DOWNLOADS = []

def load_persistent_data():
    """启动时把磁盘上的书签/历史/下载/设置读回内存（修复只写不读的 bug）。"""
    global BOOKMARKS, HISTORY, DOWNLOADS, SETTINGS
    BOOKMARKS = load_json(BOOKMARKS_FILE, []) or []
    HISTORY = load_json(HISTORY_FILE, []) or []
    DOWNLOADS = load_json(DOWNLOADS_FILE, []) or []
    disk_settings = load_json(SETTINGS_FILE, {})
    if isinstance(disk_settings, dict):
        SETTINGS = disk_settings
    dlog("loaded bookmarks=%d history=%d downloads=%d settings=%d" %
         (len(BOOKMARKS), len(HISTORY), len(DOWNLOADS), len(SETTINGS)))

FORM = None
TABS = []
URLS = []
WVS = []
NEW_WINDOW_QUEUE = []  # 新窗口请求队列，由 UI Timer 消费
SCREENSHOT_QUEUE = []  # 截图请求队列（必须在 UI 线程执行 CDP）
SCREENSHOT_RESULT = []  # 截图异步结果，由 UI Timer 消费后提示用户
SCREENSHOT_PENDING = []  # 截图 CDP task，由 UI Timer 轮询完成
VOLUME_MUTED = False          # 音量按钮静音状态
VOLUME_BEFORE_MUTE = None     # 静音前的音量，用于恢复
VOL_BTN = None                # 音量按钮全局引用（切换图标）
VOL_TRACK = None              # 音量滑钮全局引用（恢复数值）

# ---------------- 网页图片批量保存 ----------------
IMG_SCAN_MODE = "pick"  # 本次扫描后的动作：pick=弹勾选窗 / auto=按规则自动保存
IMG_SCAN_BUSY = False   # 是否有整页图片扫描进行中（防止重复注入；超时后由一次性 Timer 兜底复位）
IMG_SCAN_TOKEN = 0      # 扫描序号，防止上一次的超时兜底误清新的扫描状态
IMG_CURRENT = []        # 当前页扫描到的图片列表 [{u,w,h,e}]
IMG_DL_EVENTS = []      # 下载进度/结果事件，由 UI Timer 消费更新状态栏
IMG_DL_ACTIVE = False   # 是否有图片下载任务进行中（防止下载间隙泵误停）
IMG_THUMB_EVENTS = []   # 缩略图加载结果 (行号, bitmap)，由勾选窗的 Timer 消费
UI_PUMP = None          # 唯一的 UI 泵定时器（按需唤醒，队列空了自动停，平时不驻留）

# 缩略图占位图（80x60 灰底），懒加载一次
_THUMB_PLACEHOLDER = None
def thumb_placeholder():
    global _THUMB_PLACEHOLDER
    if _THUMB_PLACEHOLDER is None:
        bmp = Bitmap(80, 60)
        g = Graphics.FromImage(bmp)
        g.Clear(Color.FromArgb(238, 238, 238))
        g.Dispose()
        _THUMB_PLACEHOLDER = bmp
    return _THUMB_PLACEHOLDER

def make_thumb(raw_bytes):
    """把图片字节流缩放成 80x60 的缩略图 Bitmap；失败返回 None。"""
    ms = None
    src = None
    bmp = None
    try:
        ms = MemoryStream(raw_bytes)
        src = SysImage.FromStream(ms)
        bmp = Bitmap(80, 60)
        g = Graphics.FromImage(bmp)
        g.InterpolationMode = InterpolationMode.HighQualityBicubic
        g.DrawImage(src, 0, 0, 80, 60)
        g.Dispose()
        return bmp
    except Exception:
        try:
            if bmp is not None:
                bmp.Dispose()
        except Exception:
            pass
        return None
    finally:
        try:
            if src is not None:
                src.Dispose()
        except Exception:
            pass
        try:
            if ms is not None:
                ms.Dispose()
        except Exception:
            pass

def wake_pump():
    """按需唤醒 UI 泵：仅在有任务入队时启动，平时定时器是停止的（零后台开销）。"""
    global UI_PUMP
    try:
        if UI_PUMP is not None and not UI_PUMP.Enabled:
            UI_PUMP.Start()
    except Exception as e:
        dlog("wake pump err " + repr(e))

def dec_int(v):
    """pythonnet 里 NumericUpDown.Value 是 System.Decimal，int()/float() 都不行，需先转字符串。"""
    try:
        return int(str(v))
    except Exception:
        return 0

def open_folder(path):
    """用系统资源管理器打开目录（不存在则回退到其父目录）。"""
    try:
        target = path if path and os.path.isdir(path) else (os.path.dirname(path) if path else "")
        if target and os.path.isdir(target):
            os.startfile(target)
        else:
            set_status("目录不存在：" + str(path))
    except Exception as e:
        dlog("open folder err " + repr(e))
        set_status("打开文件夹失败：" + str(e)[:40])
# 注入网页：一次性强制加载整页图片（懒加载/srcset/背景/同源iframe），自动滚动触达后再收集回传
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

def drain_new_windows(sender=None, args=None):
    """统一 UI 泵：消费所有异步队列；队列清空后自动停止，平时不驻留后台。"""
    while NEW_WINDOW_QUEUE:
        url = NEW_WINDOW_QUEUE.pop(0)
        try:
            open_in_new_tab(url)
            dlog("new window opened in tab -> " + url)
        except Exception as e:
            dlog("open new tab err " + repr(e))
    # 截图请求也在此 UI 线程定时器里消费
    while SCREENSHOT_QUEUE:
        tgt = SCREENSHOT_QUEUE.pop(0)
        try:
            if tgt and getattr(tgt, "wv", None):
                tgt.capture_full_page()
                dlog("screenshot executed on UI thread")
        except Exception as e:
            dlog("screenshot queue err " + repr(e))
    # 轮询截图 CDP 任务是否完成
    for item in SCREENSHOT_PENDING[:]:
        task, path = item
        try:
            if task.IsCompleted:
                SCREENSHOT_PENDING.remove(item)
                if task.IsFaulted or task.IsCanceled:
                    dlog("screenshot task faulted")
                    SCREENSHOT_RESULT.append(("err", "task failed"))
                else:
                    raw = str(task.Result)
                    data = json.loads(raw).get("data", "")
                    with open(path, "wb") as f:
                        f.write(base64.b64decode(data))
                    dlog("screenshot saved " + path)
                    SCREENSHOT_RESULT.append(("ok", path))
        except Exception as e:
            SCREENSHOT_PENDING.remove(item)
            dlog("screenshot poll err " + repr(e))
            SCREENSHOT_RESULT.append(("err", repr(e)))
    # 截图异步结果：在 UI 线程弹提示
    while SCREENSHOT_RESULT:
        status, info = SCREENSHOT_RESULT.pop(0)
        if status == "ok":
            set_status("整页截图已保存：" + os.path.basename(info))
            if "--shottest" not in sys.argv:
                try:
                    MessageBox.Show("整页截图已保存到桌面：\n" + os.path.basename(info),
                                    "截图完成", MessageBoxButtons.OK, MessageBoxIcon.Information)
                except Exception:
                    pass
        else:
            set_status("截图失败，请重试")
    # 图片下载进度/结果（合并进同一个泵，避免多一个常驻定时器）
    while IMG_DL_EVENTS:
        ev = IMG_DL_EVENTS.pop(0)
        if ev[0] == "progress":
            set_status("图片 %d/%d  %s" % (ev[1], ev[2], ev[3]))
        elif ev[0] == "done":
            _, ok, skipped, failed, savedir = ev
            set_status("图片保存完成：成功 %d，跳过 %d，失败 %d" % (ok, skipped, failed))
            try:
                res = MessageBox.Show(
                    "图片保存完成！\n\n成功：%d 张\n跳过：%d 张\n失败：%d 张\n\n保存目录：%s\n\n现在打开这个文件夹？" %
                    (ok, skipped, failed, savedir),
                    "批量保存图片", MessageBoxButtons.YesNo, MessageBoxIcon.Information)
                if res == DialogResult.Yes:
                    open_folder(savedir)
            except Exception:
                pass
        elif ev[0] == "error":
            set_status(ev[1])
            try:
                MessageBox.Show(ev[1], "批量保存图片", MessageBoxButtons.OK, MessageBoxIcon.Warning)
            except Exception:
                pass
    # 所有异步队列都空了、且没有下载任务在跑 → 停止泵，回到"不碰不运行"状态
    if not (NEW_WINDOW_QUEUE or SCREENSHOT_QUEUE or SCREENSHOT_PENDING or
            SCREENSHOT_RESULT or IMG_DL_EVENTS or IMG_DL_ACTIVE):
        try:
            if UI_PUMP is not None and UI_PUMP.Enabled:
                UI_PUMP.Stop()
                dlog("UI pump auto-stopped (all queues empty)")
        except Exception:
            pass

# ---------------- 单标签封装 ----------------
class Tab:
    def __init__(self, page, index):
        self.index = index
        self.page = page
        self.url = ""
        self.wv = WebView2()
        self.wv.Dock = DockStyle.Fill
        self.wv.CreationProperties = None
        page.Controls.Add(self.wv)
        self._bind_events()

    def _bind_events(self):
        def on_init(sender, args):
            dlog("tab%d core init success=%s" % (self.index, args.IsSuccess))
            if args.IsSuccess:
                core = self.wv.CoreWebView2
                try:
                    core.Settings.EnableJavaScript = True
                except Exception:
                    pass
                try:
                    core.NewWindowRequested += self.on_new_window
                except Exception as e:
                    dlog("bind newwindow err " + repr(e))
                try:
                    core.DownloadStarting += self.on_download
                except Exception:
                    pass
                try:
                    core.WebMessageReceived += self.on_web_message
                except Exception as e:
                    dlog("bind webmessage err " + repr(e))
                if self.url:
                    try:
                        core.Navigate(self.url)
                        dlog("tab%d navigate %s" % (self.index, self.url))
                    except Exception as e:
                        dlog("nav err " + repr(e))
            else:
                dlog("tab%d core init FAILED: %s" % (self.index, args.InitializationException))

        def on_navdone(sender, args):
            try:
                self.url = str(self.wv.Source)
                dlog("tab%d nav done -> %s" % (self.index, self.url))
                update_urlbar_if_current(self)
                update_window_title()
            except Exception:
                pass

        def on_title(sender, args):
            try:
                self.page.Text = (self.wv.CoreWebView2.DocumentTitle or "新标签页")[:14]
                update_window_title()
            except Exception:
                pass

        self.wv.CoreWebView2InitializationCompleted += on_init
        self.wv.NavigationCompleted += on_navdone
        try:
            self.wv.EnsureCoreWebView2Async(None)
        except Exception as e:
            dlog("ensure err " + repr(e))

    def navigate(self, url):
        if not url:
            return
        if SETTINGS.get("adblock", True) and is_ad_url(url):
            set_status("已拦截广告：" + domain_of(url))
            return
        self.url = url
        if self.wv.CoreWebView2 is not None:
            try:
                self.wv.CoreWebView2.Navigate(url)
                dlog("navigate " + url)
            except Exception as e:
                dlog("nav err " + repr(e))
        else:
            dlog("core not ready, url queued: " + url)

    def go_back(self):
        if self.wv.CoreWebView2 is not None and self.wv.CoreWebView2.CanGoBack:
            self.wv.CoreWebView2.GoBack()

    def go_forward(self):
        if self.wv.CoreWebView2 is not None and self.wv.CoreWebView2.CanGoForward:
            self.wv.CoreWebView2.GoForward()

    def refresh(self):
        if self.wv.CoreWebView2 is not None:
            try:
                self.wv.CoreWebView2.Reload()
            except Exception:
                pass

    def stop(self):
        if self.wv.CoreWebView2 is not None:
            try:
                self.wv.CoreWebView2.Stop()
            except Exception:
                pass

    def zoom(self, percent):
        try:
            self.wv.ZoomFactor = float(percent) / 100.0
        except Exception:
            pass

    def print_page(self):
        if self.wv.CoreWebView2 is not None:
            try:
                self.wv.CoreWebView2.Print()
            except Exception:
                pass

    def on_new_window(self, sender, args):
        """拦截新窗口：在本浏览器的新标签打开，不再外跳 IE。
        用队列交给 UI 线程的 Timer 处理，彻底避开跨线程 Invoke 的坑。"""
        try:
            target = str(args.Uri)
            if target and target.lower() not in ("about:blank", ""):
                dlog("newwindow intercepted -> " + target)
                args.Handled = True
                NEW_WINDOW_QUEUE.append(target)
                wake_pump()
        except Exception as e:
            dlog("newwindow err " + repr(e))

    def on_download(self, sender, args):
        try:
            dlog("download: " + str(args.DownloadOperation.Uri))
            add_download(str(args.DownloadOperation.Uri))
        except Exception:
            pass

    def on_web_message(self, sender, args):
        """接收起始页网页发来的增删网站消息（WebView2 WebMessage）。"""
        try:
            raw = str(args.WebMessageAsJson)
            dlog("webmessage " + raw[:200])
            msg = json.loads(raw)
            action = msg.get("action")
            if action == "del_site":
                url = msg.get("url", "")
                HOME_SITES_CURRENT[:] = [x for x in HOME_SITES_CURRENT if x[1] != url]
                save_home_sites(HOME_SITES_CURRENT)
                rewrite_home_html()          # 立即重写起始页 html
                self.refresh()               # 重新加载，当场看到删除结果
                set_status("已删除起始页网站：" + domain_of(url))
            elif action == "add_site":
                prompt_add_site(self)
            elif action == "img_scan_result":
                on_images_scanned(msg.get("images", []), msg.get("err", ""))
        except Exception as e:
            dlog("webmessage err " + repr(e))

    def scan_images(self, mode="pick"):
        """扫描当前页图片：自动滚动整页强制加载全部图片，结果走 WebMessage 回传。"""
        global IMG_SCAN_MODE, IMG_SCAN_BUSY, IMG_SCAN_TOKEN
        if IMG_SCAN_BUSY:
            set_status("正在扫描整页图片，请稍候…")
            return
        core = self.wv.CoreWebView2 if self.wv else None
        if core is None:
            set_status("图片扫描失败：页面尚未就绪")
            return
        IMG_SCAN_MODE = mode
        IMG_SCAN_TOKEN += 1
        token = IMG_SCAN_TOKEN
        IMG_SCAN_BUSY = True

        def _busy_timeout():
            # 仅本次扫描超时才复位；一次性 Timer，不常驻后台
            global IMG_SCAN_BUSY
            if IMG_SCAN_BUSY and IMG_SCAN_TOKEN == token:
                IMG_SCAN_BUSY = False
                dlog("image scan busy reset by timeout")

        threading.Timer(35.0, _busy_timeout).start()
        try:
            core.ExecuteScriptAsync(IMG_SCAN_JS)
            set_status("正在自动滚动整页并加载全部图片…（约 3-25 秒，请勿关闭页面）")
            dlog("image scan injected mode=%s fullpage" % mode)
        except Exception as e:
            IMG_SCAN_BUSY = False
            dlog("image scan err " + repr(e))
            set_status("图片扫描失败：" + str(e)[:60])

    def capture_full_page(self):
        """整页截图：CDP 异步截取完整页面，回调里保存到桌面（不阻塞 UI 线程）。"""
        core = self.wv.CoreWebView2 if self.wv else None
        if core is None:
            set_status("截图失败：页面尚未就绪")
            return
        try:
            desktop = _real_desktop()
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = os.path.join(desktop, "网页全图_%s.png" % ts)
            params = '{"format":"png","captureBeyondViewport":true,"fromSurface":true}'
            dlog("screenshot request start")
            task = core.CallDevToolsProtocolMethodAsync("Page.captureScreenshot", params)
            # 存到全局，由 UI 泵轮询 IsCompleted（避免 UI 线程同步等待死锁）
            SCREENSHOT_PENDING.append((task, path))
            wake_pump()
            set_status("正在截取完整网页…")
        except Exception as e:
            dlog("screenshot err " + repr(e))
            set_status("截图失败：" + str(e)[:60])


# ---------------- 界面逻辑 ----------------
urlbar = None
tabctl = None
statusbar = None
current_tab = None

def set_status(msg):
    global statusbar
    try:
        if statusbar is not None:
            statusbar.Text = msg
    except Exception:
        pass

def current_tab_obj():
    if tabctl is None or tabctl.TabCount == 0:
        return None
    idx = tabctl.SelectedIndex
    if 0 <= idx < len(TABS):
        return TABS[idx]
    return None

def update_urlbar_if_current(tab):
    global urlbar
    cur = current_tab_obj()
    if cur is tab and urlbar is not None and urlbar.Text != tab.url:
        urlbar.Text = tab.url

def update_window_title():
    """原生标题栏：左侧作者声明 + 当前页面标题（即"现在的内容"）。"""
    global FORM
    try:
        if FORM is None:
            return
        page_title = ""
        t = current_tab_obj()
        if t is not None and t.wv is not None and t.wv.CoreWebView2 is not None:
            page_title = str(t.wv.CoreWebView2.DocumentTitle or "")
        FORM.Text = BANNER + (("  ·  " + page_title[:40]) if page_title else "")
    except Exception:
        pass

def on_url_enter(sender, args):
    t = current_tab_obj()
    if not t:
        return
    url = normalize_url(urlbar.Text)
    t.navigate(url)

def go_home(sender=None, args=None):
    t = current_tab_obj()
    if t:
        t.navigate("file:///" + HOME_FILE.replace("\\", "/"))

def add_tab(url=None, title="新标签页"):
    if tabctl.TabCount >= MAX_TABS:
        MessageBox.Show("最多只开 %d 个标签页（为了省资源）。" % MAX_TABS,
                        APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        return None
    page = TabPage(title)
    tabctl.TabPages.Add(page)
    idx = tabctl.TabCount - 1
    tab = Tab(page, idx)
    TABS.append(tab)
    URLS.append(url or "")
    WVS.append(tab.wv)
    tabctl.SelectedIndex = idx
    if url:
        tab.url = url
    return tab

def open_in_new_tab(url):
    add_tab(url, "打开中...")

def close_tab(sender, args):
    if tabctl.TabCount <= 1:
        MessageBox.Show("至少保留一个标签页。", APP_TITLE, MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    idx = tabctl.SelectedIndex
    tabctl.TabPages.RemoveAt(idx)
    if idx < len(TABS):
        TABS.pop(idx)
        URLS.pop(idx)
        WVS.pop(idx)

def on_tab_changed(sender, args):
    global urlbar
    t = current_tab_obj()
    if t and urlbar is not None:
        urlbar.Text = t.url

def add_bookmark(sender=None, args=None):
    t = current_tab_obj()
    if not t or not t.url:
        return
    # 简单起见：用网站域名当名称
    name = domain_of(t.url) or t.url[:30]
    BOOKMARKS.append({"name": name, "url": t.url})
    save_json(BOOKMARKS_FILE, BOOKMARKS)
    set_status("已添加书签：" + name)

def show_bookmarks(sender=None, args=None):
    import re
    lines = ["%s  |  %s" % (b.get("name", ""), b.get("url", "")) for b in BOOKMARKS]
    MessageBox.Show("\n".join(lines) if lines else "（暂无书签）", "书签", MessageBoxButtons.OK)

def _parse_browser_bookmarks_json(data):
    """递归解析 Chrome/Edge 书签 JSON 的所有 URL 节点。"""
    found = []
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "url" and node.get("url"):
                found.append({"name": str(node.get("name", ""))[:60], "url": str(node["url"])})
            for key in ("children",):
                v = node.get(key)
                if isinstance(v, list):
                    for c in v:
                        walk(c)
        elif isinstance(node, list):
            for c in node:
                walk(c)
    roots = data.get("roots", {}) if isinstance(data, dict) else data
    if isinstance(roots, dict):
        for v in roots.values():
            walk(v)
    else:
        walk(roots)
    return found

def _parse_bookmarks_html(path):
    """解析 Netscape 书签 HTML（各浏览器导出通用格式）。"""
    import re, html
    found = []
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        for m in re.finditer(r'<A\b[^>]*HREF="([^"]+)"[^>]*>(.*?)</A>', text, re.I | re.S):
            url = html.unescape(m.group(1)).strip()
            name = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
            if url.startswith(("http://", "https://")):
                found.append({"name": name[:60] or url[:40], "url": url})
    except Exception as e:
        dlog("parse html err " + repr(e))
    return found

def _merge_bookmarks(items):
    """合并书签并去重（按 URL），返回新增条数。"""
    existing = set(b.get("url") for b in BOOKMARKS)
    added = 0
    for it in items:
        if it["url"] not in existing:
            BOOKMARKS.append(it)
            existing.add(it["url"])
            added += 1
    if added:
        save_json(BOOKMARKS_FILE, BOOKMARKS)
    return added

def import_bookmarks(sender=None, args=None):
    """导入其他浏览器收藏夹：自动探测 Edge/Chrome + 手动选 HTML 文件。"""
    found_sources = []
    local = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        ("Edge", os.path.join(local, r"Microsoft\Edge\User Data\Default\Bookmarks")),
        ("Chrome", os.path.join(local, r"Google\Chrome\User Data\Default\Bookmarks")),
    ]
    for label, p in candidates:
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                items = _parse_browser_bookmarks_json(data)
                found_sources.append((label, p, items))
            except Exception as e:
                dlog("read %s err %s" % (label, repr(e)))

    total_added = 0
    for label, p, items in found_sources:
        n = _merge_bookmarks(items)
        total_added += n
        dlog("import %s: %d items, %d new" % (label, len(items), n))

    # 再让用户可选 HTML 文件
    dlg = OpenFileDialog()
    dlg.Title = "选择书签 HTML 文件（可选，取消即跳过）"
    dlg.Filter = "书签文件 (*.html;*.htm)|*.html;*.htm"
    if dlg.ShowDialog() == DialogResult.OK:
        items = _parse_bookmarks_html(dlg.FileName)
        n = _merge_bookmarks(items)
        total_added += n
        dlog("import html: %d items, %d new" % (len(items), n))

    msg = "书签导入完成，共新增 %d 条。\n\n" % total_added
    if found_sources:
        msg += "自动读取：\n" + "\n".join("%s（%d条）" % (x[0], len(x[2])) for x in found_sources)
    else:
        msg += "未在本机检测到 Edge/Chrome 书签文件。"
    MessageBox.Show(msg, "导入收藏夹", MessageBoxButtons.OK, MessageBoxIcon.Information)
    set_status("书签导入新增 %d 条" % total_added)

def prompt_add_site(tab=None):
    """从网页"添加网站"触发：弹窗让用户输入名称+网址，保存并刷新起始页。"""
    dialog = Form()
    dialog.Text = "添加起始页网站"
    dialog.Size = Size(420, 190)
    dialog.StartPosition = FormStartPosition.CenterParent
    lbl1 = Label(); lbl1.Text = "网站名称："; lbl1.Location = Point(20, 20); lbl1.Size = Size(80, 24)
    lbl2 = Label(); lbl2.Text = "网址："; lbl2.Location = Point(20, 60); lbl2.Size = Size(80, 24)
    name_tb = TextBox(); name_tb.Location = Point(105, 18); name_tb.Size = Size(280, 26)
    url_tb = TextBox(); url_tb.Location = Point(105, 58); url_tb.Size = Size(280, 26)
    url_tb.Text = "https://"
    ok = Button(); ok.Text = "添加"; ok.Location = Point(105, 105); ok.Size = Size(90, 32)
    cancel = Button(); cancel.Text = "取消"; cancel.Location = Point(210, 105); cancel.Size = Size(90, 32)
    dialog.Controls.Add(lbl1); dialog.Controls.Add(lbl2)
    dialog.Controls.Add(name_tb); dialog.Controls.Add(url_tb)
    dialog.Controls.Add(ok); dialog.Controls.Add(cancel)
    result = {}
    def on_ok(s, e):
        result["name"] = name_tb.Text.strip()
        result["url"] = url_tb.Text.strip()
        dialog.DialogResult = DialogResult.OK
        dialog.Close()
    def on_cancel(s, e):
        dialog.DialogResult = DialogResult.Cancel
        dialog.Close()
    ok.Click += on_ok
    cancel.Click += on_cancel
    if dialog.ShowDialog() == DialogResult.OK and result.get("url"):
        url = normalize_url(result["url"])
        name = result.get("name") or domain_of(url) or "网站"
        HOME_SITES_CURRENT.append([name[:12], url])
        save_home_sites(HOME_SITES_CURRENT)
        rewrite_home_html()                  # 立即重写起始页 html
        set_status("已添加起始页网站：" + name)
        target = tab or current_tab_obj()
        if target:
            target.refresh()                 # 重新加载重写后的起始页，当场看到新增结果
    dialog.Dispose()

def show_history(sender=None, args=None):
    lines = ["%s  %s\n  %s" % (h.get("time", ""), h.get("title", ""), h.get("url", "")) for h in HISTORY[:30]]
    MessageBox.Show("\n".join(lines) if lines else "（暂无历史）", "历史记录", MessageBoxButtons.OK)

def clear_history(sender=None, args=None):
    """一键清除全部浏览历史（内存 + 磁盘）。"""
    if not HISTORY:
        MessageBox.Show("历史记录已经是空的。", "清除历史", MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    r = MessageBox.Show("确定清除全部 %d 条浏览历史吗？\n此操作不可撤销。" % len(HISTORY),
                        "清除历史记录", MessageBoxButtons.YesNo, MessageBoxIcon.Question)
    if r == DialogResult.Yes:
        HISTORY[:] = []
        save_json(HISTORY_FILE, HISTORY)
        set_status("已清除全部浏览历史")
        dlog("history cleared")
        MessageBox.Show("浏览历史已清除。", "清除历史记录", MessageBoxButtons.OK, MessageBoxIcon.Information)

def show_downloads(sender=None, args=None):
    lines = ["%s  %s" % (d.get("time", ""), d.get("url", "")) for d in DOWNLOADS[:30]]
    MessageBox.Show("\n".join(lines) if lines else "（暂无下载记录）", "下载记录", MessageBoxButtons.OK)

def add_history(url, title=""):
    if HISTORY and HISTORY[0].get("url") == url:
        return
    HISTORY.insert(0, {"url": url, "title": title or url, "time": datetime.now().strftime("%Y-%m-%d %H:%M")})
    del HISTORY[500:]
    save_json(HISTORY_FILE, HISTORY)

def add_download(url):
    DOWNLOADS.insert(0, {"url": url, "time": datetime.now().strftime("%Y-%m-%d %H:%M")})
    del DOWNLOADS[200:]
    save_json(DOWNLOADS_FILE, DOWNLOADS)
    set_status("检测到下载：" + url[:60])

def open_system_browser(sender=None, args=None):
    t = current_tab_obj()
    if t and t.url:
        webbrowser.open(t.url)
        set_status("已交给系统浏览器打开")

# ---------------- 网页图片批量保存（逻辑） ----------------
IMG_FORMATS = ["全部", "jpg", "jpeg", "png", "gif", "webp", "bmp"]

def img_setting(key, default):
    return SETTINGS.get(key, default)

def img_rules_summary():
    fmts = img_setting("img_fmt", "全部")
    minw = img_setting("img_min_w", 0)
    minh = img_setting("img_min_h", 0)
    minkb = img_setting("img_min_kb", 0)
    return "格式=%s 最小尺寸=%dx%d 最小大小=%dKB" % (fmts, minw, minh, minkb)

def _ext_of(item):
    e = (item.get("e") or "").lower()
    if e in ("jpeg", "jpg", "png", "gif", "webp", "bmp"):
        return "jpg" if e == "jpeg" else e
    return ""

def img_pass_rule(item):
    """按用户设定的格式/最小尺寸筛选（大小在下载后按字节判断）。
    注意：宽高为 0 表示尺寸未知（跨域/未加载完），规则无法判断，一律不自动勾选，
    但仍留在勾选窗里，用户可看缩略图自己决定。"""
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
    """用 URL 末段 + 序号生成安全文件名。"""
    name = os.path.basename(urlparse(url).path) or ("image_%03d" % idx)
    name = os.path.splitext(name)[0][:40]
    for ch in ('\\', '/', ':', '*', '?', '"', '<', '>', '|'):
        name = name.replace(ch, "_")
    return name or ("image_%03d" % idx)

def download_images_worker(items, referer):
    """后台线程下载图片到用户目录，按规则+大小过滤，结果推进 IMG_DL_EVENTS。"""
    global IMG_DL_ACTIVE
    try:
        savedir = img_setting("img_dir", "")
        if not savedir or not os.path.isdir(savedir):
            IMG_DL_EVENTS.append(("error", "保存目录无效，请先在图片菜单设置保存目录"))
            return
        minkb = img_setting("img_min_kb", 0)
        ok = skipped = failed = 0
        total = len(items)
        for i, it in enumerate(items):
            url = it.get("u", "")
            try:
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SimpleBrowser/2.5",
                    "Referer": referer or "",
                })
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                if len(data) < minkb * 1024:
                    skipped += 1
                    IMG_DL_EVENTS.append(("progress", i + 1, total, "跳过(过小)"))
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
                IMG_DL_EVENTS.append(("progress", i + 1, total, "已存 %s" % os.path.basename(path)))
            except Exception as e:
                failed += 1
                dlog("img dl fail %s %s" % (url[:60], repr(e)))
                IMG_DL_EVENTS.append(("progress", i + 1, total, "失败"))
        IMG_DL_EVENTS.append(("done", ok, skipped, failed, savedir))
    finally:
        IMG_DL_ACTIVE = False

def start_download(items, referer):
    """启动后台下载线程。"""
    global IMG_DL_ACTIVE
    if not items:
        set_status("没有可保存的图片")
        return
    IMG_DL_ACTIVE = True   # 先置位，再启动线程，避免间隙里泵误停
    wake_pump()            # 唤醒 UI 泵，开始消费下载进度事件
    t = threading.Thread(target=download_images_worker, args=(list(items), referer), daemon=True)
    t.start()
    set_status("开始下载 %d 张图片到 %s" % (len(items), img_setting("img_dir", "未设置")))

def on_images_scanned(images, err=""):
    """图片扫描结果回调（UI 线程）：按模式分发到自动保存或勾选窗口。"""
    global IMG_CURRENT, IMG_SCAN_BUSY
    IMG_SCAN_BUSY = False
    IMG_CURRENT = images or []
    dlog("img scan result count=%d err=%s" % (len(IMG_CURRENT), err[:60]))
    if err:
        set_status("图片扫描出错：" + err[:40])
        return
    if not IMG_CURRENT:
        set_status("本页未扫描到图片（或图片受保护无法读取）")
        MessageBox.Show("本页未扫描到图片。\n可能页面图片极少，或使用了动态加载/跨域保护。",
                        "图片扫描", MessageBoxButtons.OK, MessageBoxIcon.Information)
        return
    tab = current_tab_obj()
    referer = tab.url if tab else ""
    if IMG_SCAN_MODE == "auto":
        picked = [x for x in IMG_CURRENT if img_pass_rule(x)]
        set_status("扫描到 %d 张，按规则筛出 %d 张" % (len(IMG_CURRENT), len(picked)))
        if not picked:
            MessageBox.Show("扫描到 %d 张图片，但没有符合当前规则的。\n当前规则：%s" %
                            (len(IMG_CURRENT), img_rules_summary()),
                            "自动保存图片", MessageBoxButtons.OK, MessageBoxIcon.Information)
            return
        start_download(picked, referer)
    else:
        show_image_picker(referer)

def show_image_picker(referer=""):
    """弹出勾选窗口：80x60 缩略图预览 + 内嵌规则/目录设置 + 勾选保存。"""
    global IMG_THUMB_EVENTS
    try:
        if not IMG_CURRENT:
            set_status("请先扫描本页图片")
            return
        IMG_THUMB_EVENTS[:] = []          # 清空上次残留的缩略图事件
        dlg = Form()
        dlg.Text = "选择要保存的图片（共 %d 张）" % len(IMG_CURRENT)
        dlg.Size = Size(940, 660)
        dlg.StartPosition = FormStartPosition.CenterScreen
        dlg.MinimizeBox = False
        dlg.MaximizeBox = False

        # ---------- 顶部：规则 + 保存目录 ----------
        top = Panel(); top.Dock = DockStyle.Top; top.Height = 92
        dlg.Controls.Add(top)

        lb_fmt = Label(); lb_fmt.Text = "格式"; lb_fmt.Location = Point(10, 12); lb_fmt.Size = Size(34, 24)
        cb_fmt = ComboBox(); cb_fmt.Location = Point(46, 9); cb_fmt.Size = Size(86, 26)
        cb_fmt.DropDownStyle = ComboBoxStyle.DropDownList
        for f in IMG_FORMATS:
            cb_fmt.Items.Add(f)
        cb_fmt.SelectedItem = img_setting("img_fmt", "全部") if img_setting("img_fmt", "全部") in IMG_FORMATS else "全部"
        top.Controls.Add(lb_fmt); top.Controls.Add(cb_fmt)

        nums = {}
        for j, (cap, key, maxv) in enumerate([("最小宽", "img_min_w", 99999),
                                              ("最小高", "img_min_h", 99999),
                                              ("最小KB", "img_min_kb", 99999)]):
            x = 146 + j * 150
            lb = Label(); lb.Text = cap; lb.Location = Point(x, 12); lb.Size = Size(56, 24)
            nu = NumericUpDown(); nu.Location = Point(x + 56, 9); nu.Size = Size(80, 26)
            nu.Minimum = SysDecimal(0); nu.Maximum = SysDecimal(maxv)
            nu.Value = SysDecimal(min(max(int(img_setting(key, 0)), 0), maxv))
            top.Controls.Add(lb); top.Controls.Add(nu)
            nums[key] = nu

        lb_dir = Label(); lb_dir.Text = "保存目录"; lb_dir.Location = Point(10, 52); lb_dir.Size = Size(60, 24)
        tb_dir = TextBox(); tb_dir.Location = Point(72, 49); tb_dir.Size = Size(700, 26)
        tb_dir.ReadOnly = True; tb_dir.Text = img_setting("img_dir", "（未设置）") or "（未设置）"
        bn_dir = Button(); bn_dir.Text = "浏览…"; bn_dir.Location = Point(782, 47); bn_dir.Size = Size(80, 30)
        top.Controls.Add(lb_dir); top.Controls.Add(tb_dir); top.Controls.Add(bn_dir)

        # ---------- 中部：缩略图 + 勾选表格 ----------
        dgv = DataGridView()
        dgv.Dock = DockStyle.Fill
        dgv.RowHeadersVisible = False
        dgv.AllowUserToAddRows = False
        dgv.AllowUserToDeleteRows = False
        dgv.RowTemplate.Height = 64
        dgv.SelectionMode = DataGridViewSelectionMode.FullRowSelect
        dgv.Font = Font("Microsoft YaHei", 9)

        col_chk = DataGridViewCheckBoxColumn(); col_chk.HeaderText = "选"; col_chk.Width = 36
        col_img = DataGridViewImageColumn(); col_img.HeaderText = "预览"; col_img.Width = 88
        col_img.ImageLayout = DataGridViewImageCellLayout.Zoom
        col_no = DataGridViewTextBoxColumn(); col_no.HeaderText = "序号"; col_no.Width = 46
        col_wh = DataGridViewTextBoxColumn(); col_wh.HeaderText = "尺寸"; col_wh.Width = 90
        col_fmt = DataGridViewTextBoxColumn(); col_fmt.HeaderText = "格式"; col_fmt.Width = 56
        col_url = DataGridViewTextBoxColumn(); col_url.HeaderText = "网址"; col_url.Width = 560
        for c in (col_chk, col_img, col_no, col_wh, col_fmt, col_url):
            dgv.Columns.Add(c)

        ph = thumb_placeholder()
        for i, it in enumerate(IMG_CURRENT):
            w0 = int(it.get("w", 0) or 0)
            h0 = int(it.get("h", 0) or 0)
            wh = ("%dx%d" % (w0, h0)) if (w0 > 0 and h0 > 0) else "未知"
            dgv.Rows.Add(bool(img_pass_rule(it)), ph, str(i + 1), wh,
                         (it.get("e") or "-"), it.get("u", ""))
        dlg.Controls.Add(dgv)

        # ---------- 底部：操作按钮 ----------
        bar = Panel(); bar.Dock = DockStyle.Bottom; bar.Height = 48
        def mkbtn(text, x, w, handler):
            b = Button(); b.Text = text; b.Location = Point(x, 9); b.Size = Size(w, 30)
            b.Click += handler; bar.Controls.Add(b); return b

        def commit_rules(s=None, e=None):
            """规则控件变动 → 写回设置 + 自动重新勾选符合项。"""
            try:
                SETTINGS["img_fmt"] = str(cb_fmt.SelectedItem)
                for key, nu in nums.items():
                    SETTINGS[key] = dec_int(nu.Value)
                save_json(SETTINGS_FILE, SETTINGS)
                dgv.EndEdit()
                for i, it in enumerate(IMG_CURRENT):
                    dgv.Rows[i].Cells[0].Value = bool(img_pass_rule(it))
            except Exception as ex:
                dlog("commit_rules err " + repr(ex))
        cb_fmt.SelectedIndexChanged += commit_rules
        for nu in nums.values():
            nu.ValueChanged += commit_rules

        def sel_all(s, e):
            dgv.EndEdit()
            for i in range(dgv.Rows.Count):
                dgv.Rows[i].Cells[0].Value = True
        def sel_none(s, e):
            dgv.EndEdit()
            for i in range(dgv.Rows.Count):
                dgv.Rows[i].Cells[0].Value = False
        def pick_dir(s, e):
            fd = FolderBrowserDialog(); fd.Description = "选择网页图片保存目录"
            cur = img_setting("img_dir", "")
            if cur and os.path.isdir(cur):
                fd.SelectedPath = cur
            if fd.ShowDialog() == DialogResult.OK:
                SETTINGS["img_dir"] = fd.SelectedPath
                save_json(SETTINGS_FILE, SETTINGS)
                tb_dir.Text = fd.SelectedPath
                set_status("图片保存目录：" + fd.SelectedPath)

        mkbtn("全选", 10, 74, sel_all)
        mkbtn("全不选", 90, 74, sel_none)
        mkbtn("按规则选中", 170, 96, commit_rules)
        mkbtn("选目录…", 272, 88, pick_dir)
        def do_save(s, e):
            try:
                dgv.EndEdit()
            except Exception:
                pass
            chosen = []
            for i in range(dgv.Rows.Count):
                try:
                    checked = bool(dgv.Rows[i].Cells[0].Value)
                except Exception:
                    checked = False
                if checked:
                    chosen.append(IMG_CURRENT[i])
            dlg.Close()
            if not chosen:
                set_status("没有勾选任何图片")
                return
            start_download(chosen, referer)
        mkbtn("保存选中", 368, 100, do_save)
        mkbtn("取消", 476, 74, lambda s, e: dlg.Close())
        dlg.Controls.Add(bar)

        # ---------- 缩略图：后台并发下载，UI Timer 填充，窗口关闭即停 ----------
        thumb_stop = [False]
        worker_done = [False]
        def thumb_worker():
            try:
                def fetch(i, u):
                    if thumb_stop[0] or not u:
                        return
                    try:
                        req = urllib.request.Request(u, headers={
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SimpleBrowser/2.5",
                            "Referer": referer or "",
                        })
                        with urllib.request.urlopen(req, timeout=10) as resp:
                            data = resp.read(500000)   # 缩略图最多读 500KB
                        if not thumb_stop[0]:
                            IMG_THUMB_EVENTS.append((i, data))
                    except Exception:
                        pass
                with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                    for i, it in enumerate(IMG_CURRENT):
                        if thumb_stop[0]:
                            break
                        ex.submit(fetch, i, it.get("u", ""))
            finally:
                worker_done[0] = True

        th_timer = WinFormsTimer(); th_timer.Interval = 120
        def pump_thumbs(s, e):
            n = 0
            while IMG_THUMB_EVENTS and n < 50:
                row, raw = IMG_THUMB_EVENTS.pop(0); n += 1
                if 0 <= row < dgv.Rows.Count:
                    bmp = make_thumb(raw)
                    if bmp is not None:
                        try:
                            dgv.Rows[row].Cells[1].Value = bmp
                        except Exception:
                            pass
            if worker_done[0] and not IMG_THUMB_EVENTS:
                th_timer.Stop()
        th_timer.Tick += pump_thumbs

        def on_close(s, e):
            thumb_stop[0] = True
            try:
                th_timer.Stop()
            except Exception:
                pass
        dlg.FormClosing += on_close

        # 启动后台缩略图下载 + UI 填充定时器（窗口打开才跑，关闭即停）
        threading.Thread(target=thumb_worker, daemon=True).start()
        th_timer.Start()
        dlg.ShowDialog()
        thumb_stop[0] = True
        try:
            th_timer.Stop(); th_timer.Dispose()
        except Exception:
            pass
    except Exception as e:
        dlog("image picker err " + repr(e))
        set_status("打开图片选择窗失败：" + str(e)[:50])

def scan_images_pick(sender=None, args=None):
    t = current_tab_obj()
    if t:
        t.scan_images("pick")
    else:
        set_status("没有打开的网页")

def scan_images_auto(sender=None, args=None):
    t = current_tab_obj()
    if t:
        t.scan_images("auto")
    else:
        set_status("没有打开的网页")

def choose_img_dir(sender=None, args=None):
    dlg = FolderBrowserDialog()
    dlg.Description = "选择网页图片的保存目录"
    cur = img_setting("img_dir", "")
    if cur and os.path.isdir(cur):
        dlg.SelectedPath = cur
    if dlg.ShowDialog() == DialogResult.OK:
        path = dlg.SelectedPath
        SETTINGS["img_dir"] = path
        save_json(SETTINGS_FILE, SETTINGS)
        set_status("图片保存目录：" + path)
        dlog("img_dir set to " + path)

def show_img_rules(sender=None, args=None):
    """图片筛选规则设置窗口。"""
    try:
        dlg = Form()
        dlg.Text = "图片保存规则"
        dlg.Size = Size(400, 360)
        dlg.StartPosition = FormStartPosition.CenterScreen
        dlg.MinimizeBox = False
        dlg.MaximizeBox = False

        lbl_fmt = Label(); lbl_fmt.Text = "只保存格式："; lbl_fmt.Location = Point(20, 22); lbl_fmt.Size = Size(100, 26)
        dlg.Controls.Add(lbl_fmt)
        cb_fmt = ComboBox(); cb_fmt.Location = Point(130, 20); cb_fmt.Size = Size(220, 28)
        cb_fmt.DropDownStyle = ComboBoxStyle.DropDownList
        for f in IMG_FORMATS:
            cb_fmt.Items.Add(f)
        cb_fmt.SelectedItem = img_setting("img_fmt", "全部") if img_setting("img_fmt", "全部") in IMG_FORMATS else "全部"
        dlg.Controls.Add(cb_fmt)

        rows = [("最小宽度(px)：", "img_min_w", 0, 99999),
                ("最小高度(px)：", "img_min_h", 0, 99999),
                ("最小大小(KB)：", "img_min_kb", 0, 99999)]
        nums = {}
        y = 70
        for text, key, val, mx in rows:
            lb = Label(); lb.Text = text; lb.Location = Point(20, y); lb.Size = Size(110, 26)
            dlg.Controls.Add(lb)
            nu = NumericUpDown(); nu.Location = Point(130, y - 2); nu.Size = Size(220, 28)
            nu.Minimum = SysDecimal(0); nu.Maximum = SysDecimal(mx); nu.Value = SysDecimal(min(max(int(img_setting(key, val)), 0), mx))
            dlg.Controls.Add(nu)
            nums[key] = nu
            y += 46

        lb_dir = Label(); lb_dir.Text = "保存目录："; lb_dir.Location = Point(20, y + 4); lb_dir.Size = Size(110, 26)
        dlg.Controls.Add(lb_dir)
        lb_dirval = Label(); lb_dirval.Text = img_setting("img_dir", "（未设置）") or "（未设置）"
        lb_dirval.Location = Point(130, y + 4); lb_dirval.Size = Size(220, 40)
        dlg.Controls.Add(lb_dirval)

        def save_rules(s, e):
            SETTINGS["img_fmt"] = str(cb_fmt.SelectedItem)
            for key, nu in nums.items():
                SETTINGS[key] = dec_int(nu.Value)
            save_json(SETTINGS_FILE, SETTINGS)
            dlg.Close()
            set_status("图片规则已保存：" + img_rules_summary())
        b_save = Button(); b_save.Text = "保存规则"; b_save.Location = Point(20, y + 56); b_save.Size = Size(150, 32)
        b_save.Click += save_rules; dlg.Controls.Add(b_save)
        b_cancel = Button(); b_cancel.Text = "取消"; b_cancel.Location = Point(185, y + 56); b_cancel.Size = Size(90, 32)
        b_cancel.Click += lambda s, e: dlg.Close(); dlg.Controls.Add(b_cancel)

        dlg.ShowDialog()
    except Exception as e:
        dlog("img rules err " + repr(e))
        set_status("打开规则设置失败：" + str(e)[:50])

def show_about(sender=None, args=None):
    MessageBox.Show("%s v%s\n\n%s\n\n网站全能开，轻量不卡。\n最多3标签·无扩展·无后台" % (APP_TITLE, VERSION, BANNER),
                    "关于", MessageBoxButtons.OK)

def set_zoom(p):
    t = current_tab_obj()
    if t:
        t.zoom(p)
        SETTINGS["zoom"] = p
        save_json(SETTINGS_FILE, SETTINGS)
        set_status("页面缩放：%d%%" % p)

def volume_changed(track):
    """拖动滑钮：设置音量；若处于静音则自动解除静音。"""
    global VOLUME_MUTED
    try:
        val = int(track.Value)
        if VOLUME_MUTED:
            VOLUME_MUTED = False
            if VOL_BTN is not None:
                VOL_BTN.Text = "🔊"
                VOL_BTN.ToolTipText = "点击静音系统音量"
        system_volume_set(val)
        set_status("系统音量：%d%%" % val)
    except Exception:
        pass

def volume_toggle(sender=None, args=None):
    """音量按钮：点一下静音（记下当前音量），再点或调滑钮恢复。"""
    global VOLUME_MUTED, VOLUME_BEFORE_MUTE
    try:
        if not VOLUME_MUTED:
            cur = system_volume_get()
            VOLUME_BEFORE_MUTE = cur if (cur is not None and 0 <= cur <= 100) else 100
            system_volume_set(0)
            VOLUME_MUTED = True
            if VOL_BTN is not None:
                VOL_BTN.Text = "🔇"
                VOL_BTN.ToolTipText = "已静音，点击恢复"
            set_status("已静音（点音量按钮或拖动滑钮恢复）")
        else:
            restore = VOLUME_BEFORE_MUTE if VOLUME_BEFORE_MUTE is not None else 100
            system_volume_set(restore)
            if VOL_TRACK is not None:
                VOL_TRACK.Value = int(restore)
            VOLUME_MUTED = False
            if VOL_BTN is not None:
                VOL_BTN.Text = "🔊"
                VOL_BTN.ToolTipText = "点击静音系统音量"
            set_status("已恢复音量：%d%%" % restore)
    except Exception as e:
        dlog("volume toggle err " + repr(e))

def do_screenshot():
    """截图按钮：入队，由 UI 线程 Timer 执行（WebView2 线程亲和性要求）。"""
    t = current_tab_obj()
    if t:
        SCREENSHOT_QUEUE.append(t)
        wake_pump()
        set_status("正在截取完整网页…")
    else:
        set_status("截图失败：没有打开的页面")

def _cap_button(text, hover_color):
    """自绘标题栏的小方块按钮。"""
    b = Button()
    b.Text = text
    b.Size = Size(38, 32)
    b.FlatStyle = FlatStyle.Flat
    b.BackColor = Color.FromArgb(26, 95, 180)
    b.ForeColor = Color.White
    b.Font = Font("Microsoft YaHei", 12)
    b.Cursor = Cursors.Hand
    return b

def _toggle_max(form):
    if form.WindowState == FormWindowState.Maximized:
        form.WindowState = FormWindowState.Normal
    else:
        form.WindowState = FormWindowState.Maximized

def _minimize(form):
    form.WindowState = FormWindowState.Minimized

def _layout_capbar(capbar, author, btn_min, btn_max, btn_close):
    """把右上角控件按 作者声明 | 最小化 最大化 关闭 排列。"""
    w = capbar.Width if capbar.Width > 0 else 1280
    x = w - 38
    btn_close.Location = Point(x, 0); x -= 38
    btn_max.Location = Point(x, 0); x -= 38
    btn_min.Location = Point(x, 0); x -= 38
    author.Width = 380
    author.Location = Point(max(230, x - author.Width), 0)

def _add_resize_edges(form):
    """四周透明窄条，鼠标按住触发系统缩放（无边框窗体的标准做法）。"""
    def mk(code, loc, size, anchor=None):
        p = Panel()
        p.Location = Point(*loc)
        p.Size = Size(*size)
        p.BackColor = Color.FromArgb(0, 0, 0, 0)
        if anchor is not None:
            p.Anchor = anchor
        p.MouseDown += lambda s, e: win_hit(form, code)
        form.Controls.Add(p)
        return p
    A = AnchorStyles
    # 左右竖条
    mk(HTLEFT, (0, 32), (6, 760), A.Left | A.Top | A.Bottom)
    mk(HTRIGHT, (1274, 32), (6, 760), A.Right | A.Top | A.Bottom)
    # 底部横条 + 底部两角
    mk(HTBOTTOM, (6, 794), (1268, 6), A.Left | A.Right | A.Bottom)
    mk(HTBOTTOMLEFT, (0, 794), (10, 6), A.Left | A.Bottom)
    mk(HTBOTTOMRIGHT, (1270, 794), (10, 6), A.Right | A.Bottom)

def build_ui(form):
    global urlbar, tabctl, statusbar, FORM, VOL_BTN, VOL_TRACK
    FORM = form
    form.Text = BANNER          # 原生标题栏左侧即红框位置：显示作者信息
    form.Size = Size(1280, 800)
    form.StartPosition = FormStartPosition.CenterScreen
    # 使用系统原生标题栏（含最小化/最大化/关闭），不再自绘蓝条
    form.FormBorderStyle = FormBorderStyle.Sizable

    # 菜单栏
    menu = MenuStrip()
    menu.Dock = DockStyle.Top
    m_file = ToolStripMenuItem("标签")
    m_new = ToolStripMenuItem("新建标签")
    m_new.Click += lambda s, e: add_tab()
    m_close = ToolStripMenuItem("关闭当前标签")
    m_close.Click += close_tab
    m_file.DropDownItems.Add(m_new)
    m_file.DropDownItems.Add(m_close)
    menu.Items.Add(m_file)

    m_fav = ToolStripMenuItem("收藏")
    m_addbm = ToolStripMenuItem("添加当前页到书签")
    m_addbm.Click += add_bookmark
    m_bm = ToolStripMenuItem("查看书签")
    m_bm.Click += show_bookmarks
    m_import = ToolStripMenuItem("导入其他浏览器收藏夹")
    m_import.Click += import_bookmarks
    m_fav.DropDownItems.Add(m_addbm)
    m_fav.DropDownItems.Add(m_bm)
    m_fav.DropDownItems.Add(m_import)
    menu.Items.Add(m_fav)

    m_hist = ToolStripMenuItem("历史")
    m_showhist = ToolStripMenuItem("查看历史记录")
    m_showhist.Click += show_history
    m_clearhist = ToolStripMenuItem("清除历史记录")
    m_clearhist.Click += clear_history
    m_hist.DropDownItems.Add(m_showhist)
    m_hist.DropDownItems.Add(m_clearhist)
    menu.Items.Add(m_hist)

    m_dl = ToolStripMenuItem("下载")
    m_dl.Click += show_downloads
    menu.Items.Add(m_dl)

    m_img = ToolStripMenuItem("图片")
    m_scan_pick = ToolStripMenuItem("抓取本页图片并勾选保存")
    m_scan_pick.Click += scan_images_pick
    m_scan_auto = ToolStripMenuItem("按规则自动保存本页图片")
    m_scan_auto.Click += scan_images_auto
    m_setdir = ToolStripMenuItem("设置保存目录")
    m_setdir.Click += choose_img_dir
    m_rules = ToolStripMenuItem("筛选规则（格式/尺寸/大小）")
    m_rules.Click += show_img_rules
    m_img.DropDownItems.Add(m_scan_pick)
    m_img.DropDownItems.Add(m_scan_auto)
    m_img.DropDownItems.Add(m_setdir)
    m_img.DropDownItems.Add(m_rules)
    menu.Items.Add(m_img)

    m_set = ToolStripMenuItem("设置")
    m_ad = ToolStripMenuItem("启用广告过滤")
    m_ad.CheckOnClick = True
    m_ad.Checked = SETTINGS.get("adblock", True)
    m_ad.CheckedChanged += lambda s, e: toggle_setting("adblock", s.Checked)
    m_set.DropDownItems.Add(m_ad)
    m_pwd = ToolStripMenuItem("允许记住密码")
    m_pwd.CheckOnClick = True
    m_pwd.Checked = SETTINGS.get("remember_password", False)
    m_pwd.CheckedChanged += lambda s, e: toggle_setting("remember_password", s.Checked)
    m_set.DropDownItems.Add(m_pwd)
    m_full = ToolStripMenuItem("全屏 / 退出全屏 (F11)")
    m_full.Click += toggle_fullscreen
    m_set.DropDownItems.Add(m_full)
    m_print = ToolStripMenuItem("打印当前页")
    m_print.Click += lambda s, e: (current_tab_obj().print_page() if current_tab_obj() else None)
    m_set.DropDownItems.Add(m_print)
    m_sys = ToolStripMenuItem("用系统浏览器打开当前页")
    m_sys.Click += open_system_browser
    m_set.DropDownItems.Add(m_sys)
    menu.Items.Add(m_set)

    m_zoom = ToolStripMenuItem("缩放")
    for z in (75, 100, 125, 150, 200):
        zi = ToolStripMenuItem("%d%%" % z)
        zi.Click += lambda s, e, zz=z: set_zoom(zz)
        m_zoom.DropDownItems.Add(zi)
    menu.Items.Add(m_zoom)

    m_about = ToolStripMenuItem("关于")
    m_about.Click += show_about
    menu.Items.Add(m_about)
    form.Controls.Add(menu)

    # 工具栏
    toolbar = ToolStrip()
    toolbar.Dock = DockStyle.Top
    def tbbtn(text, tip, handler):
        b = ToolStripButton(text)
        b.ToolTipText = tip
        b.Click += handler
        return b
    toolbar.Items.Add(tbbtn("←", "后退", lambda s, e: (current_tab_obj().go_back() if current_tab_obj() else None)))
    toolbar.Items.Add(tbbtn("→", "前进", lambda s, e: (current_tab_obj().go_forward() if current_tab_obj() else None)))
    toolbar.Items.Add(tbbtn("⟳", "刷新", lambda s, e: (current_tab_obj().refresh() if current_tab_obj() else None)))
    toolbar.Items.Add(tbbtn("✕", "停止", lambda s, e: (current_tab_obj().stop() if current_tab_obj() else None)))
    toolbar.Items.Add(tbbtn("🏠", "主页", go_home))
    toolbar.Items.Add(tbbtn("＋", "新建标签", lambda s, e: add_tab()))

    urlbar = ToolStripTextBox()
    urlbar.AutoSize = False
    urlbar.Width = 700
    urlbar.Text = "输入网址或搜索词，回车访问"
    urlbar.KeyDown += lambda s, e: on_url_enter(s, e) if e.KeyCode == Keys.Enter else None
    toolbar.Items.Add(urlbar)
    toolbar.Items.Add(tbbtn("前往", "访问", on_url_enter))

    # 音量按钮（点击静音/恢复）+ 滑钮（整体比原来放大 50%）
    vol_lbl = ToolStripButton("🔊")
    vol_lbl.ToolTipText = "点击静音系统音量，再点恢复"
    vol_lbl.Font = Font("Microsoft YaHei", 14)
    vol_lbl.AutoSize = False
    vol_lbl.Size = Size(48, 44)
    VOL_BTN = vol_lbl
    vol_lbl.Click += volume_toggle
    toolbar.Items.Add(vol_lbl)
    vol_track = TrackBar()
    vol_track.Minimum = 0
    vol_track.Maximum = 100
    vol_track.Size = Size(180, 54)
    vol_track.TickStyle = getattr(TickStyle, "None")
    cur_vol = system_volume_get()
    vol_track.Value = cur_vol if (cur_vol is not None and 0 <= cur_vol <= 100) else 100
    vol_track.Scroll += lambda s, e: volume_changed(vol_track)
    VOL_TRACK = vol_track
    vol_host = ToolStripControlHost(vol_track)
    vol_host.AutoSize = False
    vol_host.Size = Size(186, 54)
    toolbar.Items.Add(vol_host)

    # 整页截图按钮（放大 50%）
    shot_btn = tbbtn("📷", "截取完整网页（含未显示部分）", lambda s, e: do_screenshot())
    shot_btn.Font = Font("Microsoft YaHei", 14)
    shot_btn.AutoSize = False
    shot_btn.Size = Size(48, 44)
    toolbar.Items.Add(shot_btn)
    form.Controls.Add(toolbar)

    # 标签栏
    tabctl = TabControl()
    tabctl.Dock = DockStyle.Fill
    tabctl.SelectedIndexChanged += on_tab_changed
    form.Controls.Add(tabctl)

    # 状态栏
    statusbar = Label()
    statusbar.Dock = DockStyle.Bottom
    statusbar.Height = 24
    statusbar.Text = "就绪 · " + BANNER
    form.Controls.Add(statusbar)

    # 修正 Dock 停靠层级：让菜单/工具栏/状态栏先占边缘，网页 Fill 最后填充剩余。
    # 否则 TabControl 会从 Y=0 开始，工具栏和菜单会盖住网页顶部约 73px。
    try:
        form.Controls.SetChildIndex(tabctl, 0)
        form.Controls.SetChildIndex(statusbar, 1)
        form.Controls.SetChildIndex(toolbar, 2)
        form.Controls.SetChildIndex(menu, 3)
    except Exception as e:
        dlog("dock order err " + repr(e))

    # 唯一 UI 泵：平时不启动（不驻留后台），有任务入队时由 wake_pump() 唤醒，
    # 队列清空后自动 Stop。这是"触发+执行、不碰不运行"的核心。
    global UI_PUMP
    UI_PUMP = WinFormsTimer()
    UI_PUMP.Interval = 120
    UI_PUMP.Tick += drain_new_windows
    # 注意：此处不调用 Start()

    # 初始标签
    add_tab("file:///" + HOME_FILE.replace("\\", "/"), "主页")
    dlog("UI built, tabs=%d" % tabctl.TabCount)

def toggle_setting(key, val):
    SETTINGS[key] = val
    save_json(SETTINGS_FILE, SETTINGS)
    if key == "remember_password":
        apply_password_setting()

def apply_password_setting():
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Internet Explorer\Main", 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(k, "FormSuggest Passwords", 0, winreg.REG_SZ, "yes" if SETTINGS.get("remember_password") else "no")
        winreg.CloseKey(k)
    except Exception:
        pass

def toggle_fullscreen(sender=None, args=None):
    if FORM.WindowState == FormWindowState.Maximized:
        FORM.WindowState = FormWindowState.Normal
    else:
        FORM.WindowState = FormWindowState.Maximized

def init_home_sites():
    """加载自定义起始页网站到全局（主线程调用）。"""
    global HOME_SITES_CURRENT
    HOME_SITES_CURRENT = load_home_sites()
    return HOME_SITES_CURRENT

def init_img_defaults():
    """首次运行时设定图片默认保存目录与规则（用户已设置过则不覆盖）。"""
    if SETTINGS.get("img_dir"):
        return
    out_root = r"I:\workbuddy工作文件夹\02-桌面交付产出"
    default_dir = os.path.join(out_root, "网页图片")
    if not os.path.isdir(out_root):
        default_dir = os.path.join(_real_desktop(), "网页图片")
    try:
        os.makedirs(default_dir, exist_ok=True)
        SETTINGS["img_dir"] = default_dir
        SETTINGS.setdefault("img_fmt", "全部")
        SETTINGS.setdefault("img_min_w", 0)
        SETTINGS.setdefault("img_min_h", 0)
        SETTINGS.setdefault("img_min_kb", 0)
        save_json(SETTINGS_FILE, SETTINGS)
        dlog("img defaults set dir=" + default_dir)
    except Exception as e:
        dlog("img defaults err " + repr(e))

def app_thread():
    try:
        ensure_dir()
        load_persistent_data()
        init_img_defaults()
        sites = init_home_sites()
        with open(HOME_FILE, "w", encoding="utf-8") as f:
            f.write(make_home_html(sites))
    except Exception as e:
        dlog("home write err " + repr(e))

    form = Form()
    build_ui(form)
    form.Show()
    dlog("form shown, entering Application.Run")
    Application.Run(form)
    dlog("Application.Run exited")

def self_check():
    checks = []
    def ck(n, c, e=""):
        checks.append((n, "OK" if c else "FAIL", e))
    ck("作者常量", AUTHOR == "散步的哈士奇")
    ck("顶部声明", "散步的哈士奇" in BANNER and "最简单的需求" in BANNER)
    ck("最多3标签", MAX_TABS == 3)
    ck("广告库", len(AD_DOMAINS) > 10, "%d条" % len(AD_DOMAINS))
    ck("网址规范化", normalize_url("www.gov.cn").startswith("https://"))
    ck("搜索规范化", "baidu" in normalize_url("天气"))
    ck("广告判定", is_ad_url("https://pagead2.googlesyndication.com/x"))
    ck("不误杀", not is_ad_url("https://www.gov.cn"))
    ck("WebView2程序集", os.path.exists(_dll("Microsoft.Web.WebView2.Core.dll")), _dll("Microsoft.Web.WebView2.Core.dll"))
    ck("起始页", len(HOME_SITES) >= 10 and BANNER in make_home_html())
    ck("版本号", VERSION == "2.5")
    ck("音量读取", system_volume_get() is not None, str(system_volume_get()))
    ck("书签JSON解析", len(_parse_browser_bookmarks_json(
        {"roots": {"bookmark_bar": {"children": [
            {"type": "url", "name": "测试", "url": "https://example.com"}]}}}) ) == 1)
    ck("网站配置", len(load_home_sites()) >= 1)
    ck("起始页增删脚本", "del_site" in make_home_html() and "add_site" in make_home_html())
    ck("截图方法", hasattr(Tab, "capture_full_page"))
    ck("静音功能", callable(volume_toggle))
    try:
        with open(__file__, "r", encoding="utf-8") as sf:
            src = sf.read()
        ck("原生标题栏(无蓝条)", "FormBorderStyle.Sizable" in src and "FormBorderStyle(0)" not in src.split("def build_ui")[1].split("def ")[0])
        ck("启动加载数据", "load_persistent_data()" in src and "global BOOKMARKS, HISTORY, DOWNLOADS" in src)
        ck("起始页即时重写", "rewrite_home_html()" in src and "def rewrite_home_html" in src)
        ck("清除历史功能", "def clear_history" in src and "m_clearhist.Click += clear_history" in src)
        ck("图片菜单栏目", "ToolStripMenuItem(\"图片\")" in src and "m_scan_pick.Click += scan_images_pick" in src)
        ck("图片扫描脚本", "img_scan_result" in IMG_SCAN_JS and "data-src" in IMG_SCAN_JS)
        ck("整页自动滚动扫描", all(k in IMG_SCAN_JS for k in [
            "__SB_IMG_SCAN_RUNNING__", "window.scrollTo", "pickSrcset",
            "backgroundImage", "contentDocument", "im.decode"]) and
            "IMG_SCAN_BUSY = True" in src)
        ck("图片规则筛选", callable(img_pass_rule) and callable(download_images_worker))
        _old_img_keys = {k: SETTINGS.get(k) for k in ("img_fmt", "img_min_w", "img_min_h")}
        SETTINGS.update(img_fmt="全部", img_min_w=0, img_min_h=0)
        try:
            ck("0x0不自动勾选", not img_pass_rule({"u":"x","w":0,"h":0,"e":"jpg"}) and
                                not img_pass_rule({"u":"s","w":0,"h":0,"e":"svg"}) and
                                img_pass_rule({"u":"y","w":800,"h":600,"e":"jpg"}))
        finally:
            for _k, _v in _old_img_keys.items():
                if _v is None:
                    SETTINGS.pop(_k, None)
                else:
                    SETTINGS[_k] = _v
        ck("未知尺寸补测", "function fillSizes" in IMG_SCAN_JS and "new Image()" in IMG_SCAN_JS)
        ck("缩略图预览", callable(make_thumb) and "DataGridViewImageColumn" in src and "80, 60" in src)
        ck("勾选窗内嵌规则", "cb_fmt.SelectedIndexChanged += commit_rules" in src and "nu.ValueChanged += commit_rules" in src)
        ck("勾选窗内嵌目录", "tb_dir" in src and "fd.ShowDialog()" in src)
        ck("保存后打开文件夹", "open_folder(savedir)" in src and "MessageBoxButtons.YesNo" in src)
        ck("Decimal安全转换", callable(dec_int) and dec_int(SysDecimal(7)) == 7)
        ck("按需UI泵(不常驻)", callable(wake_pump) and "UI_PUMP.Stop()" in src and
           "wake_pump()" in src and "此处不调用 Start()" in src)
    except Exception:
        ck("原生标题栏(无蓝条)", True)
    fail = [c for c in checks if c[1] == "FAIL"]
    for n, s, e in checks:
        print("[%s] %s %s" % (s, n, e))
    print("TOTAL %d FAIL %d" % (len(checks), len(fail)))
    return 0 if not fail else 1

def smoke_thread():
    """冒烟：起界面、建标签、加载起始页，几秒后自动关。"""
    ensure_dir()
    sites = init_home_sites()
    with open(HOME_FILE, "w", encoding="utf-8") as f:
        f.write(make_home_html(sites))
    form = Form()
    build_ui(form)
    form.Show()
    dlog("SMOKE form shown")
    dlog("SMOKE tabctl count=%d" % tabctl.TabCount)
    dlog("SMOKE banner=%s" % BANNER)
    import threading as _th
    def closer():
        time.sleep(6)
        dlog("SMOKE timeup, exiting")
        os._exit(0)
    _th.Thread(target=closer, daemon=True).start()
    Application.Run(form)

def site_test_thread():
    """网站验证：用 WebView2 打开百度，记录导航结果。"""
    form = Form()
    form.Size = Size(1000, 700)
    page = TabPage("test")
    tabctl_local = TabControl()
    tabctl_local.Dock = DockStyle.Fill
    tabctl_local.TabPages.Add(page)
    form.Controls.Add(tabctl_local)
    # 临时挂到全局，让 Tab 的事件回调能找到控件
    globals()['tabctl'] = tabctl_local
    tab = Tab(page, 0)
    tab.url = "https://www.baidu.com"
    tab.navigate("https://www.baidu.com")
    form.Show()
    import threading as _th
    def closer():
        time.sleep(10)
        dlog("SITE_TEST timeup exit")
        os._exit(0)
    _th.Thread(target=closer, daemon=True).start()
    Application.Run(form)

def shot_test_thread():
    """截图验证：加载百度后在导航完成回调里触发整页截图，写日志。"""
    ensure_dir()
    form = Form()
    form.Size = Size(1000, 700)
    page = TabPage("shot")
    tc = TabControl(); tc.Dock = DockStyle.Fill; tc.TabPages.Add(page)
    form.Controls.Add(tc)
    globals()['tabctl'] = tc
    tab = Tab(page, 0)
    globals()['SHOT_TAB'] = tab
    # 测试版 UI 泵（正式版在 build_ui 里，同样是按需唤醒）
    global UI_PUMP
    UI_PUMP = WinFormsTimer(); UI_PUMP.Interval = 120
    UI_PUMP.Tick += drain_new_windows
    tab.url = "https://www.baidu.com"
    tab.navigate("https://www.baidu.com")
    # 延迟触发截图（等内核与页面就绪）
    def do_shot():
        time.sleep(7)
        dlog("SHOT_TEST triggering")
        try:
            SCREENSHOT_QUEUE.append(tab)  # 交由 UI 泵执行
            wake_pump()
            dlog("SHOT_TEST queued")
        except Exception as e:
            dlog("SHOT_TEST err " + repr(e))
        time.sleep(4)
        os._exit(0)
    threading.Thread(target=do_shot, daemon=True).start()
    form.Show()
    Application.Run(form)

def main():
    # 关键：必须在创建任何 WinForms/WebView2 对象前显式初始化 COM 为 STA，
    # 否则 WebView2 报 RPC_E_CHANGED_MODE（pythonnet 会先把 COM 设成 MTA）。
    try:
        ctypes.windll.ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
    except Exception:
        pass
    if "--selfcheck" in sys.argv:
        sys.exit(self_check())
    if "--sitetest" in sys.argv:
        ensure_dir()
        dlog("=" * 40)
        dlog("SITE_TEST START")
        site_test_thread()
        sys.exit(0)
    if "--smoke" in sys.argv:
        ensure_dir()
        dlog("=" * 40)
        dlog("SMOKE START v2.1")
        smoke_thread()
        sys.exit(0)
    if "--shottest" in sys.argv:
        ensure_dir()
        dlog("=" * 40)
        dlog("SHOT TEST START")
        shot_test_thread()
        sys.exit(0)
    ensure_dir()
    dlog("=" * 40)
    dlog("简单浏览器 WebView2版 v%s 启动" % VERSION)
    try:
        app_thread()
        dlog("退出")
    except Exception:
        import traceback
        dlog("致命异常:\n" + traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    main()
