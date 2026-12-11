# -*- mode: python ; coding: utf-8 -*-
import os
# 打包前把 BASE 改成你本机存放本源码的目录
BASE = os.environ.get('VIDEO_AI_BASE', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

a = Analysis(
    [os.path.join(BASE, 'video_ai_app.py')],
    pathex=[BASE],
    binaries=[],
    datas=[
        (os.path.join(BASE, 'model', 'yolo11n.onnx'), 'model'),
        (os.path.join(BASE, 'model', 'test_street.jpg'), 'model'),
        (os.path.join(BASE, 'app.ico'), '.'),
    ],
    hiddenimports=['onnxruntime', 'cv2', 'PIL', 'numpy', 'sqlite3'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['torch', 'tensorflow', 'matplotlib'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='视频AI识别分析器',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(BASE, 'app.ico'),
)
