@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ================================
echo  概率论大作业 - 启动
echo ================================

:: 启动支持 PUT 的 HTTP 服务器（新窗口，最小化运行）
echo [1/3] 启动本地 HTTP 服务器 ...
start /min "" cmd /c "python server.py & pause"

:: 等待服务器启动
timeout /t 2 /nobreak >nul

:: 在浏览器打开页面
echo [2/3] 打开浏览器 ...
start "" "http://localhost:8000"

:: 启动爬虫进程
echo [3/3] 启动爬虫监测 get.py ...
echo.
echo 提示: 关闭此窗口即可停止所有程序
echo.
python get.py

pause
