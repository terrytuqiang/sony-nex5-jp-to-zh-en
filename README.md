# 日版索尼初代 NEX-5 改中文 / 英文 / 全语言自由切换（真机实测开源项目）

> **前人栽树，后人乘凉。**
> 本项目让日本国内版索尼初代微单 `NEX-5` 摆脱“只能看日文”的限制：既能刷成**永久简体中文**或**永久英文**，也能刷成**在相机菜单里随时自由切换中文 / 英文 / 日文等多国语言**的版本。
> 所有固件、离线生成脚本和原理说明均已在作者本人的日版 `NEX-5` 上**真机刷写并由人眼验收通过**。

- 🌐 English README: [README.en.md](README.en.md)
- 📦 固件下载发布页：[Release v1.0.0](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0)

---

## 一、先确认你的相机能不能刷（30 秒核对）

### ✅ 适用机型
- **日本国内版索尼初代微单 `NEX-5`**（2010 年发布，1420 万像素 APS-C，**屏幕无触摸**，机身底部铭牌型号就是 `NEX-5`，后面没有 `N / R / T` 等字母）。
- **和国行 NEX-5C 的关系**：两者是同一硬件平台、共用官方固件包（`C` 后缀官方含义是不支持 Eye-Fi 无线卡）。**国行 NEX-5C 出厂自带简体中文菜单，不需要刷中文。**

### ❌ 严禁刷入（会砖！）
- **NEX-5N、NEX-5R、NEX-5T、NEX-6、NEX-3、NEX-7、A5000、A6000** 及任何其他机型。
- 海外版如果本身菜单里已经有中文/英文，也不需要刷。

---

## 二、我该下载哪个固件？（看这一张表就够）

| 你的需求 | 选这个固件 | 版本号 | 特点 |
|---|---|---|---|
| **想随时在相机菜单里换中文/英文/日文（推荐）** | **全语言自由切换版** | **5.06** | 菜单自带【语言】选项，点选即换、自动配字体，断电记住 |
| 只想一开机永远是简体中文（不怕别人误改） | 锁死简体中文补丁 | 5.03 | 文字表和字库双固定，恢复出厂 Reset 也是中文 |
| 只想永久英文菜单 | 锁死英文补丁 | 5.01 | 永久英文，Reset 也是英文 |
| 想彻底退回纯日文原版 | 官方日文恢复包 | 5.32 | 程序 100% 索尼官方原版字节，仅抬高版本号方便覆盖 |

> 💡 **简单建议**：没有特别执念的话，**直接选第一个「全语言自由切换版 v5.06」最省心**——日常用简体中文，想给别人看或查英文资料时，随时在菜单里换英文或日文，不用再刷机。

---

## 三、固件下载直链与哈希校验

**发布页**：[https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0)

| 固件 | 点击下载 | 大小 (字节) |
|---|---|---|
| **全语言自由切换版 v5.06（推荐）** | [NEX-5_AllLang_MultiLanguage_v5.06_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_AllLang_MultiLanguage_v5.06_patched.dat) | 63,391,112 |
| **锁死简体中文 v5.03** | [NEX-5_zh-CN-native_v5.03_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_zh-CN-native_v5.03_patched.dat) | 63,391,112 |
| **锁死英文 v5.01** | [NEX-5_J1-to-EN_v5.01_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_J1-to-EN_v5.01_patched.dat) | 63,391,112 |
| **官方日文恢复包 v5.32** | [NEX-5_JP-recovery_official_content_v5.32.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_JP-recovery_official_content_v5.32.dat) | 63,391,112 |

### 备用与底包（一般用不到）
| 文件 | 用途 | 点击下载 |
|---|---|---|
| 英文高版本包 5.09 | 过渡用英文包 | [下载 .dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_EN_v5.09_rollback_patched.dat) |
| 官方原版 5.00 .dat | 存档研究（版本低，不能直接覆盖已升级机器） | [下载 .dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_official_original_v5.00.dat) |
| 索尼官方升级器 EXE | 离线复现底包（**不能用它直接刷第三方 .dat**） | [下载 .exe](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5V5_Update1112a_Sony_official_updater.exe) |

### SHA256 校验（下载后核对文件完整）
在文件所在目录打开 PowerShell，运行 `Get-FileHash .\文件名.dat -Algorithm SHA256`（把“文件名.dat”换成实际文件名），结果应与下表一致：

```text
6b204471f189317f2e0a10ad00898cda587f5401745cfa22a83e7293ec265604  NEX-5_AllLang_MultiLanguage_v5.06_patched.dat
20e7655a303921a37f473680ce90832301ee19d84eb0c2a8009dee761d084913  NEX-5_zh-CN-native_v5.03_patched.dat
d269c7ff83bd8e4b6793f8e9afe92a0e42c4d2fcedff432c5865f9b80f62fcf4  NEX-5_J1-to-EN_v5.01_patched.dat
4d0f8cc3913a960b437814d666e2b56492a400187b0f1d47968952f117bc845a  NEX-5_JP-recovery_official_content_v5.32.dat
29c59e6073b2227d66f47464cbfd09440b6b721a52cb7b4ae28266de19597f3f  NEX-5_EN_v5.09_rollback_patched.dat
409355e5afac691d0ad835a109e6ee353ead4ef8af792fc221ade336e16e5360  NEX-5_official_original_v5.00.dat
f92857e0379b907a9abfa9613b33e8ca6e77ab65bbee666812cd7c75bb5a9d3a  NEX-5V5_Update1112a_Sony_official_updater.exe
```

---

## 四、刷机前必须满足的 4 个条件（缺一不可）

1. **电池用充电器充满电（NP-FW50）**
   - 这台机器**插 USB 线不给电池充电**！索尼有硬件级电量保护，不满电会报 `Low battery` 拒绝刷写（安全拦截、不会变砖，但要换满电电池才能继续）。刚刷完一次机的电池容易掉电，连续刷机请先充电。
2. **USB 连接模式设为大容量存储（Mass Storage）**
   - 日文菜单：菜单最下方扳手/工具箱图标（`セットアップ`）→ `USB接続` → 选 **`マスストレージ`**。
   - 英文菜单：Menu → Setup → USB Connection → **Mass Storage**。
3. **相机里插好 SD 卡，刷前关闭占用相机的软件**（索尼导照片软件、自动弹出的导入窗口等）。
4. **刷写中途绝不拔线、不关机、不按键**：写入约 3 分钟，进度 100% 后相机还要自己收尾并自动重启，黑屏闪烁属正常现象。

---

## 五、怎么刷？（推荐 Windows 一键脚本，最稳）

### 方法一：用本仓库一键 .bat（推荐新手）

#### 第 1 步：准备环境（只需弄一次）
1. 安装 **Python 3**（官网 [python.org](https://www.python.org/downloads/)，安装第一屏**务必勾选 Add python.exe to PATH**）。
2. 下载本仓库 ZIP 并解压（或 `git clone`）。
3. 在仓库根目录准备好官方刷机库 `Sony-PMCA-RE`（与 `scripts/` 同级）：
   - 有 Git：在仓库根目录执行 `git clone https://github.com/ma1co/Sony-PMCA-RE.git`
   - 没 Git：去 [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) 点 `Code → Download ZIP`，解压后把文件夹重命名为 `Sony-PMCA-RE` 放到本仓库根目录。
4. 安装运行依赖（PowerShell 或 cmd 执行）：
   ```bash
   python -m pip install pyusb pywin32 pyyaml pycryptodomex asn1crypto axmlparserpy certifi pycparser tlslite-ng
   ```

#### 第 2 步：确认 USB 驱动
- **如果“此电脑”里能看到相机的盘符**（Windows 原生 `USBSTOR` 驱动）：**不用装任何额外驱动**！脚本默认直接走原生驱动通道刷写（我们已在原生 `USBSTOR` 下实测 182.5 秒刷机成功）。
- **如果相机绑在 WinUSB 上导致“此电脑”看不到盘符**：把官方 `libusb-1.0.dll`（64 位 Python 配 64 位 DLL，从 [libusb Releases](https://github.com/libusb/libusb/releases) 获取）放进本仓库的 `drivers/` 文件夹即可，脚本会自动找到。
- 如果提示找不到设备：确认相机里插了 SD 卡（原生驱动靠盘符找到相机）。备用 Zadig 在 `drivers/zadig-2.9.exe`（用法见 [驱动说明](drivers/README-%E9%A9%B1%E5%8A%A8%E8%AF%B4%E6%98%8E.md)）。

#### 第 3 步：先预检（不写固件），再正式刷
1. 把下载好的 `.dat` 放进仓库的 `firmware-dat/` 文件夹（或者直接把 `.dat` 文件**拖到 `.bat` 图标上**运行）。
2. 进入 `scripts/windows-oneclick/`，先双击 **`5_只预检不刷写_验证固件与电池(可拖dat到上面).bat`**：看到 `checkGuard PASSED!` 说明电量、机型、版本都允许。
3. 双击对应的刷机 `.bat`，输入大写 `YES` 回车，等约 3 分钟出现 `FLASH DONE!`、相机自动重启即大功告成：
   - 刷全语言版：`6_刷入全语言自由切换版_v5.06(可切换中日英等语言).bat`
   - 刷锁死中文：`1_刷入简体中文_v5.03(需满电+输YES).bat`
   - 刷锁死英文：`2_刷入英文固件_v5.01(需满电+输YES).bat`
   - 回滚官方日文：`4_回滚日文官方原版_v5.32恢复包(需满电+输YES).bat`

### 方法二：用 ma1co 官方 pmca-console（原版工具）
下载 [Sony-PMCA-RE 官方 Release](https://github.com/ma1co/Sony-PMCA-RE/releases/latest) 的 `pmca-console.exe`（或源码运行 `python pmca-console.py`）：
```bash
pmca-console.exe firmware -f NEX-5_AllLang_MultiLanguage_v5.06_patched.dat -d native
```
- 若相机绑了 WinUSB 驱动则把 `-d native` 换成 `-d libusb`。若切换升级模式后提示 `Operation timed out. Please run this command again...`，**不要慌，保持相机不要动，立刻再运行一次同样命令（把 `-d` 改成 `native`）**即可接着写完。

### 方法三：自己用官方底包离线生成（100% 逐字节一致）
只用 Python 3 标准库，不运行任何外来 exe：
```bash
# 生成全语言自由切换版（输出哈希与 Release 完全一致）：
python scripts/build_firmware.py --mode multilang --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware

# 一次生成全部 6 个标准固件：
python scripts/build_firmware.py --mode all --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware
```
生成器会自动核对索尼官方包哈希、验证加解密回环 100% 还原索尼原密文、核对全部 80 项固件校验清单（CRC32 与大小），全部通过才输出文件。

---

## 六、刷完全语言版后：怎么切到中文？（保姆级指引）

因为机身原本存的语言参数是日文，刷完全语言版第一次开机**菜单默认可能是日文**，这是正常的，按下面步骤切回中文一次即可：

1. 按 **`MENU`** 键。
2. 用方向键左右移动，选到**扳手/工具箱图标**那一栏（日文叫 **`セットアップ`**）。
3. 在列表里找到 **`言語`**（两个字就是“语言”；往下翻几屏找一下），按中间的**圆形确认键**进入。
4. 在语言列表里找到 **`简体中文`**，再按中心确认键选定。

**之后**：界面变成清晰简体中文，断电重启也会记住中文。以后想换英文就选 `English`，想换日文就选 `日本語`，都在这一个菜单里随手切换！

---

## 七、防降级规则与回滚（只记一句话）

**索尼只准刷入“版本号高于当前版本”的固件（低了报 `Invalid version` / 0x142）。**

- 出厂低版本（如 `3.01` / 官方 `5.00`）→ 可以直接刷上表任意一个补丁固件。
- 当前是锁死中文 `5.03` → 可以直升全语言 `5.06`、英文 `5.09`、日文恢复 `5.32`。
- 当前已是全语言 `5.06` → **日常换语言请直接在菜单里选，不需要刷机**！如果一定要刷别的高低版本分支（比如回 `5.03`），不要强刷低版本包——用生成器 `--version-minor` 生成一个更高版本号的对应固件即可（例如 `--mode zh --version-minor 7` 生成 `5.07` 中文包；也可用英文 `5.09` 或日文恢复包 `5.32` 过渡）。

---

## 八、原理与重要安全研究：为什么不直接“刷官方固件 + 硬写 EEPROM”？

这个问题我们在真机上做过系统研究，结论非常值得分享给后人避坑：

1. **索尼官方程序其实早就内置了全部 25 种语言和多国字库**（中文、英文、日文、韩文、俄文、法文……，而且固件里有按语言自动选字库的映射表：中文自动配 GB18030 中文字库、日文配日文字库、英文配拉丁字库）。日版锁语言的根源，是机身 **EEPROM（持久参数区）里的语言组掩码只启用了日语**。
2. **但“直接改 EEPROM”在这台 2010 年初代 NEX-5 上有几道硬墙（均已实测或反汇编证实）**：
   - **维修接口有索尼内部密码锁（HASP）**：通过 Senser 维修协议读写备份参数会被相机返回 `error 128` 拒绝，普通用户没有索尼售后密码。
   - **调试参数后门只写内存、不落盘**：机内 `testcmd stgsrv setval` 改参数只改运行内存影子值，**拔掉电池就恢复**，而且运行中改语言不重载字库（中文汉字套日文字库，必出满屏方框）。
   - **参数文件有防篡改保护锁与主备镜像机制**：直接绕开系统改设置分区里的 `.bin` 参数文件，会撞上影子内存覆盖、主备镜像文件（`Husr`/`Ausr` 等）一致性检查，以及固件备份库里的防篡改保护机制（`DetectMethod` 防篡改检测与保护模式锁），可能导致修改被回滚或触发保护锁。
   - **固件包本身有加密与多重 CRC 校验**：不能只拿十六进制编辑器直接改 `.dat` 密文（每块累加校验和、tar 清单 CRC32、FDAT 头 CRC32、外层 DEND CRC32 多重保护）。
3. **因此本项目采用最稳妥的路线：最小化固件补丁打开“官方原生多语言”的大门，之后一切交给索尼官方程序与官方保存流程**：
   - **全语言版 v5.06**：主程序相对索尼官方原版**只改 12 字节**（25 种语言表指针和字库选择器保持 100% 官方原版不动），只让系统的语言过滤与计数函数固定按“25 种语言全部启用”处理。之后你在菜单里切语言时，走的就是索尼官方菜单的正规保存与字库切换流程——所以断电不丢、各语言字体自动配套、零方框！
   - **锁死中文 v5.03**：把 25 个语言表槽位指向官方简体中文表，并把字库加载器强制指向内置 GB18030 中文字库（主程序仅 56 字节差异），适合“一开机就必须是中文”的场景。

想继续深挖？仓库里保留了全部细节文档，以及一份**未完成的官方 `Bkup` API 研究笔记**（供有兴趣的朋友继续安全地研究官方参数接口，也欢迎到 Issues 讨论）：

- [固件修改字节对照表（精确到每个字节）](docs/%E5%9B%BA%E4%BB%B6%E4%BF%AE%E6%94%B9%E5%AD%97%E8%8A%82%E5%AF%B9%E7%85%A7%E8%A1%A8.md)
- [原理与逆向细节（GOT/字库/流密码加解密）](docs/%E5%8E%9F%E7%90%86%E4%B8%8E%E9%80%86%E5%90%91%E7%BB%86%E8%8A%82.md)
- [官方 Bkup 机制与 EEPROM 安全研究（为什么硬写有风险）](docs/%E5%AE%98%E6%96%B9Bkup%E6%9C%BA%E5%88%B6%E4%B8%8EEEPROM%E5%AE%89%E5%85%A8%E7%A0%94%E7%A9%B6.md)
- [刷写与驱动排错指南（USB PID 变化、盘符恢复）](docs/%E5%88%B7%E5%86%99%E4%B8%8E%E9%A9%B1%E5%8A%A8%E6%8E%92%E9%94%99%E6%8C%87%E5%8D%97.md)

---

## 九、最常见的 5 个问题（FAQ）

- **Q：报 `Low battery`？**
  A：电池没满电。索尼在写闪存前就拦截了，机器安全。**把电池用充电器充满**（插 USB 不充电）或换一块满电电池再刷。
- **Q：报 `Invalid version`（0x142）？**
  A：目标固件版本号不高于相机当前版本，触发防降级。参考第七节换更高版本的目标包或用 `--version-minor` 生成。
- **Q：找不到相机 / `No devices found`？**
  A：依次查：① 相机开机了吗；② `USB接続` 是不是 `マスストレージ`（Mass Storage）不是 MTP；③ 相机里插 SD 卡了吗（原生驱动靠盘符识别）；④ 换 USB 口/数据线；⑤ 若绑了 WinUSB 是否把 `libusb-1.0.dll` 放进了仓库 `drivers/` 目录。
- **Q：看不到 SD 卡盘符？**
  A：如果相机绑过 Zadig 的 WinUSB 驱动，在“设备管理器”里找到 `NEX-5`（硬件 ID 为 `USB\VID_054C&PID_048E`）→ 右键卸载设备并勾选删除驱动 → 拔插一次 USB 线即可恢复 Windows 原生驱动和盘符。
- **Q：为什么早期只改中文语言会出现方框？**
  A：日版默认加载日文字体（只有 3,591 个码点），缺 376 个中文菜单字符的字模，所以画成方框 `□`。而简体中文配套的是固件内置的 GB18030 中文字库（16,425 个码点）。全语言版由索尼原厂按所选语言自动配字库，所以切中文、英文、日文都不会有方框。

---

## 十、版权、免责声明与致谢

- **原创代码与文档**：采用 MIT License（见 `LICENSE`），可自由使用、修改、分享（注明出处更佳）。
- **索尼与第三方版权**：索尼固件、主程序与内嵌字体的版权归 **Sony Corporation（索尼公司）** 所有，在此仅供个人设备修复、语言本地化与学习研究交流，商业用途自负法律责任。`zadig-2.9.exe` 版权归 Zadig / Akeo Consulting 所有。
- **免责声明**：刷机有风险（如刷错机型、刷写中断电）。本项目虽经真机验证并提供多重防呆，但作者不对任何使用者的设备损坏或数据丢失负责，刷机即视为自愿承担风险。
- **致谢（前人栽树）**：感谢 **Someone1.00**（经典 `jap2eng` 补丁器）、**ma1co** 与 [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) / `fwtool` 项目贡献者、**nex-hack** 社区前辈、以及 **Zadig（Akeo Consulting）**。