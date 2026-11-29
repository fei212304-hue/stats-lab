@echo off
chcp 65001 >nul
title 运行分析脚本
cd /d "%~dp0"

call ".venv\Scripts\activate.bat"

echo.
echo  ==========================================
echo    正在运行 shanghai_index.py
echo  ==========================================
echo.

python shanghai_index.py

echo.
echo   图和数据已经生成在这个文件夹里：
echo     shanghai_index.png
echo     shanghai_index.csv
echo.
if /i not "%1"=="auto" pause