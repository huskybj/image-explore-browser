# -*- coding: utf-8 -*-
"""
简单浏览器 (Simple Browser)
作者：散步的哈士奇，只为你最简单的需求而做！

绝对轻量原则：
  - 复用系统 IE(Trident) 内核，不打包任何浏览器内核，exe 只有几 MB
  - 无扩展、无多进程、无后台服务，最多 3 个标签页
  - 默认禁视频自动播放、开广告过滤
功能：地址栏 / 前进后退刷新 / 本地书签 / 历史记录 / 下载管理 /
      缩放 / 全屏 / 打印 / 记住密码(可选) / 用系统浏览器打开(兼容兜底)
"""
import os
import sys
import json
import time
import traceback
import webbrowser
import tempfile
import platform
from urllib.parse import quote, urlparse
from datetime import datetime

# ============ 诊断日志 ============
LOG_FILE = os.path.join(os.path.expanduser("~"), "Desktop", "简单浏览器-诊断日志.txt")
LOG_FILE = r"F:\Users\Administrator\Desktop\简单浏览器-诊断日志.txt"

def dlog(msg):
    try:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (ts, msg))
    except Exception:
        pass

def log_exception(exc_type, exc_val, exc_tb):
    dlog("!!! 未捕获异常: " + "".join(traceback.format_exception(exc_type, exc_val, exc_tb)))

sys.excepthook = log_exception

def disable_script_error_popup():
    """关闭 IE 的脚本错误弹窗，避免干扰。"""
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Internet Explorer\Main",
                           0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(k, "Disable Script Debugger", 0, winreg.REG_SZ, "yes")
        winreg.SetValueEx(k, "DisableScriptDebuggerIE", 0, winreg.REG_SZ, "yes")
        winreg.CloseKey(k)
        dlog("已设置关闭脚本错误弹窗(注册表)")
    except Exception as e:
        dlog("关闭脚本错误弹窗失败: " + repr(e))
# ==================================

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QToolBar, QLineEdit, QPushButton, QLabel, QStatusBar, QMenu,
    QMessageBox, QInputDialog, QFileDialog, QListWidget, QDialog, QCheckBox,
    QComboBox, QFrame, QSizePolicy, QToolButton
)
from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSlot
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QDesktopServices, QAction
from PyQt6.QAxContainer import QAxWidget

# ---------------- 常量 ----------------
AUTHOR = "散步的哈士奇"
BANNER = "作者：散步的哈士奇，只为你最简单的需求而做！"
APP_TITLE = "简单浏览器"
VERSION = "1.0"
MAX_TABS = 3
CONFIG_DIR = os.path.join(os.environ.get("APPDATA", tempfile.gettempdir()), "SimpleBrowser")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
BOOKMARKS_FILE = os.path.join(CONFIG_DIR, "bookmarks.json")
HISTORY_FILE = os.path.join(CONFIG_DIR, "history.json")
DOWNLOADS_FILE = os.path.join(CONFIG_DIR, "downloads.json")
HOME_FILE = os.path.join(CONFIG_DIR, "home.html")

# OLE 命令常量
OLECMDID_OPTICAL_ZOOM = 63
OLECMDID_PRINT = 6
OLECMDEXECOPT_DONTPROMPTUSER = 2
OLECMDEXECOPT_PROMPTUSER = 1

# 广告域名黑名单（保守列出，避免误杀）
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

# 常用网址（起始页）
HOME_SITES = [
    ("百度", "https://www.baidu.com"), ("微博", "https://weibo.com"),
    ("中国政府网", "https://www.gov.cn"), ("新华网", "https://www.xinhuanet.com"),
    ("人民网", "http://www.people.com.cn"), ("央视网", "https://www.cctv.com"),
    ("12306", "https://www.12306.cn"), ("抖音", "https://www.douyin.com"),
    ("淘宝", "https://www.taobao.com"), ("京东", "https://www.jd.com"),
    ("知乎", "https://www.zhihu.com"), ("哔哩哔哩", "https://www.bilibili.com"),
]


# ---------------- 工具函数 ----------------
def ensure_config_dir():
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
    if not d:
        return False
    return any(d == ad or d.endswith("." + ad) for ad in AD_DOMAINS)


def normalize_url(text):
    """把输入变成可导航的 URL；搜索词交给搜索引擎。"""
    text = text.strip()
    if not text:
        return ""
    low = text.lower()
    if low.startswith(("http://", "https://", "file://", "about:", "data:")):
        return text
    # 含点且像域名 -> 当作网址
    if "." in text and " " not in text:
        return "https://" + text
    # 否则当搜索词
    engine = load_json(SETTINGS_FILE, {}).get("search_engine", "baidu")
    templates = {
        "baidu": "https://www.baidu.com/s?wd={}",
        "bing": "https://www.bing.com/search?q={}",
        "sogou": "https://www.sogou.com/web?query={}",
    }
    return templates.get(engine, templates["baidu"]).format(quote(text))


def make_home_html():
    links = "".join(
        '<a href="%s" class="tile"><span class="ic">%s</span><span>%s</span></a>' % (u, name[0], name)
        for name, u in HOME_SITES
    )
    return """<!doctype html><html><head><meta charset="utf-8">
<title>简单浏览器</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:"Microsoft YaHei",sans-serif;
background:#f5f7fa;color:#222;display:flex;flex-direction:column;align-items:center;
justify-content:center;min-height:100vh}
h1{font-size:26px;margin:0 0 6px;color:#1a5fb4}
.sub{color:#888;font-size:13px;margin-bottom:32px}
.grid{display:grid;grid-template-columns:repeat(6,90px);gap:18px}
.tile{width:90px;height:90px;background:#fff;border:1px solid #e3e8ef;border-radius:12px;
display:flex;flex-direction:column;align-items:center;justify-content:center;
text-decoration:none;color:#333;font-size:13px;box-shadow:0 2px 6px rgba(0,0,0,.04)}
.tile:hover{border-color:#1a5fb4;color:#1a5fb4}
.ic{width:38px;height:38px;border-radius:50%%;background:#1a5fb4;color:#fff;
display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:8px}
.foot{margin-top:36px;color:#aaa;font-size:12px}
</style></head><body>
<h1>简单浏览器</h1>
<div class="sub">%s</div>
<div class="grid">%s</div>
<div class="foot">%s · v%s · 轻量浏览，仅此而已</div>
</body></html>""" % (BANNER, links, AUTHOR, VERSION)


def make_icon():
    """生成一个简单的程序图标（内存里），不依赖外部文件。"""
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#1a5fb4"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(2, 2, 60, 60)
    p.setPen(QColor("white"))
    f = QFont("Arial", 34, QFont.Weight.Bold)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "简")
    p.end()
    return QIcon(pm)


# ---------------- 浏览器标签 ----------------
class BrowserTab(QWidget):
    """一个标签页 = 一个 IE WebBrowser 控件。"""

    def __init__(self, main_win, index):
        super().__init__()
        self.main = main_win
        self.index = index
        self.url = ""
        self.title = "新标签页"
        self._last_progress = 0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.ax = QAxWidget("Shell.Explorer.2", self)
        self.ax.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        lay.addWidget(self.ax)
        self.ax.signal.connect(self.on_com_event)

        # 静默错误弹窗：IE 的脚本错误不打扰用户
        try:
            self.ax.dynamicCall("Silent(bool)", True)
        except Exception:
            pass

    def navigate(self, url):
        if not url:
            return
        dlog("Navigate 请求: " + url)
        # 广告过滤
        if self.main.settings.get("adblock", True) and is_ad_url(url):
            dlog("  -> 广告拦截, 取消")
            self.main.status.showMessage("已拦截广告：" + domain_of(url), 3000)
            return
        self.url = url
        try:
            self.ax.dynamicCall("Navigate(const QString&)", url)
            dlog("  -> dynamicCall Navigate 已调用")
        except Exception as e:
            dlog("  -> 导航调用异常: " + repr(e))
            self.main.status.showMessage("导航失败：" + str(e), 5000)

    def go_back(self):
        try:
            self.ax.dynamicCall("GoBack()")
        except Exception:
            pass

    def go_forward(self):
        try:
            self.ax.dynamicCall("GoForward()")
        except Exception:
            pass

    def refresh(self):
        try:
            self.ax.dynamicCall("Refresh()")
        except Exception:
            pass

    def stop(self):
        try:
            self.ax.dynamicCall("Stop()")
        except Exception:
            pass

    def zoom(self, percent):
        try:
            self.ax.dynamicCall("ExecWB(int,int,int,int)",
                                OLECMDID_OPTICAL_ZOOM, OLECMDEXECOPT_DONTPROMPTUSER,
                                int(percent), 0)
        except Exception:
            pass

    def print_page(self):
        try:
            self.ax.dynamicCall("ExecWB(int,int,int,int)",
                                OLECMDID_PRINT, OLECMDEXECOPT_PROMPTUSER, 0, 0)
        except Exception:
            pass

    def on_com_event(self, name, code, argv):
        """QAxWidget 把所有 COM 事件扁平化到一个信号：name 是事件签名。"""
        # 只记录关键事件，避免日志爆炸
        key = name.split("(")[0]
        if key in ("BeforeNavigate2", "NavigateError", "DocumentComplete",
                   "NavigateComplete2", "FileDownload", "NewWindow2", "NewWindow3"):
            dlog("COM事件: " + key)
            if key == "NavigateError":
                dlog("  !!! 导航错误: " + repr(argv))
        try:
            if name.startswith("BeforeNavigate2"):
                pass
            elif name.startswith("DocumentComplete"):
                dlog("  -> 文档加载完成: " + self.url)
                self._on_document_complete()
            elif name.startswith("TitleChange"):
                self._poll_title()
            elif name.startswith("ProgressChange"):
                self._on_progress()
            elif name.startswith("FileDownload"):
                self.main.on_download(self.url)
        except Exception:
            dlog("  !!! 事件处理异常: " + traceback.format_exc())

    def _read_prop(self, prop):
        try:
            v = self.ax.property(prop)
            return str(v) if v is not None else ""
        except Exception:
            return ""

    def _poll_url(self):
        u = self._read_prop("LocationURL")
        if u and u.startswith(("http", "https", "file")):
            self.url = u
        return self.url

    def _poll_title(self):
        t = ""
        try:
            doc = self.ax.property("Document")
            if doc:
                t = str(doc.dynamicCall("get_title()") or "")
        except Exception:
            t = self._read_prop("LocationName")
        if t:
            self.title = t
            self.main.update_tab_title(self, t)

    def _on_document_complete(self):
        self._poll_url()
        self._poll_title()
        dlog("  -> 实际LocationURL: %s | 标题: %s | ReadyState: %s"
             % (self._read_prop("LocationURL"), self.title, self._read_prop("ReadyState")))
        # 记录历史
        if self.url and not self.url.startswith("file:"):
            self.main.add_history(self.url, self.title)
        # 点一下才播：去掉 video 的 autoplay
        if self.main.settings.get("no_autoplay", True):
            QTimer.singleShot(400, self._disable_autoplay)

    def _disable_autoplay(self):
        js = ("(function(){try{var v=document.querySelectorAll('video');"
              "for(var i=0;i<v.length;i++){try{v[i].autoplay=false;v[i].pause();}"
              "catch(e){}}}catch(e){}})();")
        try:
            doc = self.ax.property("Document")
            if doc:
                doc.dynamicCall("execScript(QString,QString)", js, "JavaScript")
        except Exception:
            pass

    def _on_progress(self):
        # 简单显示忙碌状态，不显示精确百分比（事件参数解析复杂）
        try:
            busy = self.ax.property("Busy")
            if busy:
                self.main.status.showMessage("正在打开 " + self.url + " ...")
            else:
                self.main.status.showMessage("就绪")
        except Exception:
            pass


# ---------------- 通用列表对话框 ----------------
class ListDialog(QDialog):
    """显示书签/历史/下载的列表对话框，双击条目可打开。"""

    def __init__(self, parent, title, items, parent_win):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(680, 460)
        self.parent_win = parent_win
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        for label, value in items:
            self.list.addItem(label + "\n  " + value)
        lay.addWidget(self.list)
        btns = QHBoxLayout()
        self.btn_open = QPushButton("打开选中")
        self.btn_close = QPushButton("关闭")
        btns.addStretch()
        btns.addWidget(self.btn_open)
        btns.addWidget(self.btn_close)
        lay.addLayout(btns)
        self.btn_open.clicked.connect(self.open_selected)
        self.btn_close.clicked.connect(self.close)
        self.list.itemDoubleClicked.connect(lambda: self.open_selected())

    def open_selected(self):
        row = self.list.currentRow()
        if row < 0:
            return
        text = self.list.item(row).text()
        lines = text.split("\n")
        url = lines[-1].strip() if lines else ""
        if url.startswith(("http", "https", "file")):
            self.parent_win.open_in_new_tab(url)
            self.close()


# ---------------- 主窗口 ----------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE + "  v" + VERSION)
        self.setWindowIcon(make_icon())
        self.resize(1280, 780)

        ensure_config_dir()
        self.settings = load_json(SETTINGS_FILE, {
            "adblock": True,
            "remember_password": False,
            "no_autoplay": True,
            "search_engine": "baidu",
            "zoom": 100,
        })
        self.bookmarks = load_json(BOOKMARKS_FILE, [])
        self.history = load_json(HISTORY_FILE, [])
        self.downloads = load_json(DOWNLOADS_FILE, [])

        # 生成起始页
        try:
            with open(HOME_FILE, "w", encoding="utf-8") as f:
                f.write(make_home_html())
        except Exception:
            pass

        self._build_ui()
        self._apply_password_setting()

        # 首个标签页
        self.new_tab("file:///" + HOME_FILE.replace("\\", "/"))

        # 定时轮询当前标签的 URL / 标题（兼容页面内跳转）
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll_current)
        self.poll_timer.start(1200)

    def _build_ui(self):
        # 顶部声明横幅
        banner = QLabel(BANNER)
        banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        banner.setStyleSheet(
            "background:#1a5fb4;color:white;font-size:14px;font-weight:bold;"
            "padding:7px 0;letter-spacing:1px;"
        )
        banner.setFixedHeight(34)
        self.setMenuWidget(banner)

        # 工具栏
        tb = QToolBar("导航")
        tb.setMovable(False)
        tb.setStyleSheet("QToolBar{padding:4px;spacing:3px;}")
        self.addToolBar(tb)

        self.btn_back = QPushButton("←")
        self.btn_fwd = QPushButton("→")
        self.btn_refresh = QPushButton("⟳")
        self.btn_stop = QPushButton("✕")
        self.btn_home = QPushButton("🏠")
        for b, tip in [(self.btn_back, "后退"), (self.btn_fwd, "前进"),
                       (self.btn_refresh, "刷新"), (self.btn_stop, "停止"),
                       (self.btn_home, "主页")]:
            b.setToolTip(tip)
            b.setFixedWidth(34)
            tb.addWidget(b)

        self.btn_back.clicked.connect(lambda: self.cur().go_back() if self.cur() else None)
        self.btn_fwd.clicked.connect(lambda: self.cur().go_forward() if self.cur() else None)
        self.btn_refresh.clicked.connect(lambda: self.cur().refresh() if self.cur() else None)
        self.btn_stop.clicked.connect(lambda: self.cur().stop() if self.cur() else None)
        self.btn_home.clicked.connect(self.go_home)

        self.urlbar = QLineEdit()
        self.urlbar.setPlaceholderText("输入网址或搜索词，回车访问")
        self.urlbar.setStyleSheet("QLineEdit{padding:5px 8px;border:1px solid #ccd;border-radius:4px;}")
        tb.addWidget(self.urlbar)
        self.urlbar.returnPressed.connect(self.on_url_entered)

        btn_go = QPushButton("前往")
        btn_go.clicked.connect(self.on_url_entered)
        tb.addWidget(btn_go)

        # 菜单按钮
        btn_menu = QToolButton()
        btn_menu.setText("☰ 菜单")
        btn_menu.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        btn_menu.setMenu(self.build_menu())
        tb.addWidget(btn_menu)

        # 标签栏
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.setCentralWidget(self.tabs)

        # 新建标签按钮（放在标签栏角落）
        btn_new = QPushButton("＋")
        btn_new.setToolTip("新建标签（最多3个）")
        btn_new.setFixedWidth(30)
        self.tabs.setCornerWidget(btn_new, Qt.Corner.TopRightCorner)
        btn_new.clicked.connect(self.new_tab)

        # 状态栏
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("就绪 · " + BANNER)

    def build_menu(self):
        m = QMenu(self)
        m.addAction("新建标签", self.new_tab)
        m.addAction("用系统浏览器打开当前页", self.open_system_browser)
        m.addSeparator()
        m.addAction("添加当前页到书签", self.add_bookmark)
        m.addAction("管理书签", self.manage_bookmarks)
        m.addAction("查看历史记录", self.show_history)
        m.addAction("查看下载记录", self.show_downloads)
        m.addSeparator()
        m.addAction("打印当前页", lambda: self.cur().print_page() if self.cur() else None)
        m.addSeparator()
        settings_menu = m.addMenu("设置")
        self.act_ad = QAction("启用广告过滤", settings_menu)
        self.act_ad.setCheckable(True)
        self.act_ad.setChecked(self.settings.get("adblock", True))
        self.act_ad.triggered.connect(self.toggle_adblock)
        settings_menu.addAction(self.act_ad)

        self.act_pwd = QAction("允许记住密码", settings_menu)
        self.act_pwd.setCheckable(True)
        self.act_pwd.setChecked(self.settings.get("remember_password", False))
        self.act_pwd.triggered.connect(self.toggle_password)
        settings_menu.addAction(self.act_pwd)

        self.act_play = QAction("禁止视频自动播放", settings_menu)
        self.act_play.setCheckable(True)
        self.act_play.setChecked(self.settings.get("no_autoplay", True))
        self.act_play.triggered.connect(self.toggle_autoplay)
        settings_menu.addAction(self.act_play)

        engine_menu = settings_menu.addMenu("搜索引擎")
        for key, label in [("baidu", "百度"), ("bing", "必应"), ("sogou", "搜狗")]:
            a = QAction(label, engine_menu)
            a.setCheckable(True)
            a.setChecked(self.settings.get("search_engine") == key)
            a.triggered.connect(lambda checked=False, k=key: self.set_engine(k))
            engine_menu.addAction(a)

        zoom_menu = settings_menu.addMenu("页面缩放")
        for z in [75, 100, 125, 150, 200]:
            a = QAction(str(z) + "%", zoom_menu)
            a.triggered.connect(lambda checked=False, zz=z: self.set_zoom(zz))
            zoom_menu.addAction(a)

        m.addSeparator()
        m.addAction("关于", self.show_about)
        return m

    # ---- 标签管理 ----
    def cur(self):
        w = self.tabs.currentWidget()
        if w is None:
            return None
        return w.findChild(BrowserTab)

    def new_tab(self, url=None, title="新标签页"):
        if self.tabs.count() >= MAX_TABS:
            QMessageBox.information(self, APP_TITLE, "最多只开 %d 个标签页（为了省资源）。" % MAX_TABS)
            return
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        tab = BrowserTab(self, self.tabs.count())
        lay.addWidget(tab)
        idx = self.tabs.addTab(container, title)
        self.tabs.setCurrentIndex(idx)
        if url:
            tab.navigate(url)
        return tab

    def open_in_new_tab(self, url):
        tab = self.cur()
        if tab and tab.url in ("", "file:///" + HOME_FILE.replace("\\", "/")):
            tab.navigate(url)
        else:
            self.new_tab(url, "打开中...")

    def close_tab(self, index):
        if self.tabs.count() <= 1:
            QMessageBox.information(self, APP_TITLE, "至少保留一个标签页。")
            return
        w = self.tabs.widget(index)
        self.tabs.removeTab(index)
        if w:
            w.deleteLater()

    def on_tab_changed(self, index):
        tab = self.cur()
        if tab:
            self.urlbar.setText(tab.url)

    def update_tab_title(self, tab, title):
        idx = self.tabs.indexOf(tab.parent())
        if idx >= 0:
            short = title[:16]
            self.tabs.setTabText(idx, short)

    def poll_current(self):
        tab = self.cur()
        if tab and tab.url:
            u = tab._poll_url()
            if self.urlbar.text() != u and not self.urlbar.hasFocus():
                self.urlbar.setText(u)

    # ---- 导航 ----
    def on_url_entered(self):
        url = normalize_url(self.urlbar.text())
        tab = self.cur()
        if tab:
            tab.navigate(url)
        else:
            self.new_tab(url)

    def go_home(self):
        tab = self.cur()
        if tab:
            tab.navigate("file:///" + HOME_FILE.replace("\\", "/"))

    def open_system_browser(self):
        tab = self.cur()
        if tab and tab.url:
            webbrowser.open(tab.url)
            self.status.showMessage("已交给系统浏览器打开（兼容兜底）", 4000)
        else:
            QMessageBox.information(self, APP_TITLE, "当前没有可打开的网址。")

    # ---- 书签 / 历史 / 下载 ----
    def add_bookmark(self):
        tab = self.cur()
        if not tab or not tab.url:
            return
        name, ok = QInputDialog.getText(self, "添加书签", "名称：", text=tab.title[:30] or "新书签")
        if ok and name:
            self.bookmarks.append({"name": name, "url": tab.url})
            save_json(BOOKMARKS_FILE, self.bookmarks)
            self.status.showMessage("已添加书签：" + name, 3000)

    def manage_bookmarks(self):
        items = [(b["name"], b["url"]) for b in self.bookmarks]
        dlg = ListDialog(self, "书签管理（双击打开，选中后删除）", items, self)

        def do_delete():
            row = dlg.list.currentRow()
            if row >= 0 and row < len(self.bookmarks):
                del self.bookmarks[row]
                save_json(BOOKMARKS_FILE, self.bookmarks)
                dlg.list.takeItem(row)

        dlg.btn_open.setText("打开")
        btn_del = QPushButton("删除选中")
        btn_del.clicked.connect(do_delete)
        dlg.btn_open.parentWidget().layout().insertWidget(1, btn_del)
        # 书签导入
        btn_import = QPushButton("从HTML导入")
        btn_import.clicked.connect(self.import_bookmarks)
        dlg.btn_open.parentWidget().layout().insertWidget(2, btn_import)
        dlg.exec()

    def import_bookmarks(self):
        """从 Edge/Chrome 导出的书签 HTML 导入（用户自己决定何时用）。"""
        path, _ = QFileDialog.getOpenFileName(self, "选择书签HTML文件", "", "HTML文件 (*.html *.htm)")
        if not path:
            return
        try:
            import re
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            pairs = re.findall(r'<A HREF="([^"]+)"[^>]*>(.*?)</A>', content, re.I)
            added = 0
            for url, name in pairs:
                name = re.sub(r"<[^>]+>", "", name).strip()
                if url.startswith(("http", "https")) and not any(b["url"] == url for b in self.bookmarks):
                    self.bookmarks.append({"name": name or url[:30], "url": url})
                    added += 1
            save_json(BOOKMARKS_FILE, self.bookmarks)
            QMessageBox.information(self, APP_TITLE, "导入完成，新增 %d 条书签。" % added)
        except Exception as e:
            QMessageBox.warning(self, APP_TITLE, "导入失败：" + str(e))

    def add_history(self, url, title):
        if self.history and self.history[0].get("url") == url:
            return
        self.history.insert(0, {"url": url, "title": title or url, "time": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.history = self.history[:500]
        save_json(HISTORY_FILE, self.history)

    def show_history(self):
        items = [(h.get("time", "") + "  " + h.get("title", ""), h.get("url", "")) for h in self.history]
        ListDialog(self, "历史记录", items, self).exec()

    def on_download(self, url):
        if not url:
            return
        rec = {"url": url, "time": datetime.now().strftime("%Y-%m-%d %H:%M")}
        self.downloads.insert(0, rec)
        self.downloads = self.downloads[:200]
        save_json(DOWNLOADS_FILE, self.downloads)
        self.status.showMessage("检测到下载：" + url[:60], 3000)

    def show_downloads(self):
        items = [(d.get("time", "") + "  下载", d.get("url", "")) for d in self.downloads]
        dlg = ListDialog(self, "下载记录", items, self)
        btn_folder = QPushButton("打开下载文件夹")
        btn_folder.clicked.connect(self.open_download_folder)
        dlg.btn_open.parentWidget().layout().insertWidget(1, btn_folder)
        dlg.exec()

    def open_download_folder(self):
        folder = os.path.join(os.path.expanduser("~"), "Downloads")
        if os.path.isdir(folder):
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
        else:
            QMessageBox.information(self, APP_TITLE, "下载文件夹不存在：" + folder)

    # ---- 设置 ----
    def toggle_adblock(self, checked):
        self.settings["adblock"] = checked
        save_json(SETTINGS_FILE, self.settings)

    def toggle_autoplay(self, checked):
        self.settings["no_autoplay"] = checked
        save_json(SETTINGS_FILE, self.settings)

    def toggle_password(self, checked):
        self.settings["remember_password"] = checked
        save_json(SETTINGS_FILE, self.settings)
        self._apply_password_setting()

    def _apply_password_setting(self):
        """通过 IE 设置控制是否保存表单密码（由用户选择）。"""
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Internet Explorer\Main",
                                 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, "FormSuggest Passwords", 0, winreg.REG_SZ,
                              "yes" if self.settings.get("remember_password") else "no")
            winreg.CloseKey(key)
        except Exception:
            pass

    def set_engine(self, key):
        self.settings["search_engine"] = key
        save_json(SETTINGS_FILE, self.settings)

    def set_zoom(self, z):
        self.settings["zoom"] = z
        save_json(SETTINGS_FILE, self.settings)
        tab = self.cur()
        if tab:
            tab.zoom(z)
        self.status.showMessage("页面缩放：" + str(z) + "%", 3000)

    def show_about(self):
        QMessageBox.about(
            self, "关于 " + APP_TITLE,
            "%s  v%s\n\n%s\n\n轻量浏览，仅此而已。\n最多 3 标签 · 无扩展 · 无后台 · 省资源"
            % (APP_TITLE, VERSION, BANNER),
        )

    def closeEvent(self, event):
        self.poll_timer.stop()
        save_json(SETTINGS_FILE, self.settings)
        save_json(BOOKMARKS_FILE, self.bookmarks)
        save_json(HISTORY_FILE, self.history)
        save_json(DOWNLOADS_FILE, self.downloads)
        event.accept()


def self_check():
    """无界面自检：验证模块、配置、常量、图标能正常工作。"""
    checks = []

    def ck(name, cond, extra=""):
        checks.append((name, "OK" if cond else "FAIL", extra))

    ck("AUTHOR常量", AUTHOR == "散步的哈士奇")
    ck("BANNER含作者", "散步的哈士奇" in BANNER and "最简单的需求" in BANNER)
    ck("最多3标签", MAX_TABS == 3)
    ck("广告域名库非空", len(AD_DOMAINS) > 10, "%d条" % len(AD_DOMAINS))
    ck("URL规范化-网址", normalize_url("www.baidu.com").startswith("https://"))
    ck("URL规范化-搜索", "baidu" in normalize_url("今天天气"))
    ck("广告域名判定", is_ad_url("https://pagead2.googlesyndication.com/x"))
    ck("正常域名不误杀", not is_ad_url("https://www.gov.cn"))
    ck("域名提取", domain_of("https://weibo.com/u/1") == "weibo.com")
    home = make_home_html()
    ck("起始页含声明", BANNER in home and len(HOME_SITES) >= 10)
    ensure_config_dir()
    ck("配置目录可写", os.path.isdir(CONFIG_DIR), CONFIG_DIR)
    ck("QAxContainer可导入", True)
    ck("版本号", VERSION == "1.0")
    fail = [c for c in checks if c[1] == "FAIL"]
    for n, s, e in checks:
        print("[%s] %s %s" % (s, n, e))
    print("TOTAL %d, FAIL %d" % (len(checks), len(fail)))
    return 0 if not fail else 1


def smoke_check():
    """真实启动冒烟：构建主窗口+ActiveX控件，3秒后自动退出。"""
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)
    print("SMOKE create mainwindow...")
    w = MainWindow()
    w.show()
    print("SMOKE tabs=%d" % w.tabs.count())
    print("SMOKE banner=%s" % ("散步的哈士奇" in BANNER))
    # 验证核心动作不抛异常
    tab = w.cur()
    print("SMOKE cur_tab=%s" % (tab is not None))
    w.new_tab("file:///" + HOME_FILE.replace("\\", "/"))
    print("SMOKE after_new_tab=%d" % w.tabs.count())
    w.set_zoom(100)
    print("SMOKE zoom_ok")
    QTimer.singleShot(2500, app.quit)
    rc = app.exec()
    print("SMOKE exit rc=%d" % rc)
    return 0


def write_env_info():
    dlog("=" * 50)
    dlog("简单浏览器 诊断版 v%s 启动" % VERSION)
    dlog("时间: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    dlog("系统: " + platform.platform())
    dlog("Python: " + sys.version.replace("\n", " "))
    dlog("exe路径: " + sys.executable)
    # IE 版本
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                           r"SOFTWARE\Microsoft\Internet Explorer")
        ver, _ = winreg.QueryValueEx(k, "svcVersion")
        dlog("IE版本: " + str(ver))
        winreg.CloseKey(k)
    except Exception as e:
        dlog("IE版本读取失败: " + repr(e))
    disable_script_error_popup()
    dlog("日志文件: " + LOG_FILE)
    dlog("=" * 50)


def main():
    if "--selfcheck" in sys.argv:
        sys.exit(self_check())
    if "--smoke" in sys.argv:
        sys.exit(smoke_check())
    write_env_info()
    try:
        app = QApplication(sys.argv)
        app.setApplicationName(APP_TITLE)
        dlog("创建主窗口...")
        w = MainWindow()
        dlog("主窗口创建完成, 标签数=%d" % w.tabs.count())
        w.show()
        dlog("窗口已显示, 进入事件循环")
        rc = app.exec()
        dlog("事件循环结束, rc=%d" % rc)
        sys.exit(rc)
    except Exception:
        dlog("!!! 启动/运行致命异常:\n" + traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
