把下载好的固件 .dat 文件放在这个文件夹里！
==========================================

1. 请到本项目的 GitHub Release 页面下载你需要的 .dat 固件：
   https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0

2. 默认文件名请保持不变，一键 .bat 会在这里自动寻找：
   - NEX-5_AllLang_MultiLanguage_v5.06_patched.dat       （全语言自由切换固件 v5.06，可在菜单内切换中/英/日等多国语言，推荐）
   - NEX-5_zh-CN-native_v5.03_patched.dat               （简体中文固化固件 v5.03，主推）
   - NEX-5_J1-to-EN_v5.01_patched.dat                   （英文固件 v5.01）
   - NEX-5_EN_v5.09_rollback_patched.dat                （英文回滚包 v5.09，用于覆盖中文 5.03）
   - NEX-5_JP-recovery_official_content_v5.32.dat       （日文官方原版恢复包 v5.32）

   （以上 4 个 .dat 大小都应为 63,391,112 字节，可用 README.md 里的 SHA256 表核对。）

3. 放好后，回到 scripts/windows-oneclick/ 目录：
   - 先双击运行 5_只预检不刷写_验证固件与电池(可拖dat到上面).bat 确认硬件和电量通过（不写闪存）；
   - 确认通过后，再双击对应的 1~4 号刷机 .bat，按提示输入大写 YES 开刷。

   小技巧：其实不把文件放进这个文件夹也行——直接把下载好的 .dat 文件用鼠标拖到 .bat 图标上松手，也会直接运行！

4. 再次提醒：刷机前电池必须用座充充满电（NEX-5 插 USB 线不充电）；仅限日版初代 NEX-5！
