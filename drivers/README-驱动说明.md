# 驱动说明（drivers 目录）

本目录提供在 Windows 上连接、刷写日版索尼初代 NEX-5 所需的官方签名驱动工具与使用说明。

## 目录内文件

### `zadig-2.9.exe`（Zadig 官方原版 2.9）

- **用途**：给相机的大容量存储 USB 接口（`VID_054C&PID_048E`，设备名 `NEX-5`）安装 `WinUSB` 驱动，以便使用 `libusb / pyusb` 直接访问设备（不依赖 Windows 磁盘驱动，也不受“必须插 SD 卡才有盘符”的限制）。
- **来源**：Zadig 官方网站 [https://zadig.akeo.ie/](https://zadig.akeo.ie/) 发布的原版 `zadig-2.9.exe`（作者 Pete Batard / Akeo Consulting），未经任何修改、重新打包或加壳。
- **文件大小**：5,334,088 字节
- **SHA256**：

    4ecaa95df3da3621486a043aef8b3050b8bafe7c901402871e816229ef82039b

- **数字签名验证**：本文件带有有效的微软 Authenticode 签名，签名者为 **Akeo Consulting**（状态 `Valid`）。你可以自己在 PowerShell 里验证：

    Get-AuthenticodeSignature .\zadig-2.9.exe | Format-List Status, SignerCertificate
    # 或查看签名者简称：
    (Get-AuthenticodeSignature .\zadig-2.9.exe).SignerCertificate.Subject

## 安全使用 Zadig 的黄金规则（血的教训：千万别选错设备！）

Zadig 会列出电脑上所有 USB 设备（包括鼠标、键盘、U 盘、蓝牙适配器、手绘板等）。**如果误给鼠标或键盘装了 WinUSB，鼠标/键盘会立刻失灵**（虽然重启或卸载驱动能恢复，但很麻烦）。所以请严格遵守下面步骤：

1. **先插上并开机你的 NEX-5 相机**，确认相机已处于 **Mass Storage（大容量存储 / `マスストレージ`）** 模式。
2. 运行 `zadig-2.9.exe`（Windows 若弹出 UAC 用户账户控制提示，点“是”允许，因为安装内核驱动需要管理员权限）。
3. 点顶部菜单 **Options → List All Devices**（勾选“列出所有设备”）。
4. 在设备下拉框里找到 **NEX-5**（部分系统显示为 **Sony DSC** 或 **Sony Camcorder**）。
5. **选中后先看下方 USB ID 两栏**：必须显示 **VID = 054C，PID = 048E**！
   - `054C` 是索尼的厂商 ID；
   - `048E` 是初代 NEX-5 普通存储模式的设备 ID；
   - 如果 PID 不是 `048E`（例如显示其他数字），**立刻停手换设备条目**，不要在不确定的设备上点替换！
6. 确认右侧驱动框选择的是 **WinUSB**（旁边的上下箭头可以切换 WinUSB / libusb-win32 等，本教程统一选 WinUSB）。
7. 点击 **Replace Driver**（首次安装也可能显示 **Install Driver**）按钮，耐心等待 10~30 秒，出现 “The driver was installed successfully” 提示框后点确定。
8. **关闭 Zadig**。此时如果“此电脑”里原来的 SD 卡盘符消失了，**这是正常的**，不是 SD 卡坏了。

## 刷完机后如何恢复“电脑识别 U 盘盘符”？

详见主文档：[../docs/刷写与驱动排错指南.md](../docs/%E5%88%B7%E5%86%99%E4%B8%8E%E9%A9%B1%E5%8A%A8%E6%8E%92%E9%94%99%E6%8C%87%E5%8D%97.md) 第四节。最简步骤复述：

1. 保持相机连电脑；
2. 打开“设备管理器” → 找到 **NEX-5**（硬件 ID 确认为 `USB\VID_054C&PID_048E`）→ 右键“卸载设备” → 勾选“删除此设备的驱动程序软件” → 确定；
3. 拔掉 USB 线等 5 秒再插回，Windows 自动装回原生驱动，盘符即恢复。

## 关于 libusb-1.0.dll（很多新手在这里卡住）

再次强调：**Zadig 安装的是内核驱动，并不会给你提供 Python pyusb 需要的 libusb-1.0.dll 文件！**

如果你运行刷写脚本看到类似 `No backend available`、`usb.core.USBError` 或 pyusb 找不到 libusb 的错误：

1. 打开 [libusb 官方 Releases](https://github.com/libusb/libusb/releases)，下载最新版的 Windows 预编译压缩包（`libusb-1.0.xx.zip`）；
2. 解压，根据你的 Python 位数选 DLL（查看 Python 位数可在 Python 里运行 `import struct; print(struct.calcsize("P")*8)`，输出 `64` 就是 64 位）：
   - 64 位：压缩包内 `libusb-1.0.xx/VS2022/MS64/dll/libusb-1.0.dll`（部分版本目录为 `MS64/dll/`）；
   - 32 位：对应 `MS32/dll/libusb-1.0.dll`；
3. 把这个 `libusb-1.0.dll` 复制到**本 `drivers/` 文件夹里**即可！

本项目的 `scripts/flash_firmware.py` 启动时会自动搜索本 `drivers/libusb-1.0.dll` 并优先加载它，完全不需要你手动复制进 `C:\Windows\System32`。
