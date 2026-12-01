@echo off
cd /d "%~dp0"
title Build PYTHON FLASK LAUNCHER (.exe)
echo ========================================================
echo   BUILDING PYTHON FLASK LAUNCHER TO WINDOWS .EXE
echo ========================================================
echo.

set PY_CMD=python
where python >nul 2>nul
if %errorlevel% neq 0 (
    set PY_CMD=py
)

echo Using interpreter: %PY_CMD%
%PY_CMD% -m pip install --upgrade pip
%PY_CMD% -m pip install -r requirements.txt

echo.
echo Cleaning old build artifacts...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "*.spec" del /q "*.spec"

echo.
echo Compiling with PyInstaller...
%PY_CMD% -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --icon="assets\app_icon.ico" ^
  --add-data="assets;assets" ^
  --name="PYTHON FLASK LAUNCHER" ^
  main.py

echo.
if exist "dist\PYTHON FLASK LAUNCHER.exe" (
    echo [SUCCESS] Executable created at:
    echo dist\PYTHON FLASK LAUNCHER.exe
) else (
    echo [FAILED] Please ensure Python and PyInstaller are installed properly.
)
echo.
pause
