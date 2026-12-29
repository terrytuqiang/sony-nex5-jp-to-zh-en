# 日版索尼初代 NEX-5 改简体中文 / 英文菜单固件与离线工具集

> **前人栽树，后人乘凉。** 本项目面向**日本国内版索尼初代微单 `NEX-5`**（机身铭牌型号 `NEX-5`，无后缀），提供已在真机实测成功的**原生简体中文固化固件**、**永久英文固件**、**索尼官方日文原版恢复包**、纯 Python 标准库离线固件生成器、安全刷写脚本、Windows 一键刷机批处理、USB 驱动与详尽的中文原理及排错文档。

- 🌐 English README: [README.en.md](README.en.md)
- 📦 固件与官方底包下载页（Release）：[https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0)

> 🌟 **不知道选哪个固件？看这里（三种都已真机实测通过）**：
> - **想随时切换中文/英文/日文等多国语言 → 首选「全语言自由切换版 `v5.06`」（新增，主推）**：解锁索尼原厂语言菜单，相机里自带【语言 / Language】选项，点选即换、自动匹配对应字库（中文清晰无方框，英文/日文也正常），断电记住选择。
> - **只想一开机就永远是简体中文（防别人乱改） → 选「锁死中文 `v5.03`」**：25 个语言槽全固定中文，Reset 也不变。
> - **只想永久英文菜单 → 选「锁死英文 `v5.01`」**：经典永久英文。
- 📚 深入阅读：[固件修改字节对照表](docs/%E5%9B%BA%E4%BB%B6%E4%BF%AE%E6%94%B9%E5%AD%97%E8%8A%82%E5%AF%B9%E7%85%A7%E8%A1%A8.md)（精确到改了哪几个字节） · [原理与逆向细节](docs/%E5%8E%9F%E7%90%86%E4%B8%8E%E9%80%86%E5%90%91%E7%BB%86%E8%8A%82.md) · [刷写与驱动排错指南](docs/%E5%88%B7%E5%86%99%E4%B8%8E%E9%A9%B1%E5%8A%A8%E6%8E%92%E9%94%99%E6%8C%87%E5%8D%97.md) · [驱动说明](drivers/README-%E9%A9%B1%E5%8A%A8%E8%AF%B4%E6%98%8E.md)

---

## 一、适用机型（刷前必看，切勿刷错机型！）

### ✅ 本项目适用谁
- **日版索尼初代 NEX-5**（2010 年发布，APS-C 1420 万像素，**屏幕无触摸**，机身底部/背面铭牌型号为 `NEX-5`，不带 `N`、`R`、`T` 等字母）。
- 真机验证样机信息：日版 `NEX-5`，Product code `0032820400`，出厂固件内部版本 `3.01`（菜单显示 `Ver.03`）。
- 日版的痛点：**日本国内销售的日版 NEX-5 出厂只开放日文菜单**，设置里没有简体中文或英文可选，国内二手玩家买回来只能对着满屏日文猜菜单。

### 与 NEX-5C 是什么关系？
- 大陆国行叫 **`NEX-5C`**，日版叫 **`NEX-5`**，两者是**同一硬件平台**（官方固件升级包同为 `NEX-5V5_Update1112a.exe`，FDAT 头内 `model=0x10300205`、`region=0`）。
- 型号后缀 `C` 的官方含义是该版本**不支持索尼 Eye-Fi 无线传输卡功能**，与处理器、屏幕、固件架构无关。
- **国行 NEX-5C 本身原生自带简体中文菜单，不需要刷本项目的中文固件。** 海外多语言版 `NEX-5` 如果本身已有中文/英文菜单，也不需要刷。

### ❌ 严禁刷入以下机型（重要！）
- **NEX-5N、NEX-5R、NEX-5T、NEX-5C（想要非原生语言的非国行除外，需自行核对产品代码）、NEX-3、NEX-3N、NEX-6、NEX-6L、NEX-7、NEX-F3**；
- **A5000、A5100、A6000、A6300** 及任何其他微单/单反/摄像机。
- 它们的主板、屏幕分辨率/触摸、固件分区结构与本机不同，**强刷异机型固件极可能导致无法开机变砖**。

---

## 二、真机实测成果与固件特点

本项目全部补丁固件均在同一台日版 `NEX-5` 真机上完成了端到端验证（非纸上谈兵、非纯模拟）：

1. 出厂日文 `3.01`（`Ver.03`）→ 刷入英文 `5.01`：相机屏幕菜单全部变为清晰英文，电脑只读核验 `FW_VERSION = ('5.01', '0.00')`。
2. 英文 `5.01` → 刷入**原生简体中文 `5.03`**：相机屏幕菜单全部变为**简体中文**，作者肉眼验收确认 **“中文很好，没有方框”**，电脑只读核验 `FW_VERSION = ('5.03', '0.00')`。
3. **断电与恢复出厂均保持**：补丁直接写入固件主程序 `main`（ELF 可执行文件）内部，不依赖运行内存参数。换电池、彻底断电、甚至在菜单里执行 `设置 → 初始化/Reset` 恢复出厂后，依然是中文（或英文）。
4. **汉字不缺字、无方框**：中文补丁同时把字体加载器强制指向固件自带的 **GB18030 中文字体 `NewSansMTGB18030`**（16,425 字形），而非日文字体（日文字体在中文菜单表中有 376 个字符缺字模，这是早期直接改语言参数出现满屏方框的根本原因）。
5. **全语言自由切换版 `v5.06` 也已真机验收通过**：在英文/中文基础上换刷 `v5.06` 后，相机菜单里原生出现了【语言 / Language（言語）】菜单，可列出中文、English、日本語等多种语言；作者亲眼切换验收确认：**中文清晰无方框，英文也能正常切换显示！** 原理见下方说明。

### ✨ 全语言自由切换版 `v5.06` 是怎么做到自由换语言的？（简述）

- 索尼固件其实内置了全部 25 种语言的文字表和按语言自动配字库的表（`0`→英文/拉丁字库、`1`→日文字库、`8`/`11`→GB18030 中文字库、`12`→韩文字库等），但机身参数里有个 `LANG_GROUP`（语言组，`165` 号参数），日版默认 `1`（J1 日本组），对应的语言掩码只启用了日语——**可选语言少于 2 种时，系统就自动隐藏语言菜单**。
- 之前的 `5.03`/`5.01` 固件为了“强制一种语言”，把语言表指针改了；全语言版 **`v5.06` 把语言表指针和字库选择指令 100% 恢复成索尼官方原版**，让索尼原厂代码负责文字和字体搭配，**只改了 `main` 里 12 个字节**：让语言列表的“过滤判断函数”和“数量统计函数”固定使用一个全 25 位开启的语言掩码 `0x01FFFFFF`，不再去 EEPROM 读那个只有日语的日版掩码。
- 效果：菜单项数量变成 25（远大于 2），语言菜单自动出现；用户用原厂菜单点选语言时，走的也是索尼原厂设置提交流程（持久写入 + 触发语言变更事件重载对应字库）。精确字节表见 [固件修改字节对照表](docs/%E5%9B%BA%E4%BB%B6%E4%BF%AE%E6%94%B9%E5%AD%97%E8%8A%82%E5%AF%B9%E7%85%A7%E8%A1%A8.md)。

> ℹ️ **一个小现象提前说明（不是故障）**：
> - 中文补丁把 25 个语言表槽位全部指向简体中文表。因此如果你进入菜单里的“语言 / Language”切换页，会看到列表里的各语言名称也显示成了中文表对应项的文字，而且**无论选哪一项，界面都还是中文**。
> - 英文 `5.01` 补丁（沿用经典 Someone1.00 jap2eng 原理）将槽位 1..9（日、法、意、德、西、荷、俄、简中、葡）指向英文表，选择槽位 10 之后的冷门语种（如希腊语、韩语等）仍可能显示对应语言——日常只需把它当作纯英文机使用即可。

---

## 三、固件与底包下载（Release v1.0.0 直链 + SHA256）

**发布页**：[Releases · v1.0.0](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0)

| 文件直链（点击下载） | 用途说明 | 内部版本 | 大小 (字节) |
|---|---|---|---|
| [NEX-5_AllLang_MultiLanguage_v5.06_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_AllLang_MultiLanguage_v5.06_patched.dat) | **全语言自由切换版（新增推荐：菜单可切换中/英/日等多国语言）** | `5.06` | 63,391,112 |
| [NEX-5_zh-CN-native_v5.03_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_zh-CN-native_v5.03_patched.dat) | **简体中文固化固件（锁死中文，真机验收无方框）** | `5.03` | 63,391,112 |
| [NEX-5_J1-to-EN_v5.01_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_J1-to-EN_v5.01_patched.dat) | **英文固化固件（经典永久英文，真机验收）** | `5.01` | 63,391,112 |
| [NEX-5_EN_v5.09_rollback_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_EN_v5.09_rollback_patched.dat) | **英文高版本包**（用于从中文 `5.03` 升版覆盖回英文） | `5.09` | 63,391,112 |
| [NEX-5_JP-recovery_official_content_v5.32.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_JP-recovery_official_content_v5.32.dat) | **官方日文原版恢复包**（`main` 100% 官方原版字节，仅抬高版本号以便覆盖） | `5.32` | 63,391,112 |
| [NEX-5_official_original_v5.00.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_official_original_v5.00.dat) | 索尼官方未改原版 `5.00` 提取包（**仅存档/研究**，低于已升级版本不能直接刷） | `5.00` | 63,391,112 |
| [NEX-5V5_Update1112a_Sony_official_updater.exe](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5V5_Update1112a_Sony_official_updater.exe) | 索尼官方原版升级器 `NEX-5V5_Update1112a.exe`（**仅作离线复现底包存档**） | `5.00` 底包 | 64,815,376 |

### SHA256 校验值（下载后请核对，确保文件完整未损坏）

```text
6b204471f189317f2e0a10ad00898cda587f5401745cfa22a83e7293ec265604  NEX-5_AllLang_MultiLanguage_v5.06_patched.dat
20e7655a303921a37f473680ce90832301ee19d84eb0c2a8009dee761d084913  NEX-5_zh-CN-native_v5.03_patched.dat
d269c7ff83bd8e4b6793f8e9afe92a0e42c4d2fcedff432c5865f9b80f62fcf4  NEX-5_J1-to-EN_v5.01_patched.dat
29c59e6073b2227d66f47464cbfd09440b6b721a52cb7b4ae28266de19597f3f  NEX-5_EN_v5.09_rollback_patched.dat
4d0f8cc3913a960b437814d666e2b56492a400187b0f1d47968952f117bc845a  NEX-5_JP-recovery_official_content_v5.32.dat
409355e5afac691d0ad835a109e6ee353ead4ef8af792fc221ade336e16e5360  NEX-5_official_original_v5.00.dat
f92857e0379b907a9abfa9613b33e8ca6e77ab65bbee666812cd7c75bb5a9d3a  NEX-5V5_Update1112a_Sony_official_updater.exe
4ecaa95df3da3621486a043aef8b3050b8bafe7c901402871e816229ef82039b  drivers/zadig-2.9.exe
```

Windows PowerShell 校验方法（在文件所在目录执行）：
```powershell
Get-FileHash .\NEX-5_zh-CN-native_v5.03_patched.dat -Algorithm SHA256
# 或在 cmd 中：certutil -hashfile NEX-5_zh-CN-native_v5.03_patched.dat SHA256
```

> ⚠️ **重要区别：不能用索尼官方升级器 EXE 直接刷修改版 `.dat`！**
> 索尼官方 `NEX-5V5_Update1112a.exe` 内部只刷写它自己携带的官方签名固件包，并不接受外部传入的 `.dat`。这里的官方 EXE 是提供给后人**离线解包、复现和核对哈希**的原始底包；刷写本项目 `.dat` 请使用下文的 **`pmca`（Sony-PMCA-RE）开源工具链或本仓库脚本**。

---

## 四、刷写前安全铁律（每一条都来自真机实测教训）

1. **电池必须用充电器充满电（NP-FW50）**
   - NEX-5 **不支持机身 USB 充电**，插 USB 线充不进电！
   - 索尼升级程序有硬件级电量保护 `checkGuard`，电池不满电会直接拒绝并返回 `Firmware update error: Low battery`。**实测这块保护非常灵敏**：满电电池刷完一次机后电压回落，紧接着刷第二次就会报 `Low battery`。
   - 遇到 `Low battery` 时脚本会自动中止，**不会写入闪存**，相机保持原样；用座充把电池充满（或换一块满电电池）再刷即可。
2. **USB 连接模式设为“大容量存储 / Mass Storage”**
   - 日文原机菜单路径：菜单最下方工具箱图标（`セットアップ`）→ `USB接続` → 选 **`マスストレージ`**。
   - 已经是英文菜单：`Menu` → `Setup`（扳手/工具箱图标）→ `USB Connection` → **`Mass Storage`**。
   - 如果菜单进不去或改了没生效，可先恢复出厂初始化再设置，或尝试接上 USB 后让相机处于大容量存储模式（不要选 MTP）。
3. **相机里插好 SD 卡**（尤其是使用 Windows 原生 `USBSTOR` 驱动/`Windows-MSC` 通道时，`pmca` 是通过可移动磁盘盘符找到相机物理设备的；没有 SD 卡盘符时原生通道枚举不到）。
4. **线材与电脑环境**：用质量可靠的 mini-USB 数据线，优先插电脑后置 USB 2.0/3.0 直口，不要用接触不良的扩展坞；关闭正在访问相机的软件（索尼官方导照片软件 PlayMemories/Imaging Edge、资源管理器照片导入弹窗等）；笔记本接上电源适配器，关闭系统睡眠。
5. **版本防降级规则（单向递增）**：相机只允许刷入**版本号高于当前版本**的固件，否则 `checkGuard` 拒绝并报 `Invalid version`（错误码 `0x142`）。刷前先看懂下一节的版本阶梯表。
6. **刷写过程绝不触碰**：进度条走到 `100%` / `Done`（约 180 秒，3 分钟左右）后，相机还会自己写入收尾并自动重启。**全程 5 分钟内不要拔 USB 线、不要拔电池、不要按电源键或任何按键**，重启时屏幕短暂黑屏/闪烁属正常现象。

---

## 五、版本阶梯与回滚路线图（防降级避坑核心）

索尼防降级是**单向阀**：只能“往高处走”。本项目各固件版本号与相互刷写关系如下：

```text
出厂日文 3.01 (Ver.03) / 官方 5.00 (Ver.5)
        │
        ├──────────────────────► 简体中文固化版 5.03
        │                                │
        │                                ├────► 英文高版本包 5.09（可覆盖 5.03）
        │                                │            │
        │                                │            ▼
        │                                └────► 日文官方恢复包 5.32（main 100% 官方原版字节）
        │                                                     ▲
        └──────────────────────► 英文固化版 5.01 ──────────────┘（也可直升 5.32）
```

| 当前相机版本 | 可直接刷入（版本更高，无障碍） | 不能直接刷入（版本更低会被拦截） |
|---|---|---|
| `3.01` 或官方 `5.00` | 全语言 `5.06`、中文 `5.03`、英文 `5.01`、英文 `5.09`、日文恢复 `5.32` | — |
| 英文 `5.01` | 全语言 `5.06`、中文 `5.03`、英文 `5.09`、日文恢复 `5.32` | 英文 `5.01`（同版本）、官方 `5.00` |
| 锁死中文 `5.03` | **全语言 `5.06`（可直升换成自由切换版）**、英文 `5.09`、日文恢复 `5.32` | 中文 `5.03`、英文 `5.01` |
| 全语言 `5.06` | 英文 `5.09`、日文恢复 `5.32`（**日常换语言直接进菜单点选即可，无需刷机**） | 中文 `5.03`、英文 `5.01`、全语言 `5.06`（同版本） |
| 英文 `5.09` | 日文恢复 `5.32`（或用 `--version-minor` 生成更高版本中文包） | 中文 `5.03`、英文 `5.01`/`5.09` |
| 日文恢复 `5.32` | 用 `--version-minor 33`（或更大）自生成的中文/英文包 | 中文 `5.03`、英文 `5.01`/`5.09`、日文恢复 `5.32` |

### 💡 万一刷到了高版本，想再刷回低版本分支怎么办？（无需拆机、无需降级破解）

只要用本仓库离线生成器的 `--version-minor` 参数给目标固件换一个**比当前相机版本更高的数字**重新打包即可（10 秒生成，纯本地）：

- 例 1：你现在在日文恢复包 `5.32`，想刷回简体中文 → 生成内部版本为 `5.33` 的中文包（`33 > 32`）：
  ```bash
  python scripts/build_firmware.py --mode zh --version-minor 33 --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware
  ```
  生成文件：`out_firmware/NEX-5_zh-CN-native_custom_v5.33.dat`（`main` 补丁内容与 `5.03` 完全相同，仅版本号字段为 `5.33`）。
- 例 2：你现在在英文回滚包 `5.09`，想刷回简体中文 → 生成 `5.10` 中文包：
  ```bash
  python scripts/build_firmware.py --mode zh --version-minor 10 --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware
  ```
- `--version-minor` 接受十进制整数 **1–99**，相机屏幕显示为 `5.01`–`5.99`。自定义版本包生成时会自动执行完整加解密回环校验与 80 项 `.sum` CRC 清单校验（仅跳过“与固定发布版 SHA256 相等”的断言，并打印它自己的新 SHA256）。

---

## 六、三种刷写方法（任选一种即可）

> 三种方法底层调用的都是开源项目 ma1co/`Sony-PMCA-RE`（`pmca`）的同一个官方固件写入函数 `firmwareUpdateCommandInternal`，都会先跑相机硬件 `checkGuard` 检查电量/型号/版本，通过后把相机切到升级模式（`updater mode`），传输约 63.4MB 固件并发送完成指令，最后相机自动重启。

### 方法一：本仓库一键 `.bat` 与安全刷写脚本（推荐 Windows 用户，最稳、不踩 `comtypes` 坑）

本项目作者真机刷入英文 `5.01` 与中文 `5.03` 时验证通过的正是这条通道（两次均约 182 秒完成）。它专门规避了 Windows 上两个常见报错：
- 新版 `comtypes` 导致 `pmca` 导入 MTP 模块时报 `ImportError: _tagpropertykey`（本脚本完全不导入 MTP 模块）；
- 混用 `Windows-MSC` 和 `libusb` 枚举设备列表时抛异常中断（本脚本分开隔离枚举：先用原生通道或 libusb 做预检与切换，再用原生 `Windows-MSC` 连接升级模式的相机写入）。

#### 第 1 步：准备电脑软件环境
1. **安装 Python 3**（3.8 及以上均可）：从 [python.org](https://www.python.org/downloads/) 下载安装，安装第一屏**务必勾选 `Add python.exe to PATH`**。
2. **克隆官方 `Sony-PMCA-RE` 源码库**到本仓库根目录下（或任意位置）：
   ```bash
   git clone https://github.com/ma1co/Sony-PMCA-RE.git Sony-PMCA-RE
   ```
   如果没装 Git，也可以在 GitHub 页面点 `Code → Download ZIP`，解压后把文件夹重命名为 `Sony-PMCA-RE` 放到本仓库根目录（即与 `scripts/`、`drivers/` 同级）。一键 `.bat` 会自动找到它；放在别处的话，请设置环境变量 `PMCAROOT` 指向它（或运行时给 `flash_firmware.py` 传 `--pmca-dir`）。
3. **安装 Python 运行依赖**（不必装 pyinstaller 等打包工具，避开老版本固定依赖装不上的问题，直接装运行必需的包）：
   ```bash
   python -m pip install pyusb pywin32 pyyaml pycryptodomex asn1crypto axmlparserpy certifi pycparser tlslite-ng
   ```

#### 第 2 步：准备 USB 驱动（分两种情况）
- **情况 A：相机保持出厂默认驱动（“设备管理器”里显示为“USB 大容量存储设备 / USB Mass Storage Device”，即 `USBSTOR`）**
  - 可以不用装 Zadig！`flash_firmware.py --driver native` 直接走 Windows 原生大容量存储驱动（前提：相机里插了 SD 卡，且“此电脑”能看到相机盘符）。
  - 但如果你的相机 `PID_048E` 之前已经被 Zadig 绑成了 `WinUSB`（或你想用更通用的模式），请按情况 B 处理。
- **情况 B：用 Zadig 给相机 `NEX-5` 安装 WinUSB 驱动（推荐，兼容性最好）**
  1. 相机开机、插好 SD 卡、USB 设为 `Mass Storage` 模式并连接电脑。
  2. 运行本仓库自带的 `drivers/zadig-2.9.exe`（官方原版，签名者 `Akeo Consulting`）。
  3. 点菜单 `Options` → 勾选 **`List All Devices`**。
  4. 下拉列表里仔细选中 **`NEX-5`**（或 `Sony DSC`），核对下方 USB ID 为 **`VID_054C` / `PID_048E`**！
     - ❌ **千万看准 `PID_048E` 且设备名是 `NEX-5`**，不要选成鼠标、键盘、U 盘或其他带 `PID` 的设备！
  5. 右侧驱动目标选择 **`WinUSB`**，点击 **`Replace Driver`**（或 `Install Driver`），等十几秒提示成功。
  6. 关闭 Zadig。此后“此电脑”里暂时看不到相机盘符是**正常现象**（因为驱动已从 USB 磁盘换成 WinUSB，不影响拍照），恢复方法见第八节。
  7. 如果走 `libusb` 通道需要用户态库 **`libusb-1.0.dll`**：可从 [libusb 官方 Releases](https://github.com/libusb/libusb/releases) 下载最新 release zip，解压后在 `libusb-1.0.28/VS2022/MS64/dll/libusb-1.0.dll`（64 位 Python）或 `MS32/dll/libusb-1.0.dll`（32 位 Python）找到它，**直接放进本仓库的 `drivers/` 文件夹**即可（`flash_firmware.py` 会自动找到并加载，无需复制进 `System32`）。

#### 第 3 步：下载 `.dat` 固件并先跑一次“只预检不刷写”
1. 从[第三节表格直链](#三固件与底包下载release-v100-直链--sha256)下载你要的 `.dat`，放到本仓库的 **`firmware-dat/`** 文件夹里（文件名保持和表格一致；或者刷的时候直接把 `.dat` 拖到 `.bat` 图标上）。
2. 双击运行 `scripts/windows-oneclick/` 下的：
   - **`5_只预检不刷写_验证固件与电池(可拖dat到上面).bat`**
   - 按提示把要刷的 `.dat` 拖上去或输入路径回车。看到 `checkGuard PASSED!` 和 `Pre-check succeeded; NOTHING was written to flash.` 就说明电量、机型、版本号全部合格（这一步**绝不会写任何固件**）。

#### 第 4 步：双击对应刷机 `.bat`，输入 `YES` 开刷
``scripts/windows-oneclick/` 下的刷机脚本（含新增全语言版）：
- `6_刷入全语言自由切换版_v5.06(可切换中日英等语言).bat` → **刷全语言自由切换版 `v5.06`（推荐想自由切语言的用户）**
- `1_刷入简体中文_v5.03(需满电+输YES).bat` → 刷锁死中文 `5.03`
- `2_刷入英文固件_v5.01(需满电+输YES).bat` → 刷英文 `5.01`
- `3_回滚英文菜单_v5.09(从中文v5.03升版回滚需满电).bat` → 中文 `5.03` 刷回英文用
- `4_回滚日文官方原版_v5.32恢复包(需满电+输YES).bat` → 恢复官方日文原版用

也可以直接用命令行运行 `scripts/flash_firmware.py`（支持更多参数）：
```bash
# 仅预检（不写闪存）：
python scripts/flash_firmware.py firmware-dat/NEX-5_zh-CN-native_v5.03_patched.dat --guard-only

# 正式刷写（交互输入 YES）：
python scripts/flash_firmware.py firmware-dat/NEX-5_zh-CN-native_v5.03_patched.dat

# 完整参数示例（指定 pmca 路径、libusb dll、驱动后端）：
python scripts/flash_firmware.py firmware-dat/NEX-5_zh-CN-native_v5.03_patched.dat --pmca-dir D:/Sony-PMCA-RE --libusb-dll drivers/libusb-1.0.dll --driver auto
```
正常输出应包含：`checkGuard PASSED!` → `Sending switchMode()` → `Updater device found! Invoking official firmwareUpdateCommandInternal...` → `5% ... 100%` → `Done` → `FLASH DONE!`。约 3 分钟后相机自动重启。

---

### 方法二：直接用 ma1co 官方 `pmca-console`（官方原版命令行）

你可以选择下载官方编译好的 `pmca-console.exe`（[Sony-PMCA-RE Releases](https://github.com/ma1co/Sony-PMCA-RE/releases/latest)，PyInstaller 单文件，已内置匹配的 Python 依赖与 `comtypes`），或第方法一第 1 步克隆的源码用 `python pmca-console.py` 运行。

- 如果相机是**原生 USBSTOR 驱动**（没装 Zadig，此电脑能看到盘符）：
  ```bash
  python pmca-console.py firmware -f NEX-5_zh-CN-native_v5.03_patched.dat -d native
  ```
- 如果相机已装 Zadig **WinUSB 驱动**：
  ```bash
  python pmca-console.py firmware -f NEX-5_zh-CN-native_v5.03_patched.dat -d libusb
  ```

#### 官方 CLI 在 Windows 上最常见的两个现象与对策（重要）
1. **刷到一半提示 `Switching to updater mode` / `Waiting for camera to switch...` 然后报 `Operation timed out. Please run this command again when your camera has connected.`**
   - **这不是变砖，也不要慌！** 原因：用 `-d libusb` 启动时，预检和 `checkGuard` 其实都已经通过了，相机也已经被成功切换进了升级模式（屏幕上显示升级界面/进度提示）；但相机切换后 USB 身份变成了 `PID_03E2`（`Sony Camcorder`），Windows 默认给这个新身份绑了系统自带 `USBSTOR` 驱动，`libusb` 在 Windows 下打不开被 `USBSTOR` 占用的设备，所以 `pmca` 在同一个 driver 句柄里等不到它，官方脚本自己就提示你“请重新运行此命令”。
   - **正确做法（官方脚本设计的续刷机制）**：保持相机不要动（如果屏幕提示可以按电源重开进升级模式也可照屏幕提示），**立刻再运行一次命令，改用 `-d native`**：
     ```bash
     python pmca-console.py firmware -f NEX-5_zh-CN-native_v5.03_patched.dat -d native
     ```
     这次 `pmca` 直接识别出 `Sony Camcorder is a camera in updater mode`，跳过 `switchMode` 直接开始写固件，约 3 分钟刷完自动重启。
   - 如果此时屏幕上的提示消失了、相机自动退回普通模式，重新插拔 USB 或开关机后从头再跑一次即可（未写完 `complete()` 前相机仍运行原系统）。
2. **源码运行时 `importDriver` 报 `comtypes` 相关 `ImportError` / `_tagpropertykey`**
   - 因为 `-d native` 会同时导入 MTP 模块（`windows/wpd.py` → `comtypes`），新版 `comtypes`（1.4+）缓存不兼容会报错。
   - 解决办法任选其一：
     - 降级 `comtypes`：`python -m pip install "comtypes==1.1.14"`；
     - 或直接改用本仓库的 `scripts/flash_firmware.py`（根本不加载 MTP 模块，没这个问题），或用官方编译好的 `pmca-console.exe`。

---

### 方法三：不信现成固件？自己从索尼官方包离线生成（100% 逐字节复现）

开源最大意义在于**可验证、可复现**。本项目 `scripts/build_firmware.py` **只用 Python 标准库**（`hashlib`、`zlib`、`tarfile`、`zipfile`、`struct` 等），不运行任何第三方 exe，不联网：

1. 准备好索尼官方升级器 `NEX-5V5_Update1112a.exe`（可从第三节 Release 下载，也可自己从索尼官网存档找；脚本会强制核对它的 SHA256 为 `f92857e0...`，不对就拒绝执行）。
2. 运行：
   ```bash
   # 一次生成全部 6 个标准固件到 ./out_firmware（含全语言 multilang）：
   python scripts/build_firmware.py --mode all --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware

   # 单独生成全语言自由切换固件 v5.06：
   python scripts/build_firmware.py --mode multilang --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware

   # 或只生成中文固件：
   python scripts/build_firmware.py --mode zh --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe
   ```
3. 生成过程中脚本会自动执行：
   - 官方 EXE、提取出的官方 `firmware.dat`（`.dat` 内层 FDAT）、明文固件 tar、`main` 主程序五重 SHA256 基线核对；
   - **密码学回环自证**：用 `CXD4115_ilc` SHA1 流密码算法把未改官方明文重新加密，断言结果与索尼官方密文**逐字节 100% 一致**（证明加解密器完全精确，没有破坏固件结构）；
   - 生成后再次反向解密生成的 `.dat`，与内存明文逐字节比对；
   - 校验 tar 内全部 **80 项 `.sum` 清单文件的 CRC32 与文件大小**、`main` 权限位 `0755`；
   - 断言最终产物 SHA256 与 Release 发布版完全一致。

生成的 `.dat` 可以用方法一或方法二刷入。

---

## 七、图形界面 `pmca-gui` 说明

`pmca-gui`（`Sony-PMCA-RE` 的图形界面）主要用于安装 PlayMemories 相机 App 和进 updater shell 调参，其固件更新相关入口对**自定义修改版 `.dat`** 的支持不如命令行直接（`pmca-gui` 主要拉取官方固件映射表）。**刷本项目修改版 `.dat` 请用上面的命令行/一键脚本方式**，稳定可控。

---

## 八、刷完机后“此电脑”看不到 SD 卡盘符怎么办？（恢复原生读卡器驱动）

如果你用过 Zadig 给相机绑了 `WinUSB`（或 `libusb-win32`）驱动，相机拍照、菜单、刷机全部正常，只是 Windows 把它当成自定义 USB 设备而不再挂载 U 盘盘符。**两种简单解决办法**：

- **日常最省事**：用**读卡器**直接插 SD 卡到电脑拷照片（速度还比 NEX-5 的 USB 2.0 快）。
- **恢复相机直连显示盘符**：
  1. 相机开机并用 USB 连电脑（此时保持相机当前连接状态）；
  2. 右键开始菜单 → `设备管理器` → 在 `通用串行总线设备`（或 `通用串行总线控制器` / `libusb-win32 devices`）下找到 **`NEX-5`**（双击 → `详细信息` → `属性` 下拉选“硬件 ID”，确认是 `USB\VID_054C&PID_048E`）；
  3. 右键 → **`卸载设备`** → 如果弹出选项，勾选 **`删除此设备的驱动程序软件`**（或“尝试删除此设备驱动程序”）→ 确定；
  4. 拔掉 USB 线，等 5 秒重新插上。Windows 会自动安装原生 `USBSTOR` 驱动，“此电脑”里就会重新出现 SD 卡盘符。

---

## 九、常见问题 FAQ（排错速查）

- **Q1：提示 `Firmware update error: Low battery`？**
  A：电池电压没到索尼升级阈值。脚本在任何闪存写入前就会中止，相机绝对安全。**用座充把电池充满**（不要用 USB 充，没用），或换一块满电电池。注意：刚刷完一次机后的电池容易触发此保护，连续刷机务必中途充电。
- **Q2：提示 `Invalid version`（`0x142`）或版本检查不通过？**
  A：目标固件版本号低于或等于相机当前版本，被防降级拦截了。查看[第五节版本阶梯表](#五版本阶梯与回滚路线图防降级避坑核心)，选择更高版本的目标包，或用 `build_firmware.py --version-minor` 生成更高版本号的目标固件。
- **Q3：提示 `No devices found` / 找不到相机？**
  A：按顺序检查：① 相机是否开机、屏幕亮着；② `USB接続` 是否设为 `Mass Storage`（不是 MTP）；③ SD 卡是否插好（原生 Windows-MSC 需要盘符）；④ 设备管理器里有没有带感叹号的 `NEX-5`（驱动没装好，用 Zadig 重装 WinUSB）；⑤ 换个 USB 口/线；⑥ 是否没装 `libusb-1.0.dll`（见第六节点 B-7）。
- **Q4：中文菜单里某个生僻字或特殊符号是方框？**
  A：我们在刷前已对中文语言表全部 2,234 个字符串的 1,016 个不同 Unicode 码点与 GB18030 字体 `cmap` 做过全量比对：**所有普通菜单汉字 100% 有字模**。GB18030 字体唯一不含的那 23 个码点全是换行控制符 `\n` 以及语种名称列表里的阿拉伯字母、泰文字母、音标字母（如 `ا`、`ท`、`ç`、`ñ`）——它们只出现在多语言自写名称字符串里，日版语言菜单被我们的补丁统一成中文后根本不会去显示那些外语自写名称。如果你在某具体界面看到了方框，欢迎到 Issues 贴出屏幕文字或照片。
- **Q5：升级进度卡在 0% 或中途断了怎么办？**
  A：只要还没走完 `100%` 和 `complete()`，初代 NEX-5 的升级分区机制不会覆盖当前运行系统，相机关机重开或重插 USB 后通常仍回到原系统（屏幕提示升级中断/请重新连接电脑属正常保护提示）。此时换满电电池、换 USB 口，重新运行脚本即可。真正开始写入后**绝对不要人为断电**。
- **Q6：项目固件会被 Windows Defender 或杀毒报毒吗？**
  A：仓库里的固件 `.dat` 是数据文件，`build_firmware.py` 和 `flash_firmware.py` 全部是透明可读的纯 Python 源码；`zadig-2.9.exe` 是 Zadig 官方签名原版（可用 `Get-AuthenticodeSignature` 验证签名者 `Akeo Consulting`）。破解/补丁类工具偶尔会被启发式引擎误报，我们承诺源码无任何混淆、无任何后门，欢迎逐行审计或完全自己本地生成固件。

---

## 十、仓库目录结构说明

```text
sony-nex5-jp-to-zh-en/
├── README.md                         # 本说明（中文超详细主文档）
├── README.en.md                      # English summary
├── LICENSE                           # 原创脚本/文档 MIT 许可（含索尼版权附加说明）
├── SHA256SUMS.txt                    # 仓库内文件哈希清单
├── docs/
│   ├── 固件修改字节对照表.md         # 精确到每个字节的修改位置、原值/新值与 ARM 指令含义表
│   ├── 原理与逆向细节.md             # main ELF 结构、偏移、字库选择、加解密与真机 stgsrv 实测记录
│   ├── 刷写与驱动排错指南.md         # USB PID 变化、三种驱动后端、WinUSB/libusb 排错、Senser/testcmd 等
│   └── images/                       # 参考图片
├── drivers/
│   ├── zadig-2.9.exe                 # Zadig 2.9 官方原版（签名 Akeo Consulting）
│   └── README-驱动说明.md            # 驱动安装/卸载/Zadig 安全校验/恢复 USBSTOR 指南
├── firmware-dat/
│   └── README-把下载的固件放这里.txt # 引导放置从 Release 下载的 .dat（git 不直接存 63MB 大文件）
└── scripts/
    ├── build_firmware.py             # 纯标准库离线固件生成器（支持 --version-minor 解锁防降级）
    ├── flash_firmware.py             # 安全刷写/预检脚本（基于 pmca，规避 comtypes 与混合枚举坑）
    └── windows-oneclick/             # 5 个 GBK 编码中文一键批处理（可拖拽 .dat 运行）
```

> 为什么 63MB 的 `.dat` 固件放在 Release 附件而不是直接放进 git 仓库文件树？
> 为了让大家 `git clone` 秒速完成、不用每次拉几百 MB 固件历史，同时避免 GitHub 单文件 100MB 限制和大对象推送中断；需要哪个固件点第三节直链单独下载即可。

---

## 十一、版权、免责声明与致谢

- **原创部分许可**：本项目的离线生成脚本、刷写辅助脚本、批处理脚本和文档采用 **MIT License**（见 `LICENSE`），欢迎自由使用、修改、转载，若能注明出处则更好。
- **第三方与索尼版权**：索尼官方固件（包括 `NEX-5V5_Update1112a.exe`、官方 `firmware.dat` 以及基于其修改的 `.dat` 中未改部分、内嵌字体）版权归 **Sony Corporation（索尼公司）** 所有；字体与程序资源在固件内原生存在，本项目未引入外部字体。将这些固件文件发布在此仅供个人设备固件修复、语言本地化和学习研究交流使用，请支持正版，商业用途请自负法律责任。`zadig-2.9.exe` 版权归 Zadig / Akeo Consulting 所有（GPL/LGPL 开源软件）。
- **免责声明**：刷机有风险（尤其是刷写中途断电、刷错机型）。本项目固件与脚本均在作者本人的日版 `NEX-5` 上实测通过，但不对任何使用者的设备损坏、数据丢失或保修失效承担责任。**刷机即表示你已理解风险并自愿承担。**
- **前人致谢（站在巨人的肩膀上）**：
  - **Someone1.00**：初代 NEX 系列经典 `jap2eng` 语言补丁器的作者，奠定了“改 `main` 语言表指针绕过区域锁”的思路与精确偏移基础；
  - **ma1co** 及 [`Sony-PMCA-RE`](https://github.com/ma1co/Sony-PMCA-RE) 项目贡献者：开源了索尼相机 USB 协议实现、固件解包打包工具 `fwtool`（`CXD4115_ilc` 流密码算法即来源于社区逆向成果）、升级模式通信协议与 `checkGuard` 机制，没有它就没有安全刷入自定义固件的可能；
  - **nex-hack / personal-view 社区前辈**（包括 Vlad 等早期拆解 NEX 固件的研究者）与 Zadig（Pete Batard / Akeo Consulting）作者：让复古相机爱好者能继续玩转机内系统。
