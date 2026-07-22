@echo off
echo 正在启动斗地主游戏...
powershell -Command "& { 
    $pythonPath = 'D:\网页中的软件下载\Python\Python\python.exe';
    if (Test-Path $pythonPath) {
        Write-Host 'Python 路径正确';
        & $pythonPath -c 'import pygame' 2>$null;
        if ($LASTEXITCODE -ne 0) {
            Write-Host '正在安装 Pygame...';
            & $pythonPath -m pip install pygame==2.5.2;
        }
        Write-Host '启动游戏...';
        & $pythonPath main.py;
    } else {
        Write-Host 'Python 未找到';
    }
    Read-Host '按 Enter 键退出...';
}"
pause