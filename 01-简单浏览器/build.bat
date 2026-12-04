@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在打包 简单浏览器 绿色版...
pyinstaller --noconfirm --clean --onefile --windowed ^
  --name "简单浏览器" ^
  --hidden-import PyQt6.QAxContainer ^
  --hidden-import PyQt6.QtGui ^
  --hidden-import PyQt6.QtNetwork ^
  --exclude-module PyQt6.QtWebEngineCore ^
  --exclude-module PyQt6.QtWebEngineWidgets ^
  --exclude-module PyQt6.Qt3DCore ^
  --exclude-module PyQt6.QtMultimedia ^
  --exclude-module PyQt6.QtQuick ^
  --exclude-module PyQt6.QtQml ^
  simple_browser.py
echo.
echo 打包完成，exe 在 dist 目录。
pause
