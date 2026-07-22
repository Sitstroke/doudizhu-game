@echo off
set PYTHON_EXE="D:\网页中的软件下载\Python\Python\python.exe"

rem 检查 Python 是否存在
if not exist %PYTHON_EXE% (
    echo Python 未找到，请先安装 Python
    pause
    exit /b 1
)

echo 正在检查 Pygame 环境...
%PYTHON_EXE% -c "import pygame; print('Pygame version:', pygame.version.ver)"
if errorlevel 1 (
    echo 正在安装 Pygame...
    %PYTHON_EXE% -m pip install pygame==2.5.2
    if errorlevel 1 (
        echo Pygame 安装失败
        pause
        exit /b 1
    )
)

echo 正在启动斗地主游戏...
%PYTHON_EXE% main.py
pause