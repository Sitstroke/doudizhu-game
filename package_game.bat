@echo off
cd /d "%~dp0"
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --windowed --onefile --name doudizhu main.py
pause
