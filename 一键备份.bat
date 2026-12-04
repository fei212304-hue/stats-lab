@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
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

set CHANGED=
set N=0
for /f "delims=" %%i in ('git diff --cached --name-only') do (
    set /a N+=1
    if !N! leq 3 (
        if defined CHANGED (set "CHANGED=!CHANGED!、%%i") else (set "CHANGED=%%i")
    )
)
if !N! gtr 3 set "CHANGED=!CHANGED! 等 !N! 个文件"

set "MSG=自动备份 %STAMP%"
if defined CHANGED set "MSG=自动备份 %STAMP% - %CHANGED%"
if not "%~1"=="" if /i not "%~1"=="auto" set "MSG=%~1"

echo    正在记录...
git commit -q -m "%MSG%"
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
