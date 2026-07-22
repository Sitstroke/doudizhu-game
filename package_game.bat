@echo off
cd /d "%~dp0"
echo 安装PyInstaller...
pip install pyinstaller
echo 打包游戏...
pyinstaller --onefile --windowed main.py
echo 打包完成！
pause