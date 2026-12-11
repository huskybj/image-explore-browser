# -*- coding: utf-8 -*-
"""
视频扫描器 —— 按设定间隔取帧、后台 AI 识别、记录结果。
设计目标：长视频不退出、不假死、不内存爆炸；UI 线程与识别线程彻底解耦。
"""
import os
import cv2
import csv
import time
import sqlite3
import threading
import datetime

from ai_core import GROUPS


def imwrite_unicode(path, img):
    """cv2.imwrite 不支持中文路径，用 imencode + tofile 绕过。"""
    ext = os.path.splitext(path)[1] or ".jpg"
    ok, buf = cv2.imencode(ext, img)
    if ok:
        buf.tofile(path)
    return ok


def fmt_ms(ms):
    """毫秒 -> HH:MM:SS.mmm"""
    ms = int(ms)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, mm = divmod(rem, 1000)
    return "%02d:%02d:%02d.%03d" % (h, m, s, mm)


def fmt_ms_short(ms):
    ms = int(ms)
    h, rem = divmod(ms, 3600000)
    m, s = divmod(rem // 1000, 60)
    return "%02d:%02d:%02d" % (h, m, s)


def calc_video_ms(pos_ms, pos_base, sample_idx, step, fps, prev_ms=-1.0):
    """
    稳健计算视频内时间点（毫秒）—— 大文件 / TS 传输流专用。

    TS 常见的两个坑：
      1. PTS 不从 0 开始（可能从几秒甚至几十小时起算）→ 用 pos_base 归一化；
      2. POS_MSEC 不递增 / 跳变 / 恒为 0 → 回退到「采样序号 × 间隔」推算。

    sample_idx: 第几次采样（从 0 开始），step: 每次采样跨过的帧数。
    """
    frame_ms = (sample_idx * step / fps * 1000.0) if fps > 0 else 0.0
    if pos_ms and pos_ms > 0:
        v = float(pos_ms) - float(pos_base)
        # 合理性：非负、不倒退、与帧推算偏差不超过「2秒 + 5%」；
        # 5% 允许长视频里帧率/丢帧造成的累积漂移，同时挡住 TS 时间戳的荒谬跳变。
        tolerance = 2000.0 + frame_ms * 0.05
        if v >= 0 and v >= prev_ms - 1.0 and abs(v - frame_ms) <= tolerance:
            return v
    return frame_ms


class RecordStore:
    """SQLite + CSV 双写，线程安全（写操作加锁）。"""

    def __init__(self, db_path):
        self.db_path = db_path
        self.lock = threading.Lock()
        conn = sqlite3.connect(db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video TEXT,
                video_ms INTEGER,
                video_time TEXT,
                event_date TEXT,
                event_time TEXT,
                groups TEXT,
                detail TEXT,
                snap TEXT
            )
        """)
        conn.commit()
        conn.close()

    def add(self, video, video_ms, video_time, event_date, event_time, groups, detail, snap):
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            conn.execute(
                "INSERT INTO events(video,video_ms,video_time,event_date,event_time,groups,detail,snap) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (video, int(video_ms), video_time, event_date, event_time, groups, detail, snap))
            conn.commit()
            conn.close()

    def all(self, order="id"):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute("SELECT * FROM events ORDER BY %s" % order)]
        conn.close()
        return rows

    def clear(self):
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            conn.execute("DELETE FROM events")
            conn.commit()
            conn.close()

    def export_csv(self, csv_path):
        rows = self.all("video_ms")
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["序号", "来源视频", "视频时间点", "发生日期", "发生时间",
                        "人物/车辆/动物/其他", "识别明细", "截图文件"])
            for i, r in enumerate(rows, 1):
                w.writerow([i, r["video"], r["video_time"], r["event_date"], r["event_time"],
                            r["groups"], r["detail"], r["snap"]])
        return len(rows)


class Scanner:
    """
    后台扫描线程。回调都通过 callbacks（由 UI 层用 root.after 安全转发）。
    """

    def __init__(self, detector, store, callbacks=None):
        self.detector = detector
        self.store = store
        self.cb = callbacks or {}
        self._thread = None
        self._stop = threading.Event()
        self._pause = threading.Event()
        self.running = False
        self.finished_count = 0

    def _emit(self, name, *args):
        fn = self.cb.get(name)
        if fn:
            try:
                fn(*args)
            except Exception:
                pass

    def start(self, video_path, interval_sec=2.0, roi=None, base_dt=None,
              save_snaps=True, snap_dir=None, min_conf=0.35, groups_filter=None):
        if self.running:
            return False
        self._stop.clear()
        self._pause.clear()
        self.finished_count = 0
        self._thread = threading.Thread(
            target=self._run,
            args=(video_path, interval_sec, roi, base_dt, save_snaps, snap_dir,
                  min_conf, groups_filter),
            daemon=True)
        self._thread.start()
        return True

    def pause(self):
        self._pause.set()

    def resume(self):
        self._pause.clear()

    def stop(self):
        self._stop.set()
        self._pause.clear()

    def _run(self, video_path, interval_sec, roi, base_dt, save_snaps,
             snap_dir, min_conf, groups_filter):
        self.running = True
        cap = None
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                self._emit("error", "无法打开视频：%s" % video_path)
                return
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            duration_ms = (total / fps * 1000) if fps > 0 else 0
            step = max(1, int(round(interval_sec * fps)))
            if base_dt is None:
                base_dt = datetime.datetime.fromtimestamp(os.path.getmtime(video_path))
            if snap_dir and save_snaps:
                os.makedirs(snap_dir, exist_ok=True)
            self._emit("started", duration_ms, total, fps, step)

            frame_idx = 0
            sample_idx = 0            # 第几次采样，用于稳健时间推算
            pos_base = None           # 首帧 POS_MSEC，用于 TS 时间戳归一化
            prev_video_ms = -1.0
            last_emit = time.time()
            while not self._stop.is_set():
                # 暂停：低频轮询，不占用 CPU
                while self._pause.is_set() and not self._stop.is_set():
                    time.sleep(0.05)
                if self._stop.is_set():
                    break

                ok = True
                # 跳过 interval-1 帧：grab 不解出图像，比 read 快
                for _ in range(step - 1):
                    if not cap.grab():
                        ok = False
                        break
                    frame_idx += 1
                if not ok or self._stop.is_set():
                    break
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                frame_idx += 1

                pos_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
                if pos_base is None and pos_ms and pos_ms > 0:
                    pos_base = pos_ms   # 记住首帧时间戳基准（TS 常不从 0 开始）
                video_ms = calc_video_ms(
                    pos_ms, pos_base or 0.0, sample_idx, step, fps, prev_video_ms)
                prev_video_ms = video_ms
                sample_idx += 1

                dets = self.detector.detect(frame, roi)
                # 过滤低置信度 + 指定大类
                dets = [d for d in dets if d[2] >= min_conf]
                if groups_filter:
                    dets = [d for d in dets if d[0] in groups_filter]

                if dets:
                    counts = {g: 0 for g in GROUPS}
                    detail_parts = []
                    for g, label, conf, box in dets:
                        counts[g] += 1
                        detail_parts.append("%s(%s %.2f)" % (g, label, conf))
                    present = [g for g in GROUPS if counts[g] > 0]
                    groups_str = "/".join(present)
                    detail_str = "，".join(detail_parts)
                    ev_dt = base_dt + datetime.timedelta(milliseconds=video_ms)
                    snap_rel = ""
                    if save_snaps and snap_dir:
                        snap_name = "snap_%s.jpg" % fmt_ms(video_ms).replace(":", "").replace(".", "_")
                        snap_path = os.path.join(snap_dir, snap_name)
                        imwrite_unicode(snap_path, frame)
                        snap_rel = snap_name
                    self.store.add(
                        os.path.basename(video_path), int(video_ms),
                        fmt_ms(video_ms), ev_dt.strftime("%Y-%m-%d"),
                        ev_dt.strftime("%H:%M:%S"), groups_str, detail_str, snap_rel)
                    self.finished_count += 1
                    self._emit("found", self.finished_count, video_ms, groups_str,
                               detail_str, snap_rel)

                # 进度：每 0.25 秒最多发一次，避免刷爆 UI
                if time.time() - last_emit >= 0.25:
                    last_emit = time.time()
                    self._emit("progress", video_ms, duration_ms, frame_idx, total)

                # 让出时间片给 UI，避免界面假死
                time.sleep(0.003)

            self._emit("progress", video_ms if 'video_ms' in dir() else 0,
                       duration_ms, frame_idx, total)
            self._emit("done", self.finished_count, self._stop.is_set())
        except Exception as e:
            import traceback
            self._emit("error", "扫描异常：%s" % traceback.format_exc()[-500:])
        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
            self.running = False
            self._emit("stopped")


# ---------- 自测（不依赖 UI） ----------
if __name__ == "__main__":
    import tempfile
    from ai_core import Detector

    print("--- RecordStore 自测 ---")
    db = os.path.join(tempfile.gettempdir(), "_va_test.db")
    if os.path.exists(db):
        os.remove(db)
    st = RecordStore(db)
    st.add("v.mp4", 1500, "00:00:01.500", "2026-12-11", "10:00:01", "人物/车辆", "人物(person) 车辆(car)", "a.jpg")
    rows = st.all()
    print("rows:", len(rows), rows[0]["groups"])
    csvp = os.path.join(tempfile.gettempdir(), "_va_test.csv")
    print("csv:", st.export_csv(csvp), "行")
    st.clear()
    print("after clear:", len(st.all()))
    print("fmt:", fmt_ms(3661500))
    print("OK")
