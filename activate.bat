@echo off
chcp 65001 >nul
call "%~dp0.venv\Scripts\activate.bat"
echo.
echo 已进入 stats-lab 虚拟环境 (Python 3.13.2)
echo 当前 Python: 
where python
echo.
echo 常用命令:
echo   python shanghai_index.py     运行上证指数示例
echo   jupyter lab                  打开交互式笔记本
echo   deactivate                   退出虚拟环境
echo.
cmd /k
