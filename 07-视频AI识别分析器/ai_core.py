# -*- coding: utf-8 -*-
"""
视频 AI 识别分析器 —— 核心检测引擎（v1.1 精度增强版）
==========================================================
基于 YOLO11n ONNX + onnxruntime(CPU)，零 torch 依赖，老机器也能跑。
把 COCO 80 类映射为四大类：人物 / 车辆 / 动物 / 其他。

v1.1 改进：
1. 识别档位：快速 / 标准 / 精细 / 超精细，用户自行权衡速度与召回；
2. NMS 改为按 COCO 具体类别去重（原来按四大类，"其他"里手机/电视/电脑会互相抑制）；
3. 新增重叠切片推理（tiling），监控画面里的小目标、远处人员显著提升；
4. 默认置信度从 0.35 降到 0.20，先召回再让用户按需要调高。
"""
import os
import sys
import cv2
import numpy as np

try:
    import onnxruntime as ort
except ImportError:
    ort = None

# ---------- 资源路径（兼容源码运行与 PyInstaller 打包） ----------
def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)

# ---------- 识别档位 ----------
# size: 输入分辨率（越大越能看清小目标）
# slice: 重叠切片数，0=不切片，2=2x2，3=3x3（越精细越慢）
# conf: 建议默认置信度（用户仍可在界面手动改）
PROFILES = {
    "快速":   {"size": 640,  "slice": 0, "conf": 0.35, "desc": "最快，适合大目标、近距离画面"},
    "标准":   {"size": 640,  "slice": 0, "conf": 0.20, "desc": "推荐：比快速更灵敏，速度基本不变"},
    "精细":   {"size": 960,  "slice": 0, "conf": 0.15, "desc": "提高分辨率，远处人员/小设备更容易识别"},
    "超精细": {"size": 640,  "slice": 2, "conf": 0.12, "desc": "2x2 重叠切片，小目标召回最强，约慢 4~5 倍"},
}
PROFILE_NAMES = tuple(PROFILES.keys())

# ---------- COCO 80 类 ----------
COCO_NAMES = [
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck",
    "boat", "traffic light", "fire hydrant", "stop sign", "parking meter", "bench",
    "bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra",
    "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
    "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove",
    "skateboard", "surfboard", "tennis racket", "bottle", "wine glass", "cup",
    "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange",
    "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
    "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
    "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
    "toothbrush",
]

# 四大类映射
PERSON_IDS = {0}
VEHICLE_IDS = {1, 2, 3, 4, 5, 6, 7, 8}          # 自行车/汽车/摩托/飞机/公交/火车/卡车/船
ANIMAL_IDS = {14, 15, 16, 17, 18, 19, 20, 21, 22, 23}  # 鸟猫狗马羊牛象熊斑马长颈鹿
# 常见"设备"类（仍归入"其他"，但单独列出便于识别明细与后续扩展）
DEVICE_IDS = {62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72}  # tv/laptop/鼠标/遥控/键盘/手机/微波炉/烤箱/烤面包机/水槽/冰箱

def class_to_group(cls_id):
    if cls_id in PERSON_IDS:
        return "人物"
    if cls_id in VEHICLE_IDS:
        return "车辆"
    if cls_id in ANIMAL_IDS:
        return "动物"
    return "其他"

def class_to_label(cls_id):
    return COCO_NAMES[cls_id] if 0 <= cls_id < len(COCO_NAMES) else str(cls_id)

GROUPS = ("人物", "车辆", "动物", "其他")


def letterbox(img, size=640):
    """等比缩放 + 灰边填充到 size×size，返回 (画布, 缩放比, 左pad, 上pad)。"""
    h, w = img.shape[:2]
    r = min(size / h, size / w)
    new_w, new_h = int(round(w * r)), int(round(h * r))
    interp = cv2.INTER_AREA if r < 1 else cv2.INTER_LINEAR
    resized = cv2.resize(img, (new_w, new_h), interpolation=interp)
    canvas = np.full((size, size, 3), 114, dtype=np.uint8)
    pad_x, pad_y = (size - new_w) // 2, (size - new_h) // 2
    canvas[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized
    return canvas, r, pad_x, pad_y


def make_slices(img, n, overlap=0.15):
    """
    把画面切成 n×n 个重叠块。返回 [(子图, offset_x, offset_y), ...]
    重叠区让跨越边界的目标至少在一块里完整出现。
    """
    h, w = img.shape[:2]
    if n <= 1:
        return [(img, 0, 0)]
    cw = max(1, int(round(w * (1.0 + (n - 1) * overlap) / n)))
    ch = max(1, int(round(h * (1.0 + (n - 1) * overlap) / n)))
    xs = [int(round(i * (w - cw) / (n - 1))) for i in range(n)] if w > cw else [0]
    ys = [int(round(i * (h - ch) / (n - 1))) for i in range(n)] if h > ch else [0]
    out = []
    for y in ys:
        for x in xs:
            out.append((img[y:y + ch, x:x + cw], x, y))
    return out


def nms(boxes, scores, iou_thres):
    """单类别 NMS，纯 numpy。boxes: (N,4) xyxy。"""
    if len(boxes) == 0:
        return []
    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = np.maximum(0, x2 - x1) * np.maximum(0, y2 - y1)
    order = scores.argsort()[::-1]
    keep = []
    while order.size > 0:
        i = order[0]
        keep.append(i)
        if order.size == 1:
            break
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.maximum(0, xx2 - xx1) * np.maximum(0, yy2 - yy1)
        union = areas[i] + areas[order[1:]] - inter + 1e-6
        iou = inter / union
        order = order[1:][iou <= iou_thres]
    return keep


class Detector:
    """YOLO11n 检测器（CPU）。线程内复用 session。"""

    def __init__(self, model_path=None, conf=0.20, iou=0.45, size=640,
                 providers=None, slice_mode=0, profile=None):
        if ort is None:
            raise RuntimeError("缺少 onnxruntime，无法进行 AI 识别")
        if profile:
            p = PROFILES.get(profile)
            if p:
                size = p["size"]
                slice_mode = p["slice"]
                conf = p["conf"]
        self.model_path = model_path or resource_path(os.path.join("model", "yolo11n.onnx"))
        if not os.path.exists(self.model_path):
            raise FileNotFoundError("找不到模型文件：%s" % self.model_path)
        self.conf = float(conf)
        self.iou = float(iou)
        self.size = int(size)
        self.slice_mode = int(slice_mode)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = max(1, min(4, (os.cpu_count() or 2)))
        prov = providers or ["CPUExecutionProvider"]
        self.session = ort.InferenceSession(self.model_path, sess_options=opts, providers=prov)
        self.in_name = self.session.get_inputs()[0].name

    def set_profile(self, name):
        """切换识别档位（不重建 session，立刻生效）。"""
        p = PROFILES.get(name)
        if not p:
            return False
        self.size = p["size"]
        self.slice_mode = p["slice"]
        self.conf = p["conf"]
        return True

    def _infer(self, img):
        """对一张图做单次推理，返回 (boxes, cls_ids, confs)，坐标已换算到该图原图尺度。"""
        h, w = img.shape[:2]
        canvas, r, pad_x, pad_y = letterbox(img, self.size)
        x = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        out = self.session.run(None, {self.in_name: x})[0]   # (1,84,8400)
        data = out[0].T                                       # (8400,84)
        boxes_raw, cls_scores = data[:, :4], data[:, 4:]
        cls_ids = cls_scores.argmax(axis=1)
        confs = cls_scores[np.arange(len(cls_ids)), cls_ids]
        mask = confs >= self.conf
        if not mask.any():
            return np.zeros((0, 4), np.float32), np.zeros((0,), np.int64), np.zeros((0,), np.float32)
        boxes_raw, cls_ids, confs = boxes_raw[mask], cls_ids[mask], confs[mask]
        cx, cy, bw, bh = boxes_raw[:, 0], boxes_raw[:, 1], boxes_raw[:, 2], boxes_raw[:, 3]
        x1 = (cx - bw / 2 - pad_x) / r
        y1 = (cy - bh / 2 - pad_y) / r
        x2 = (cx + bw / 2 - pad_x) / r
        y2 = (cy + bh / 2 - pad_y) / r
        x1 = np.clip(x1, 0, w); y1 = np.clip(y1, 0, h)
        x2 = np.clip(x2, 0, w); y2 = np.clip(y2, 0, h)
        return np.stack([x1, y1, x2, y2], axis=1).astype(np.float32), cls_ids, confs

    def detect(self, bgr, roi=None):
        """
        检测一帧。roi: (x1,y1,x2,y2) 画面像素坐标，只保留中心点落在 ROI 内的目标。
        返回 [(group, label, conf, (x1,y1,x2,y2)), ...]
        """
        h, w = bgr.shape[:2]
        all_b, all_c, all_s = [], [], []
        # 整帧推理：保住大目标；切片推理：补回小目标。两者结果合并后统一去重。
        parts = [(bgr, 0, 0)]
        if self.slice_mode > 1:
            parts.extend(make_slices(bgr, self.slice_mode))
        for sub, ox, oy in parts:
            b, c, s = self._infer(sub)
            if len(b):
                b = b.copy()
                b[:, 0] += ox; b[:, 2] += ox
                b[:, 1] += oy; b[:, 3] += oy
                b[:, 0::2] = np.clip(b[:, 0::2], 0, w)
                b[:, 1::2] = np.clip(b[:, 1::2], 0, h)
                all_b.append(b); all_c.append(c); all_s.append(s)
        if not all_b:
            return []
        boxes = np.concatenate(all_b)
        cls_ids = np.concatenate(all_c)
        confs = np.concatenate(all_s)

        results = []
        # 关键改进：按 COCO 具体类别去重，而不是按四大类
        for cid in np.unique(cls_ids):
            idx = np.where(cls_ids == cid)[0]
            gb, gc = boxes[idx], confs[idx]
            keep = nms(gb, gc, self.iou)
            for k in keep:
                bx = gb[k]
                cxx, cyy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
                if roi is not None:
                    rx1, ry1, rx2, ry2 = roi
                    if not (rx1 <= cxx <= rx2 and ry1 <= cyy <= ry2):
                        continue
                cid_i = int(cid)
                results.append((class_to_group(cid_i), class_to_label(cid_i),
                                float(gc[k]), tuple(float(v) for v in bx)))
        results.sort(key=lambda t: -t[2])
        return results

    def detect_group_counts(self, bgr, roi=None):
        """返回 {大类: 数量}，用于快速统计。"""
        dets = self.detect(bgr, roi)
        counts = {g: 0 for g in GROUPS}
        for g, _, _, _ in dets:
            counts[g] += 1
        return counts


# ---------- 自测 ----------
if __name__ == "__main__":
    import time
    d = Detector()
    print("model:", d.model_path)
    path = resource_path(os.path.join("model", "test_street.jpg"))
    if os.path.exists(path):
        img = cv2.imread(path)
        for name in PROFILE_NAMES:
            d.set_profile(name)
            t = time.time()
            dets = d.detect(img)
            print("%-4s %.0fms %d objects: %s" % (
                name, (time.time() - t) * 1000, len(dets),
                ", ".join("%s/%s %.2f" % (g, l, c) for g, l, c, _ in dets[:6])))
    else:
        print("no test image")
