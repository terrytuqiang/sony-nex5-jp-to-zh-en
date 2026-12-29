# 官方 Bkup API 与参数存储机制 —— 只读研究工具包（实验研究区）

> ⚠️ **研究性质声明**：本目录是为了继续研究“日版 NEX-5 官方 Bkup 参数接口能否在不触发防篡改保护的前提下安全读写”而建立的实验研究区。**当前所有工具全部是只读设计**（不调用任何备份写函数、不改相机参数、不刷写固件）。在完成充分验证前，请勿将本目录用于任何写入 EEPROM / 参数文件的实验。

## 目录内容
1. **`build_bk_readonly_elf.py`**：纯 Python 标准库 ARM ELF 生成器（自检部分需要 `capstone`），在电脑上离线生成 `bk_probe_readonly.elf`。
   - 生成物只动态导入官方 `libAppBackupApi.so` 的 **`Bkup_init`、`Bkup_start`、`Bkup_read`** 三个函数，**不导入任何写参数/刷机/重置函数**；打印输出与退出进程只使用 Linux 内核 `write` 和 `exit_group` 系统调用。
   - 生成器运行后自动执行严格静态自检：检查 ELF 头/程序头/动态段、PLT 桩与 `.rel.plt` 重定位槽位一一对应、动态符号表名称，扫描全二进制所有 `BL` 目标（只允许跳转到上述 3 个 PLT 桩或内部十六进制打印子程序）以及所有 `svc` 指令（系统调用号只允许 `4`=write、`248`=exit_group）。
   - 离线重新生成：
     ```bash
     python build_bk_readonly_elf.py
     ```
2. **`bk_probe_readonly.elf`**：生成器产出的只读 ARM ELF（大小 3,096 字节，仅作离线 ELF 构建技术研究留档）。
   - ⛔ **重要安全警示（切勿上机运行，尤其严禁在升级模式 Updater 下运行）**：后续深入反汇编证实，`Bkup_init` 内部会实例化并启动后台消息线程（`BackupWorker`/`BackupMessageThread`，依赖索尼正常系统的 `/dev/ipcm` 进程间通信环境），影子内存子系统还包含打开 `/dev/mem` 映射共享物理内存的路径。在精简升级模式下运行它曾实测导致 shell 断开与相机 USB SCSI 挂起（需拔电池断电重启恢复，闪存固件与设置未受损）。本工具代码内本身不含任何写 EEPROM/文件指令，但官方库 `Bkup_init` 的副作用使其不适合脱离正常后台环境运行；请仅将其作为纯 Python 生成 ARM ELF 与静态白名单自检的技术参考。
3. **`pull_param_files_ro.py`**：严格串行、只读的参数文件拉取脚本（通过升级模式工具 shell 运行，**绝不刷写固件**）。
   - 把设置分区 `/dev/nflasha2` 以 **`mount -t vfat -o ro`（只读挂载）** 挂到 `/mnt1`，只列出并下载 `backup/`、`factory/` 下的**普通文件**（绝不下载目录、shell 后台线程彻底退出后再执行 `PULL` 避免 USB 序列号并发冲突），结束后卸载并发送 `EXIT` 正常退出升级模式。
   - 默认要求终端输入 `YES` 才会执行（非交互脚本调用可加 `--yes` 跳过）。
   - 运行环境：需要 `pmca`（Sony-PMCA-RE）与 `nex5_lang_common.py`（用环境变量 `NEX5_LANG_COMMON_DIR` 指定其所在目录）。它会临时 `switchMode` 切换相机到升级画面，请确保相机开机连接 USB、电池电量充足、中途不拔线。

## 产物 SHA256
- `bk_probe_readonly.elf` SHA256：`0e2cc2579f3e73bb75e7e6e042952ce38dd5a8053d123e36f44675b76b9ddfdf`

详细反汇编依据与安全机制结论见主研究文档：[官方 Bkup 机制与 EEPROM 安全研究](../../docs/%E5%AE%98%E6%96%B9Bkup%E6%9C%BA%E5%88%B6%E4%B8%8EEEPROM%E5%AE%89%E5%85%A8%E7%A0%94%E7%A9%B6.md)。

> **最新真机只读验证进展**：已通过 `pull_param_files_ro.py` 成功将 11 个原始参数文件只读拉取并完整备份到电脑（全程未写相机）。逐字节比对证实：① 组 1 语言掩码（`0x00120400`）在 `Hreg.bin` 的 `0x1204` 处值为 `0x00000002`（只开日语），`LANG_GROUP`（`0x1202`）值为 `1`；② 组 5（`LANG_GROUP=5`）对应的掩码在文件中出厂即为全开启 `0xFFFFFFFF`；③ 但 `0x1202` 与语言掩码全部位于 `Preg.bin` 防篡改基准文件 100% 覆盖的保护段（`Hreg` `0x1200`–`0x1300`）内——**证明硬改文件必触发保护比对，只能走官方 API 同步**。详见主研究文档第八节。