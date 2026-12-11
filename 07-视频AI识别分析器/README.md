# 视频 AI 识别分析器

> 作者：散步的哈士奇，只为你最简单的需求而做！

给一段视频，按你设定的时间间隔自动取帧，用 AI 识别画面里的人物 / 车辆 / 动物 / 其他，
把每次发现的时间点、类别明细、截图记录下来；内置预览播放器，可双击记录跳转到对应时间点，
还能按时间点截取片段、拍照、导出 CSV 表格。纯 CPU 推理，绿色免安装。

## 源码说明

- `ai_core.py` —— 检测引擎：YOLO11n ONNX 推理、COCO 类别到四大类的映射、按类别去重、重叠切片推理
- `scanner.py` —— 后台扫描线程：按间隔取帧、SQLite + CSV 双写记录、截图保存、进度回调
- `video_ai_app.py` —— 主程序：界面、预览播放器、ROI 框选、片段截取、识别统计、自检
- `make_icon.py` —— 生成专属图标（青紫渐变 + 取景框 + AI 扫描眼）
- `spec/` —— PyInstaller 打包配置

源码已脱敏，不含任何密钥、账号或个人路径。识别完全在本地进行，不联网、不上传视频。

## 运行

```bat
pip install onnxruntime opencv-python numpy pillow
python video_ai_app.py
```

首次运行前，把 `yolo11n.onnx` 放到 `model/` 目录。模型为二进制文件，未随源码上传，
可从 Ultralytics 官方发布页下载：

```
https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.onnx
```

测试图片 `test_street.jpg` 同样未随源码上传，没有它不影响运行，只是自检时跳过实测项。

## 打包 exe（可选）

在源码根目录执行（把 `BASE` 环境变量指向源码目录）：

```bat
set VIDEO_AI_BASE=%cd%
pyinstaller spec/视频AI识别分析器.spec --distpath dist --workpath build --noconfirm
```

打包好的绿色版 exe 已内置模型，无需额外放置文件。

## 关于识别精度

内置的是 ultralytics 的 COCO 预训练模型，只认识 COCO 数据集覆盖的常见物体
（人、车、动物、手机、电脑、家具等）。工业机械臂、仪表盘、叉车等专用设备不在
训练类别里，任何档位都识别不出，需要换用专用模型重新训练。

界面提供多档识别强度：低档最快，高档会做重叠切片推理以提升小目标召回，速度会慢一些。
漏检多时，可调低置信度、缩小取帧间隔，或框选目标所在的画面区域。

## 许可证

仅供个人学习研究使用，识别结果仅供参考，不作为任何正式凭证或执法依据。
