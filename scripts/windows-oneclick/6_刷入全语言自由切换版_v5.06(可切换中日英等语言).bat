@echo off
chcp 936 >nul
setlocal
set PYTHONIOENCODING=utf-8
set "PYCMD="
where python >nul 2>nul && set "PYCMD=python"
if "%PYCMD%"=="" where py >nul 2>nul && set "PYCMD=py -3"
if "%PYCMD%"=="" ( echo 未找到 Python，请先安装 Python 3 并勾选 Add to PATH。 & pause & exit /b 1 )
if "%PMCAROOT%"=="" if exist "%~dp0..\..\Sony-PMCA-RE\pmca-console.py" set "PMCAROOT=%~dp0..\..\Sony-PMCA-RE"
if "%PMCAROOT%"=="" if exist "%~dp0..\..\..\Sony-PMCA-RE\pmca-console.py" set "PMCAROOT=%~dp0..\..\..\Sony-PMCA-RE"
if "%PMCAROOT%"=="" (
    echo [提示] 尚未找到 Sony-PMCA-RE 官方刷机库源码目录。
    echo 请先克隆到仓库根目录: git clone https://github.com/ma1co/Sony-PMCA-RE.git "%~dp0..\..\Sony-PMCA-RE"
    pause
    exit /b 1
)
set "DATPATH=%~1"
if "%DATPATH%"=="" set "DATPATH=%~dp0..\..\firmware-dat\NEX-5_AllLang_MultiLanguage_v5.06_patched.dat"
if not exist "%DATPATH%" goto NOFILE
echo ================================================
echo   刷入日版 NEX-5 全语言自由切换固件 v5.06
echo   刷完菜单自带语言选项，可自由切换中文/英文/日文等
echo   【重要】电池必须用充电器充满电！
echo ================================================
set /p "OK=确认电池已满电、相机为日版 NEX-5，请输入大写 YES 后回车: "
if not "%OK%"=="YES" ( echo 已取消，未刷写。 & pause & exit /b 0 )
%PYCMD% "%~dp0..\flash_firmware.py" "%DATPATH%" --sha256 6b204471f189317f2e0a10ad00898cda587f5401745cfa22a83e7293ec265604 --yes
echo.
echo 若上方显示 FLASH DONE 且相机自动重启，即刷写成功！
echo 首次开机若为日文：MENU -> セットアップ(扳手) -> 言語 -> 简体中文 即可切回中文。
pause
exit /b 0
:NOFILE
echo 未找到全语言固件文件。请把 NEX-5_AllLang_MultiLanguage_v5.06_patched.dat 放进 firmware-dat 文件夹，或直接把 .dat 拖到本 bat 图标上！
pause
exit /b 1
