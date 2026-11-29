@echo off
chcp 65001 >nul
title 一键备份到 GitHub
cd /d "%~dp0"

echo.
echo  ==========================================
echo    一键备份到 GitHub
echo  ==========================================
echo.

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HHmm"') do set STAMP=%%i

git add -A

git diff --cached --quiet
if %errorlevel% equ 0 (
    echo    没有新改动，不需要备份。
    goto end
)

echo    发现这些改动：
echo.
git diff --cached --name-status
echo.
echo    正在记录...
git commit -q -m "自动备份 %STAMP%"
if errorlevel 1 goto fail

echo    正在上传...
git push -q origin main
if errorlevel 1 goto fail

echo.
echo    完成。已上传到：
echo    https://github.com/fei212304-hue/stats-lab
goto end

:fail
echo.
echo    出错了。把窗口里的文字截图发给 AI 看。

:end
echo.
if /i not "%1"=="auto" pause
