@echo off
chcp 936 >nul
setlocal
set PYTHONIOENCODING=utf-8
set "PYCMD="
where python >nul 2>nul && set "PYCMD=python"
if "%PYCMD%"=="" where py >nul 2>nul && set "PYCMD=py -3"
if "%PYCMD%"=="" ( echo 未找到 Python，请先从 https://www.python.org/downloads/ 安装 Python 3 并勾选 Add to PATH。 & pause & exit /b 1 )
if "%PMCAROOT%"=="" if exist "%~dp0..\..\Sony-PMCA-RE\pmca-console.py" set "PMCAROOT=%~dp0..\..\Sony-PMCA-RE"
if "%PMCAROOT%"=="" if exist "%~dp0..\..\..\Sony-PMCA-RE\pmca-console.py" set "PMCAROOT=%~dp0..\..\..\Sony-PMCA-RE"
if "%PMCAROOT%"=="" (
    echo [提示] 尚未找到 Sony-PMCA-RE 官方刷机库源码目录。
    echo 请先用下面命令把它克隆到本仓库根目录下（需要已安装 Git）:
    echo   git clone https://github.com/ma1co/Sony-PMCA-RE.git "%~dp0..\..\Sony-PMCA-RE"
    echo 然后安装其 Python 运行依赖（只装运行必需包即可）:
    echo   python -m pip install pyusb pywin32 pyyaml pycryptodomex asn1crypto axmlparserpy certifi pycparser tlslite-ng
    echo 装好后重新双击本脚本。如果你克隆到了别处，请先执行: setx PMCAROOT "你的Sony-PMCA-RE路径" 再重新打开窗口运行。
    pause
    exit /b 1
)
set "DATPATH=%~1"
if "%DATPATH%"=="" set /p "DATPATH=请粘贴要预检的 .dat 文件完整路径后回车: "
if not exist "%DATPATH%" ( echo 找不到文件: %DATPATH% & pause & exit /b 1 )
echo 正在执行纯硬件预检 checkGuard（绝不写入任何闪存数据）...
%PYCMD% "%~dp0..\flash_firmware.py" "%DATPATH%" --guard-only
pause
