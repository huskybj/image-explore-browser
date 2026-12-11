# -*- coding: utf-8 -*-
"""
视频 AI 识别分析器  v1.2
==========================================
· 按设定间隔取帧，AI 识别 人物/车辆/动物/其他，记录日期时间
· 支持画面选定区域（ROI）过滤，只关心区域内的目标
· 内置预览播放器，可跳转到任一识别时间点观看
· 按时间点截取片段、拍照、导出记录
· 纯 CPU(ONNX) 推理，低配置也能跑
· v1.2：新增 TS 传输流支持（.ts/.m2ts/.tsv）与大文件/长视频时间戳加固
· v1.1：新增识别档位（快速/标准/精细/超精细）、按类别去重、切片推理，减少漏检
"""
import os
import sys
import time
import threading
import datetime
import subprocess
import traceback

import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ai_core import Detector, GROUPS, PROFILES, PROFILE_NAMES
from scanner import Scanner, RecordStore, imwrite_unicode, fmt_ms, fmt_ms_short

APP_TITLE = "视频 AI 识别分析器  v1.2"
VERSION = "v1.2"

# 支持导入的视频后缀（含 TS 传输流：.ts / .m2ts / .tsv）
VIDEO_PATTERN = "*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.m4v *.ts *.m2ts *.tsv"

# ---------- 资源路径 ----------
def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def ts():
    return datetime.datetime.now().strftime("%H:%M:%S")


# ============================================================
#  ROI 框选对话框：在视频首帧上鼠标拖拽框选
# ============================================================
class ROIDialog(tk.Toplevel):
    def __init__(self, parent, frame_bgr):
        super().__init__(parent)
        self.title("选定识别区域 —— 鼠标拖拽框选，留空则识别全画面")
        self.result = None
        self.transient(parent)
        self.frame = frame_bgr.copy()
        self.h, self.w = self.frame.shape[:2]
        # 缩放到最大 900x600 显示
        self.scale = min(900 / self.w, 600 / self.h, 1.0)
        dw, dh = int(self.w * self.scale), int(self.h * self.scale)
        self.disp = cv2.resize(self.frame, (dw, dh))
        self.dw, self.dh = dw, dh
        self.canvas = tk.Canvas(self, width=dw, height=dh, cursor="cross")
        self.canvas.pack(padx=12, pady=12)
        self.start_xy = None
        self.rect_id = None
        self.canvas.bind("<ButtonPress-1>", self.on_down)
        self.canvas.bind("<B1-Motion>", self.on_move)
        self.canvas.bind("<ButtonRelease-1>", self.on_up)
        bf = tk.Frame(self)
        bf.pack(fill="x", padx=12, pady=(0, 12))
        tk.Button(bf, text="确定", width=12, command=self.ok).pack(side="left", padx=6)
        tk.Button(bf, text="清除框选", width=12, command=self.clear).pack(side="left", padx=6)
        tk.Button(bf, text="取消", width=12, command=self.cancel).pack(side="left", padx=6)
        tk.Label(bf, text="提示：框选后仅识别框内目标；不框选=全画面",
                 font=("Microsoft YaHei", 9), fg="#888").pack(side="left", padx=12)
        self._show()

    def _show(self):
        img = cv2.cvtColor(self.disp, cv2.COLOR_BGR2RGB)
        from PIL import Image, ImageTk
        self._tkimg = ImageTk.PhotoImage(Image.fromarray(img))
        self.canvas.create_image(0, 0, anchor="nw", image=self._tkimg)

    def on_down(self, e):
        self.start_xy = (e.x, e.y)
        if self.rect_id:
            self.canvas.delete(self.rect_id)

    def on_move(self, e):
        if not self.start_xy:
            return
        if self.rect_id:
            self.canvas.delete(self.rect_id)
        self.rect_id = self.canvas.create_rectangle(
            self.start_xy[0], self.start_xy[1], e.x, e.y,
            outline="red", width=2)

    def on_up(self, e):
        if not self.start_xy:
            return
        x1, y1 = self.start_xy
        x2, y2 = e.x, e.y
        if abs(x2 - x1) < 8 or abs(y2 - y1) < 8:
            return
        self.result = (int(min(x1, x2) / self.scale), int(min(y1, y2) / self.scale),
                       int(max(x1, x2) / self.scale), int(max(y1, y2) / self.scale))

    def clear(self):
        self.result = None
        if self.rect_id:
            self.canvas.delete(self.rect_id)

    def ok(self):
        self.grab_release()
        self.destroy()

    def cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()

# ============================================================
#  预览播放器：独立窗口/面板，按时间点跳转播放
# ============================================================
class PlayerPanel(tk.LabelFrame):
    def __init__(self, parent):
        super().__init__(parent, text="视频预览", font=("Microsoft YaHei", 10, "bold"))
        self.cap = None
        self.video_path = None
        self.playing = False
        self.fps = 25.0
        self.duration_ms = 0
        self.cur_ms = 0
        self._job = None
        self._last_tick = 0

        top = tk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        tk.Button(top, text="打开视频", command=self.on_open, width=11).pack(side="left", padx=3)
        self.btn_play = tk.Button(top, text="▶ 播放", command=self.toggle, width=9)
        self.btn_play.pack(side="left", padx=3)
        tk.Button(top, text="⏸ 暂停", command=self.pause, width=8).pack(side="left", padx=3)
        tk.Button(top, text="◀ 5秒", command=lambda: self.seek(-5000), width=7).pack(side="left", padx=3)
        tk.Button(top, text="5秒 ▶", command=lambda: self.seek(5000), width=7).pack(side="left", padx=3)
        self.lbl_time = tk.Label(top, text="00:00:00 / 00:00:00", font=("Consolas", 10))
        self.lbl_time.pack(side="left", padx=10)

        self.canvas = tk.Canvas(self, width=640, height=360, bg="#000")
        self.canvas.pack(padx=8, pady=4)

        bar = tk.Frame(self)
        bar.pack(fill="x", padx=8, pady=(2, 8))
        self.scale = tk.Scale(bar, from_=0, to=1000, orient="horizontal",
                              length=620, showvalue=False, command=self.on_scale)
        self.scale.pack(side="left")
        tk.Label(bar, text=" jumped", font=("Microsoft YaHei", 1)).pack()  # 占位

        ctrl = tk.Frame(self)
        ctrl.pack(fill="x", padx=8, pady=(0, 8))
        tk.Label(ctrl, text="跳转到(秒):", font=("Microsoft YaHei", 9)).pack(side="left")
        self.seek_var = tk.StringVar()
        tk.Entry(ctrl, textvariable=self.seek_var, width=10).pack(side="left", padx=4)
        tk.Button(ctrl, text="跳转", command=self.do_seek, width=8).pack(side="left", padx=3)
        tk.Button(ctrl, text="拍当前帧", command=self.on_snap, width=11).pack(side="left", padx=8)
        tk.Button(ctrl, text="截取片段", command=self.on_clip, width=11).pack(side="left", padx=3)
        self.status = tk.Label(ctrl, text="", font=("Microsoft YaHei", 9), fg="#080")
        self.status.pack(side="left", padx=10)

    def on_open(self, path=None):
        if not path:
            path = filedialog.askopenfilename(
                title="打开视频", filetypes=[("视频文件", VIDEO_PATTERN), ("所有文件", "*.*")])
        if not path:
            return
        self.load(path)

    def load(self, path):
        if self.cap:
            self.cap.release()
        self.video_path = path
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            messagebox.showerror("错误", "无法打开视频：%s" % path)
            self.cap = None
            return
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
        total = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.duration_ms = total / self.fps * 1000.0
        self.cur_ms = 0
        self.pause()
        self.show_frame(0)
        self.status.config(text=os.path.basename(path))

    def show_frame(self, ms):
        if not self.cap:
            return
        self.cap.set(cv2.CAP_PROP_POS_MSEC, max(0, ms))
        ok, frame = self.cap.read()
        if ok and frame is not None:
            self._draw(frame)
        self.cur_ms = ms
        self.lbl_time.config(text="%s / %s" % (fmt_ms_short(ms), fmt_ms_short(self.duration_ms)))
        if self.duration_ms > 0:
            self.scale.set(int(ms / self.duration_ms * 1000))

    def _draw(self, frame):
        h, w = frame.shape[:2]
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if cw < 10:
            cw, ch = 640, 360
        r = min(cw / w, ch / h)
        disp = cv2.resize(frame, (max(1, int(w * r)), max(1, int(h * r))))
        img = cv2.cvtColor(disp, cv2.COLOR_BGR2RGB)
        from PIL import Image, ImageTk
        self._tkimg = ImageTk.PhotoImage(Image.fromarray(img))
        self.canvas.delete("all")
        self.canvas.create_image(cw // 2, ch // 2, image=self._tkimg, anchor="center")

    def toggle(self):
        if self.playing:
            self.pause()
        else:
            self.play()

    def play(self):
        if not self.cap:
            messagebox.showinfo("提示", "请先打开视频")
            return
        self.playing = True
        self.btn_play.config(text="❚❚ 播放中")
        self._last_tick = time.time()
        self._loop()

    def _loop(self):
        if not self.playing:
            return
        now = time.time()
        delta = (now - self._last_tick) * 1000.0
        self._last_tick = now
        nxt = self.cur_ms + delta
        if nxt >= self.duration_ms:
            nxt = 0
        self.show_frame(nxt)
        self._job = self.after(30, self._loop)

    def pause(self):
        self.playing = False
        self.btn_play.config(text="▶ 播放")
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def seek(self, delta_ms):
        self.show_frame(max(0, min(self.duration_ms - 1, self.cur_ms + delta_ms)))

    def on_scale(self, val):
        if self.playing:
            return
        if self.duration_ms > 0 and self.cap:
            self.show_frame(float(val) / 1000.0 * self.duration_ms)

    def do_seek(self):
        try:
            sec = float(self.seek_var.get())
        except Exception:
            messagebox.showinfo("提示", "请输入秒数，如 125.5")
            return
        self.show_frame(sec * 1000.0)

    def seek_to(self, ms):
        self.pause()
        self.show_frame(ms)

    def on_snap(self):
        if not self.cap:
            messagebox.showinfo("提示", "请先打开视频")
            return
        ok, frame = self.cap.read()
        # read 会推进，退回到当前时间
        self.cap.set(cv2.CAP_PROP_POS_MSEC, self.cur_ms)
        if not ok:
            return
        out = filedialog.asksaveasfilename(
            title="保存当前帧为图片", defaultextension=".jpg",
            initialfile="拍照_%s.jpg" % fmt_ms(self.cur_ms).replace(":", "").replace(".", "_"),
            filetypes=[("JPG 图片", "*.jpg"), ("PNG 图片", "*.png")])
        if out:
            imwrite_unicode(out, frame)
            self.status.config(text="已保存：" + os.path.basename(out))

    def on_clip(self):
        if not self.video_path:
            messagebox.showinfo("提示", "请先打开视频")
            return
        dlg = ClipDialog(self.winfo_toplevel(), fmt_ms_short(self.cur_ms), self.duration_ms / 1000.0)
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return
        start_s, end_s = dlg.result
        out = filedialog.asksaveasfilename(
            title="保存片段", defaultextension=".mp4",
            initialfile="片段_%s-%s.mp4" % (int(start_s), int(end_s)),
            filetypes=[("MP4 视频", "*.mp4"), ("AVI 视频", "*.avi")])
        if not out:
            return
        self.status.config(text="正在截取片段...")
        self.update_idletasks()
        ok, msg = self.export_clip(start_s, end_s, out)
        self.status.config(text=msg)
        if not ok:
            messagebox.showerror("截取失败", msg)

    def export_clip(self, start_s, end_s, out_path):
        """按起止秒数截取片段，重编码保存（兼容性最好）。"""
        try:
            cap = cv2.VideoCapture(self.video_path)
            if not cap.isOpened():
                return False, "无法打开源视频"
            fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
            w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            ext = os.path.splitext(out_path)[1].lower()
            fourcc = cv2.VideoWriter_fourcc(*("mp4v" if ext == ".mp4" else "XVID"))
            vw = cv2.VideoWriter(out_path, fourcc, fps, (w, h))
            if not vw.isOpened():
                cap.release()
                return False, "无法创建输出文件（编码不支持或路径含特殊字符）"
            cap.set(cv2.CAP_PROP_POS_MSEC, start_s * 1000.0)
            written = 0
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                pos = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                if pos > end_s:
                    break
                vw.write(frame)
                written += 1
            vw.release()
            cap.release()
            if written == 0:
                return False, "该时间段没有可写入的帧"
            return True, "已截取片段：%d 帧" % written
        except Exception:
            return False, traceback.format_exc()[-400:]


class ClipDialog(tk.Toplevel):
    def __init__(self, parent, cur_short, duration_s):
        super().__init__(parent)
        self.title("截取片段")
        self.result = None
        self.transient(parent)
        self.geometry("420x210")
        tk.Label(self, text="设置片段的起点和终点（秒）", font=("Microsoft YaHei", 11, "bold")).pack(pady=(14, 10))
        f = tk.Frame(self)
        f.pack(pady=4)
        tk.Label(f, text="起点(秒)", width=10, anchor="e").grid(row=0, column=0, padx=6, pady=8)
        self.s = tk.StringVar(value=cur_short)
        tk.Entry(f, textvariable=self.s, width=14).grid(row=0, column=1)
        tk.Label(f, text="终点(秒)", width=10, anchor="e").grid(row=1, column=0, padx=6, pady=8)
        self.e = tk.StringVar(value=str(min(duration_s, cur_short + 10)))
        tk.Entry(f, textvariable=self.e, width=14).grid(row=1, column=1)
        tk.Label(self, text="当前播放位置 %s，视频总长 %.1f 秒" % (cur_short, duration_s),
                 font=("Microsoft YaHei", 9), fg="#888").pack()
        bf = tk.Frame(self)
        bf.pack(pady=12)
        tk.Button(bf, text="确定", width=12, command=self.ok).pack(side="left", padx=8)
        tk.Button(bf, text="取消", width=12, command=self.destroy).pack(side="left", padx=8)
        self.grab_set()

    def ok(self):
        try:
            s, e = float(self.s.get()), float(self.e.get())
            if e <= s:
                raise ValueError
            self.result = (s, e)
        except Exception:
            messagebox.showinfo("提示", "请输入正确的起止秒数，且终点大于起点")
            return
        self.destroy()

# ============================================================
#  主窗口
# ============================================================
class App:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.geometry("1180x820")
        root.minsize(1000, 700)
        self.video_path = None
        self.roi = None
        self.detector = None
        self.store = None
        self.scanner = None
        self.workdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "视频分析输出")
        self._build_ui()
        self._init_detector_lazy()

    # ---------- UI ----------
    def _build_ui(self):
        # 顶部：文件 + 检测设置
        top = ttk.LabelFrame(self.root, text="视频与检测设置", padding=10)
        top.pack(fill="x", padx=12, pady=10)

        f1 = tk.Frame(top); f1.pack(fill="x", pady=3)
        tk.Button(f1, text="选择视频", command=self.choose_video, width=12).pack(side="left", padx=3)
        self.lbl_video = tk.Label(f1, text="未选择视频", font=("Microsoft YaHei", 9), fg="#666", anchor="w")
        self.lbl_video.pack(side="left", fill="x", expand=True, padx=8)

        f1b = tk.Frame(top); f1b.pack(fill="x", pady=(2, 4))
        tk.Label(f1b, text="识别档位:", font=("Microsoft YaHei", 9, "bold")).pack(side="left")
        self.profile_var = tk.StringVar(value="标准")
        cmb = ttk.Combobox(f1b, textvariable=self.profile_var, values=PROFILE_NAMES,
                           state="readonly", width=9, font=("Microsoft YaHei", 9))
        cmb.pack(side="left", padx=4)
        cmb.bind("<<ComboboxSelected>>", self.on_profile_change)
        self.lbl_profile_desc = tk.Label(
            f1b, text=PROFILES["标准"]["desc"], font=("Microsoft YaHei", 8), fg="#666", anchor="w")
        self.lbl_profile_desc.pack(side="left", padx=6, fill="x", expand=True)

        f2 = tk.Frame(top); f2.pack(fill="x", pady=6)
        tk.Label(f2, text="检测间隔(秒):", font=("Microsoft YaHei", 9)).pack(side="left")
        self.interval_var = tk.StringVar(value="1")
        tk.Entry(f2, textvariable=self.interval_var, width=7).pack(side="left", padx=3)
        tk.Label(f2, text="取一帧检测（漏检多就调小）", font=("Microsoft YaHei", 8), fg="#888").pack(side="left", padx=4)

        tk.Label(f2, text="置信度:", font=("Microsoft YaHei", 9)).pack(side="left", padx=(16, 0))
        self.conf_var = tk.StringVar(value="0.20")
        tk.Entry(f2, textvariable=self.conf_var, width=6).pack(side="left", padx=3)
        tk.Label(f2, text="调低=少漏检/多误报，调高=相反", font=("Microsoft YaHei", 8), fg="#888").pack(side="left", padx=3)

        tk.Label(f2, text="识别类别:", font=("Microsoft YaHei", 9)).pack(side="left", padx=(16, 0))
        self.group_vars = {g: tk.BooleanVar(value=True) for g in GROUPS}
        for g in GROUPS:
            tk.Checkbutton(f2, text=g, variable=self.group_vars[g], font=("Microsoft YaHei", 9)).pack(side="left", padx=2)

        f3 = tk.Frame(top); f3.pack(fill="x", pady=4)
        tk.Button(f3, text="选定识别区域(ROI)", command=self.choose_roi, width=18).pack(side="left", padx=3)
        self.lbl_roi = tk.Label(f3, text="未框选（默认全画面）", font=("Microsoft YaHei", 9), fg="#666")
        self.lbl_roi.pack(side="left", padx=8)
        self.save_snap_var = tk.BooleanVar(value=True)
        tk.Checkbutton(f3, text="保存识别截图", variable=self.save_snap_var, font=("Microsoft YaHei", 9)).pack(side="left", padx=16)

        # 控制按钮
        f4 = tk.Frame(top); f4.pack(fill="x", pady=(8, 2))
        self.btn_start = tk.Button(f4, text="▶ 开始识别", command=self.start_scan, width=14, bg="#2a7", fg="white")
        self.btn_start.pack(side="left", padx=3)
        self.btn_pause = tk.Button(f4, text="⏸ 暂停", command=self.pause_scan, width=10, state="disabled")
        self.btn_pause.pack(side="left", padx=3)
        self.btn_stop = tk.Button(f4, text="⏹ 停止", command=self.stop_scan, width=10, state="disabled")
        self.btn_stop.pack(side="left", padx=3)
        self.btn_clear = tk.Button(f4, text="清空记录", command=self.clear_records, width=10)
        self.btn_clear.pack(side="left", padx=3)
        self.prog = ttk.Progressbar(f4, mode="determinate", length=260)
        self.prog.pack(side="left", padx=10)
        self.lbl_prog = tk.Label(f4, text="就绪", font=("Microsoft YaHei", 9), fg="#333")
        self.lbl_prog.pack(side="left", padx=6)

        # 中部：播放器 + 识别记录
        mid = tk.Frame(self.root)
        mid.pack(fill="both", expand=True, padx=12, pady=6)
        left = tk.Frame(mid)
        left.pack(side="left", fill="both", expand=True)
        self.player = PlayerPanel(left)
        self.player.pack(fill="both", expand=True)

        right = ttk.LabelFrame(mid, text="识别记录（双击跳转到视频时间点）", padding=6)
        right.pack(side="right", fill="both", padx=(10, 0))
        cols = ("no", "time", "date", "clock", "groups", "detail")
        heads = ("序号", "视频时间点", "发生日期", "发生时间", "类别", "识别明细")
        widths = (46, 100, 96, 82, 90, 300)
        self.tree = ttk.Treeview(right, columns=cols, show="headings", height=20)
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="w")
        vsb = ttk.Scrollbar(right, orient="vertical", command=self.tree.yview)
        self.tree.config(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self.on_record_doubleclick)

        # 底部：导出
        bot = ttk.LabelFrame(self.root, text="导出与统计", padding=8)
        bot.pack(fill="x", padx=12, pady=(4, 10))
        tk.Button(bot, text="导出记录 CSV", command=self.export_csv, width=15).pack(side="left", padx=4)
        tk.Button(bot, text="打开输出文件夹", command=self.open_workdir, width=16).pack(side="left", padx=4)
        tk.Button(bot, text="识别统计", command=self.show_stats, width=12).pack(side="left", padx=4)
        self.lbl_status = tk.Label(bot, text="", font=("Microsoft YaHei", 9), fg="#080")
        self.lbl_status.pack(side="left", padx=14)

    # ---------- 内部逻辑 ----------
    def on_profile_change(self, event=None):
        """切换识别档位：自动填入推荐置信度，并即时告知检测器。"""
        name = self.profile_var.get()
        p = PROFILES.get(name)
        if not p:
            return
        self.conf_var.set(str(p["conf"]))
        self.lbl_profile_desc.config(text=p["desc"])
        if self.detector is not None:
            self.detector.set_profile(name)
            self.detector.conf = p["conf"]
        self.log("已切换档位：%s（%s）" % (name, p["desc"]))

    def _init_detector_lazy(self):
        profile = self.profile_var.get()
        def work():
            try:
                self.detector = Detector(profile=profile)
                self.root.after(0, lambda: self.lbl_status.config(text="AI 模型已就绪（CPU 推理）"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("模型加载失败", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def log(self, msg):
        self.lbl_status.config(text="[%s] %s" % (ts(), msg))

    def choose_video(self):
        path = filedialog.askopenfilename(
            title="选择要识别的视频",
            filetypes=[("视频文件", VIDEO_PATTERN), ("所有文件", "*.*")])
        if not path:
            return
        self.video_path = path
        self.lbl_video.config(text=os.path.basename(path))
        self.player.load(path)

    def choose_roi(self):
        if not self.video_path:
            messagebox.showinfo("提示", "请先选择视频")
            return
        cap = cv2.VideoCapture(self.video_path)
        ok, frame = cap.read()
        cap.release()
        if not ok:
            messagebox.showinfo("提示", "无法读取视频首帧")
            return
        dlg = ROIDialog(self.root, frame)
        self.root.wait_window(dlg)
        if dlg.result:
            self.roi = dlg.result
            self.lbl_roi.config(text="已框选：%s" % (self.roi,))
        else:
            self.roi = None
            self.lbl_roi.config(text="未框选（默认全画面）")

    def _ensure_store(self):
        if self.store is None:
            db = os.path.join(self.workdir, "识别记录.db")
            os.makedirs(self.workdir, exist_ok=True)
            self.store = RecordStore(db)
            self.refresh_records()

    def refresh_records(self):
        if not self.store:
            return
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, r in enumerate(self.store.all("video_ms"), 1):
            self.tree.insert("", "end", iid=str(r["id"]),
                             values=(i, r["video_time"], r["event_date"], r["event_time"],
                                     r["groups"], r["detail"]))

    def on_record_doubleclick(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        rid = int(sel[0])
        rows = [r for r in self.store.all() if r["id"] == rid]
        if rows:
            ms = rows[0]["video_ms"]
            if not self.player.cap or self.player.video_path != self.video_path:
                self.player.load(self.video_path)
            self.player.seek_to(ms)
            self.log("已跳转到 %s" % fmt_ms(ms))

    def start_scan(self):
        if not self.video_path:
            messagebox.showinfo("提示", "请先选择视频")
            return
        if self.detector is None:
            messagebox.showinfo("提示", "AI 模型正在加载，请稍候")
            return
        if self.scanner and self.scanner.running:
            messagebox.showinfo("提示", "正在识别中")
            return
        try:
            interval = float(self.interval_var.get())
            conf = float(self.conf_var.get())
            if interval <= 0 or not (0 < conf <= 1):
                raise ValueError
        except Exception:
            messagebox.showinfo("提示", "检测间隔需>0，置信度需在 0~1 之间")
            return
        groups_filter = [g for g in GROUPS if self.group_vars[g].get()]
        if not groups_filter:
            messagebox.showinfo("提示", "至少勾选一个识别类别")
            return
        self._ensure_store()
        os.makedirs(self.workdir, exist_ok=True)
        snap_dir = os.path.join(self.workdir, "截图") if self.save_snap_var.get() else None
        profile = self.profile_var.get()
        self.detector.set_profile(profile)
        self.detector.conf = conf   # 档位给出推荐值，用户在输入框里改过则以用户输入为准

        self.prog["value"] = 0
        self.btn_start.config(state="disabled")
        self.btn_pause.config(state="normal")
        self.btn_stop.config(state="normal")
        cb = {
            "started": self._cb_started,
            "progress": self._cb_progress,
            "found": self._cb_found,
            "done": self._cb_done,
            "stopped": self._cb_stopped,
            "error": self._cb_error,
        }
        self.scanner = Scanner(self.detector, self.store, cb)
        self.scanner.start(self.video_path, interval, self.roi, None,
                           self.save_snap_var.get(), snap_dir, conf, groups_filter)
        self.log("开始识别：档位 %s / 间隔 %.1f 秒 / 置信度 %.2f" % (profile, interval, conf))

    # 回调（识别线程 → UI 线程，用 after 转发）
    def _cb_started(self, dur_ms, total, fps, step):
        text = ("总时长 %s" % fmt_ms_short(dur_ms)) if dur_ms > 0 else "时长未知（流式/TS），按已处理时间显示"
        self.root.after(0, lambda: self.lbl_prog.config(text=text))

    def _cb_progress(self, cur, dur, fi, total):
        def ui():
            if dur > 0:
                self.prog["value"] = min(100, cur / dur * 100)
                self.lbl_prog.config(text="%s / %s" % (fmt_ms_short(cur), fmt_ms_short(dur)))
            else:
                # TS 流帧数未知：进度条按已处理帧数近似推进，文字显示已处理时间
                self.prog["value"] = min(100, (fi % 100000) / 1000.0)
                self.lbl_prog.config(text="已处理 %s（时长未知）" % fmt_ms_short(cur))
        self.root.after(0, ui)

    def _cb_found(self, count, video_ms, groups, detail, snap):
        def ui():
            self.log("发现 #%d %s %s" % (count, fmt_ms_short(video_ms), groups))
            self.refresh_records()
        self.root.after(0, ui)

    def _cb_done(self, count, stopped):
        self.root.after(0, lambda: (
            self.log("识别完成，共 %d 条记录%s" % (count, "（已手动停止）" if stopped else "")),
            self.btn_start.config(state="normal"),
            self.btn_pause.config(state="disabled"),
            self.btn_stop.config(state="disabled")))

    def _cb_stopped(self):
        pass

    def _cb_error(self, msg):
        self.root.after(0, lambda: (self.log("错误：" + msg[:80]), messagebox.showerror("识别错误", msg)))

    def pause_scan(self):
        if self.scanner and self.scanner.running:
            if self.btn_pause.cget("text").startswith("⏸"):
                self.scanner.pause()
                self.btn_pause.config(text="▶ 继续")
                self.log("已暂停")
            else:
                self.scanner.resume()
                self.btn_pause.config(text="⏸ 暂停")
                self.log("继续识别")

    def stop_scan(self):
        if self.scanner:
            self.scanner.stop()
            self.log("正在停止...")

    def clear_records(self):
        if not self.store:
            return
        if messagebox.askyesno("确认", "确定清空所有识别记录吗？（截图文件不删除）"):
            self.store.clear()
            self.refresh_records()
            self.log("记录已清空")

    def export_csv(self):
        self._ensure_store()
        out = filedialog.asksaveasfilename(
            title="导出识别记录", defaultextension=".csv",
            initialfile="识别记录_%s.csv" % datetime.datetime.now().strftime("%Y%m%d_%H%M"),
            filetypes=[("CSV 表格", "*.csv")])
        if out:
            n = self.store.export_csv(out)
            self.log("已导出 %d 条记录" % n)

    def open_workdir(self):
        os.makedirs(self.workdir, exist_ok=True)
        try:
            os.startfile(self.workdir)
        except Exception:
            pass

    def show_stats(self):
        self._ensure_store()
        rows = self.store.all()
        counts = {g: 0 for g in GROUPS}
        for r in rows:
            for g in r["groups"].split("/"):
                if g in counts:
                    counts[g] += 1
        msg = "识别记录共 %d 条\n\n" % len(rows)
        for g in GROUPS:
            msg += "  %s：%d 条\n" % (g, counts[g])
        messagebox.showinfo("识别统计", msg)


# ---------- 自检 ----------
def selftest():
    import tempfile
    results = []
    def chk(name, cond, extra=""):
        results.append((name, bool(cond), extra))
    from ai_core import (Detector, class_to_group, class_to_label, nms, letterbox,
                         make_slices, PROFILES, DEVICE_IDS)
    from scanner import RecordStore, fmt_ms, calc_video_ms
    chk("COCO 映射-人物", class_to_group(0) == "人物")
    chk("COCO 映射-车辆", class_to_group(2) == "车辆" and class_to_group(5) == "车辆")
    chk("COCO 映射-动物", class_to_group(15) == "动物" and class_to_group(16) == "动物")
    chk("COCO 映射-其他", class_to_group(64) == "其他")
    chk("设备类映射", 67 in DEVICE_IDS and class_to_group(67) == "其他" and class_to_label(67) == "cell phone")
    chk("识别档位完整", len(PROFILES) == 4 and "超精细" in PROFILES and PROFILES["标准"]["conf"] == 0.20)
    a = np.array([[0, 0, 10, 10], [1, 1, 11, 11]], np.float32)
    chk("NMS 去重", len(nms(a, np.array([0.9, 0.8]), 0.4)) == 1)
    sl = make_slices(np.zeros((120, 160, 3), np.uint8), 2)
    chk("切片推理-2x2", len(sl) == 4 and sl[0][1] == 0 and sl[0][2] == 0)
    canvas, r, px, py = letterbox(np.zeros((480, 640, 3), np.uint8), 640)
    chk("letterbox 尺寸", canvas.shape == (640, 640, 3) and r == 1.0)
    chk("时间格式化", fmt_ms(3661500) == "01:01:01.500")
    # TS / 大文件时间戳
    chk("TS时间戳-归一化", calc_video_ms(90000, 90000, 0, 50, 25) == 0.0)
    chk("TS时间戳-正常递增", abs(calc_video_ms(94000, 90000, 1, 50, 25) - 4000) < 1)
    chk("TS时间戳-跳变回退", calc_video_ms(1, 90000, 5, 50, 25) == 10000.0)
    chk("TS时间戳-POS无效", calc_video_ms(0, 0, 3, 50, 25) == 6000.0)
    chk("TS时间戳-长视频漂移", calc_video_ms(9.0e7 + 3600000, 9.0e7, 100, 50, 25) == 200000.0)
    db = os.path.join(tempfile.gettempdir(), "_va_selftest.db")
    if os.path.exists(db): os.remove(db)
    st = RecordStore(db)
    st.add("v.mp4", 1000, "00:00:01.000", "2026-12-11", "10:00:01", "人物", "人", "x.jpg")
    chk("记录写入", len(st.all()) == 1)
    st.clear()
    chk("记录清空", len(st.all()) == 0)
    # 真实图片检测
    p = resource_path(os.path.join("model", "test_street.jpg"))
    if os.path.exists(p):
        img = cv2.imread(p)
        d = Detector(profile="标准")
        dets = d.detect(img)
        gs = set(x[0] for x in dets)
        chk("实测-检测到人物", "人物" in gs, str(gs))
        chk("实测-检测到车辆", "车辆" in gs, str(gs))
        chk("档位切换生效", d.set_profile("精细") and d.size == 960 and d.slice_mode == 0)
        d.set_profile("超精细")
        dets_fine = d.detect(img)
        chk("实测-超精细可运行", isinstance(dets_fine, list) and len(dets_fine) >= 0,
            "标准%d个/超精细%d个" % (len(dets), len(dets_fine)))
    passed = sum(1 for _, ok, _ in results if ok)
    lines = ["=== 自检 %d/%d ===" % (passed, len(results))]
    for name, ok, extra in results:
        lines.append("  %s %s %s" % ("OK" if ok else "FAIL", name, extra))
    text = "\n".join(lines)
    print(text)
    # 窗口版 exe 无控制台，结果写文件以便验证
    try:
        out = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "_selftest_result.txt")
        with open(out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass
    return passed == len(results)


def main():
    if "--selftest" in sys.argv:
        try:
            ok = selftest()
        except Exception:
            import traceback
            try:
                out = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "_selftest_result.txt")
                with open(out, "w", encoding="utf-8") as f:
                    f.write("SELFTEST EXCEPTION:\n" + traceback.format_exc())
            except Exception:
                pass
            ok = False
        sys.exit(0 if ok else 1)
    root = tk.Tk()
    app = App(root)   # noqa: F841
    root.mainloop()


if __name__ == "__main__":
    main()
