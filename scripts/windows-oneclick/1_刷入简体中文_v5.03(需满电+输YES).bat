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
if "%DATPATH%"=="" set "DATPATH=%~dp0..\..\firmware-dat\NEX-5_zh-CN-native_v5.03_patched.dat"
if not exist "%DATPATH%" goto NOFILE
echo ================================================
echo   刷入日版 NEX-5 原生简体中文固化固件 v5.03（断电/恢复出厂不丢）
echo  目标固件: %DATPATH%
echo  【重要】电池必须用充电器充满电！NEX-5 插 USB 不给电池充电！
echo ================================================
set /p "OK=确认电池已满电、相机为日版 NEX-5，请输入大写 YES 后回车: "
if not "%OK%"=="YES" ( echo 已取消，未刷写。 & pause & exit /b 0 )
%PYCMD% "%~dp0..\flash_firmware.py" "%DATPATH%" --sha256 20e7655a303921a37f473680ce90832301ee19d84eb0c2a8009dee761d084913 --yes
echo.
echo 若上方显示 FLASH DONE 且相机自动重启，即刷写成功！
pause
exit /b 0
:NOFILE
echo 未找到中文固件文件。
echo 请把下载的 NEX-5_zh-CN-native_v5.03_patched.dat 放进 firmware-dat 文件夹，或直接把 .dat 文件拖到本 bat 图标上运行！
pause
exit /b 1
