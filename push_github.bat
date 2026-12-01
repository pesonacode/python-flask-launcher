@echo off
cd /d "%~dp0"
title Auto Push to GitHub - PesonaCode
echo ========================================================
echo   AUTO PUSH TO GITHUB (pesonacode/python-flask-launcher)
echo ========================================================
echo.

where git >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Git is not installed or not found in PATH.
    pause
    exit /b 1
)

echo Configuring Git identity...
git config user.name "pesonacode"
git config user.email "panconizaki@gmail.com"

if not exist ".git" (
    echo Initializing new Git repository...
    git init
)

git branch -M main

git remote get-url origin >nul 2>nul
if %errorlevel% neq 0 (
    echo Adding remote origin...
    git remote add origin https://github.com/pesonacode/python-flask-launcher.git
) else (
    git remote set-url origin https://github.com/pesonacode/python-flask-launcher.git
)

echo.
set /p COMMIT_MSG="Enter commit message (press Enter for default v1.1.0 update): "
if "%COMMIT_MSG%"=="" set COMMIT_MSG=Update v1.1.0: Change Web Dashboard port to 5959 and add auto-push script

echo.
echo Staging and committing local files...
git add .
git commit -m "%COMMIT_MSG%"

echo.
echo Syncing with remote repository...
git pull origin main --allow-unrelated-histories -X ours --no-edit

echo.
echo Pushing to GitHub (origin main)...
git push -u origin main

echo.
if %errorlevel% equ 0 (
    echo [SUCCESS] Repository updated at:
    echo https://github.com/pesonacode/python-flask-launcher
) else (
    echo [ERROR] Push failed. Check your internet connection or GitHub login.
)
echo.
pause