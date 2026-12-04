# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['simple_browser_diag.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['PyQt6.QAxContainer', 'PyQt6.QtGui', 'PyQt6.QtNetwork'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PyQt6.QtWebEngineCore', 'PyQt6.QtWebEngineWidgets', 'PyQt6.Qt3DCore', 'PyQt6.QtMultimedia', 'PyQt6.QtQuick', 'PyQt6.QtQml'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='简单浏览器-诊断版',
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
)
