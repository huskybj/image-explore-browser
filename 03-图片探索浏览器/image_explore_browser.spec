# -*- mode: python ; coding: utf-8 -*-
import os
import webview

webview_lib = os.path.join(os.path.dirname(webview.__file__), 'lib')

a = Analysis(
    ['image_explore_browser.py'],
    pathex=[],
    binaries=[
        (os.path.join(webview_lib, 'Microsoft.Web.WebView2.Core.dll'), '.'),
        (os.path.join(webview_lib, 'Microsoft.Web.WebView2.WinForms.dll'), '.'),
    ],
    datas=[],
    hiddenimports=[
        'clr', 'pythonnet',
        'webview', 'webview.platforms', 'webview.platforms.edgechromium',
        'System', 'System.Windows.Forms', 'System.Drawing', 'System.Threading',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PyQt6', 'PyQt5', 'tkinter'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='图片探索浏览器',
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
