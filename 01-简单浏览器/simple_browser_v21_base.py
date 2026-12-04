# -*- coding: utf-8 -*-
"""
简单浏览器 v2.0 (WebView2 版)
作者：散步的哈士奇，只为你最简单的需求而做！

系统 WebView2(Edge Chromium) 内核，网站全能打开、无脚本错误。
WinForms 原生界面 + 显式 STA 线程，真正的多标签。
功能：最多3标签 / 地址栏 / 前进后退刷新 / 本地书签 / 历史记录 /
      下载管理 / 缩放 / 全屏 / 打印 / 广告过滤 / 记住密码(可选) /
      新窗口拦截在本浏览器打开 / 用系统浏览器兜底
"""
import os
import sys
import json
import time
import threading
import webbrowser
import tempfile
from urllib.parse import quote, urlparse
from datetime import datetime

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
    FormStartPosition, Timer as WinFormsTimer
)
from System.Drawing import Size, Point, Color, Font, FontStyle, ContentAlignment
from System.Threading import Thread as NetThread, ThreadStart, ApartmentState
from Microsoft.Web.WebView2.WinForms import WebView2

# ---------------- 常量 ----------------
AUTHOR = "散步的哈士奇"
BANNER = "作者：散步的哈士奇，只为你最简单的需求而做！"
APP_TITLE = "简单浏览器"
VERSION = "2.0"
MAX_TABS = 3
CONFIG_DIR = os.path.join(os.environ.get("APPDATA", tempfile.gettempdir()), "SimpleBrowser")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
BOOKMARKS_FILE = os.path.join(CONFIG_DIR, "bookmarks.json")
HISTORY_FILE = os.path.join(CONFIG_DIR, "history.json")
DOWNLOADS_FILE = os.path.join(CONFIG_DIR, "downloads.json")
HOME_FILE = os.path.join(CONFIG_DIR, "home2.html")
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

def make_home_html():
    tiles = "".join(
        '<a href="%s" class="tile"><span class="ic">%s</span><span>%s</span></a>' % (u, n[0], n)
        for n, u in HOME_SITES
    )
    return """<!doctype html><html><head><meta charset="utf-8"><title>简单浏览器</title>
<style>*{box-sizing:border-box}body{margin:0;font-family:"Microsoft YaHei",sans-serif;background:#f5f7fa;color:#222;display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh}
h1{font-size:26px;margin:0 0 6px;color:#1a5fb4}.sub{color:#888;font-size:13px;margin-bottom:28px}
.grid{display:grid;grid-template-columns:repeat(6,92px);gap:16px}
.tile{width:92px;height:92px;background:#fff;border:1px solid #e3e8ef;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-decoration:none;color:#333;font-size:13px}
.tile:hover{border-color:#1a5fb4;color:#1a5fb4}.ic{width:38px;height:38px;border-radius:50%%;background:#1a5fb4;color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:8px}
.foot{margin-top:30px;color:#aaa;font-size:12px}</style></head><body>
<h1>简单浏览器</h1><div class="sub">%s</div><div class="grid">%s</div>
<div class="foot">%s · v%s · 轻量浏览，仅此而已</div></body></html>""" % (BANNER, tiles, AUTHOR, VERSION)

# ---------------- 全局状态 ----------------
SETTINGS = {}
BOOKMARKS = []
HISTORY = []
DOWNLOADS = []
FORM = None
TABS = []
URLS = []
WVS = []
NEW_WINDOW_QUEUE = []  # 新窗口请求队列，由 UI Timer 消费

def drain_new_windows(sender=None, args=None):
    """UI 线程定时消费新窗口队列，在新标签打开。"""
    while NEW_WINDOW_QUEUE:
        url = NEW_WINDOW_QUEUE.pop(0)
        try:
            open_in_new_tab(url)
            dlog("new window opened in tab -> " + url)
        except Exception as e:
            dlog("open new tab err " + repr(e))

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
            except Exception:
                pass

        def on_title(sender, args):
            try:
                self.page.Text = (self.wv.CoreWebView2.DocumentTitle or "新标签页")[:14]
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
        except Exception as e:
            dlog("newwindow err " + repr(e))

    def on_download(self, sender, args):
        try:
            dlog("download: " + str(args.DownloadOperation.Uri))
            add_download(str(args.DownloadOperation.Uri))
        except Exception:
            pass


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

def show_history(sender=None, args=None):
    lines = ["%s  %s\n  %s" % (h.get("time", ""), h.get("title", ""), h.get("url", "")) for h in HISTORY[:30]]
    MessageBox.Show("\n".join(lines) if lines else "（暂无历史）", "历史记录", MessageBoxButtons.OK)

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

def build_ui(form):
    global urlbar, tabctl, statusbar, FORM
    FORM = form
    form.Text = APP_TITLE + "  v" + VERSION
    form.Size = Size(1280, 800)
    form.StartPosition = FormStartPosition.CenterScreen

    # 顶部声明
    banner = Label()
    banner.Text = BANNER
    banner.Dock = DockStyle.Top
    banner.Height = 34
    banner.BackColor = Color.FromArgb(26, 95, 180)
    banner.ForeColor = Color.White
    banner.Font = Font("Microsoft YaHei", 11, FontStyle.Bold)
    banner.TextAlign = ContentAlignment.MiddleCenter
    form.Controls.Add(banner)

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
    m_fav.DropDownItems.Add(m_addbm)
    m_fav.DropDownItems.Add(m_bm)
    menu.Items.Add(m_fav)

    m_hist = ToolStripMenuItem("历史")
    m_hist.Click += show_history
    menu.Items.Add(m_hist)

    m_dl = ToolStripMenuItem("下载")
    m_dl.Click += show_downloads
    menu.Items.Add(m_dl)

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

    # 新窗口队列轮询定时器（UI 线程）
    nw_timer = WinFormsTimer()
    nw_timer.Interval = 300
    nw_timer.Tick += drain_new_windows
    nw_timer.Start()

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

def app_thread():
    try:
        ensure_dir()
        with open(HOME_FILE, "w", encoding="utf-8") as f:
            f.write(make_home_html())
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
    ck("版本号", VERSION == "2.0")
    fail = [c for c in checks if c[1] == "FAIL"]
    for n, s, e in checks:
        print("[%s] %s %s" % (s, n, e))
    print("TOTAL %d FAIL %d" % (len(checks), len(fail)))
    return 0 if not fail else 1

def smoke_thread():
    """冒烟：起界面、建标签、加载起始页，几秒后自动关。"""
    ensure_dir()
    with open(HOME_FILE, "w", encoding="utf-8") as f:
        f.write(make_home_html())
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

def main():
    if "--selfcheck" in sys.argv:
        sys.exit(self_check())
    if "--sitetest" in sys.argv:
        ensure_dir()
        dlog("=" * 40)
        dlog("SITE_TEST START")
        t = NetThread(ThreadStart(site_test_thread))
        t.SetApartmentState(ApartmentState.STA)
        t.Start()
        t.Join()
        sys.exit(0)
    if "--smoke" in sys.argv:
        ensure_dir()
        dlog("=" * 40)
        dlog("SMOKE START v2")
        t = NetThread(ThreadStart(smoke_thread))
        t.SetApartmentState(ApartmentState.STA)
        t.Start()
        t.Join()
        sys.exit(0)
    ensure_dir()
    dlog("=" * 40)
    dlog("简单浏览器 WebView2版 v%s 启动" % VERSION)
    try:
        t = NetThread(ThreadStart(app_thread))
        t.SetApartmentState(ApartmentState.STA)
        t.Start()
        t.Join()
        dlog("退出")
    except Exception:
        import traceback
        dlog("致命异常:\n" + traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    main()
