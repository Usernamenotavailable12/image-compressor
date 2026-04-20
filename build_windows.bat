@echo off
REM ─────────────────────────────────────────────────────────────────────────────
REM  build_windows.bat  —  Compile imgpress.py → imgpress.exe
REM  Requirements: Python 3.9+ with pip  (https://python.org)
REM ─────────────────────────────────────────────────────────────────────────────

echo [1/3] Installing dependencies...
pip install --upgrade pillow pyinstaller
if errorlevel 1 (
    echo ERROR: pip install failed. Make sure Python is in PATH.
    pause & exit /b 1
)

echo.
echo [2/3] Building imgpress.exe ...
pyinstaller ^
    --onefile ^
    --console ^
    --name imgpress ^
    --strip ^
    imgpress.py
if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    pause & exit /b 1
)

echo.
echo [3/3] Done!
echo.
echo   Executable : dist\imgpress.exe
echo.
echo   Quick test:
echo     dist\imgpress.exe --help
echo     dist\imgpress.exe photo.png -o compressed\ -q 80
echo.
pause
