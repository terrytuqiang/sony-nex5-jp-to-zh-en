# 官方 Bkup 机制与 EEPROM 安全研究（研究笔记 · 持续更新）

> **写作背景**：本项目在实现“日版 NEX-5 改中文”时，曾深入研究“不修改固件代码、直接修改机身 EEPROM（持久参数）来解锁多语言”的可行性。本文记录所有**已经通过反汇编或真机测试证实**的结构与安全机制，解释**为什么绕开系统硬写 EEPROM 参数文件有真实风险**，并为后续有兴趣的朋友指出**相对安全的官方 API 研究方向**。
> ⚠️ **本文仅为逆向研究记录，不提供未经验证的 EEPROM 写入教程。在未充分验证官方 API 行为前，请勿强行改写相机参数文件。**

---

## 一、这台机器的“EEPROM / 持久参数”到底是什么？

- 硬件存储位置：内置闪存上的独立设置分区，块设备节点为 `/dev/nflasha2`（vfat 文件系统）。在正常相机系统里挂载于 `/boot`；在升级模式（updater shell）下手动挂载即可只读访问。
- 分区目录结构（真机只读挂载实测 `ls` 输出）：
  - `backup/` 目录（用户运行参数存放处）
  - `factory/` 目录（出厂默认参数存放处）
  - 其他目录/文件：`accy`、`cas`、`dsc`、`etc`、`gps`、`updater`、`suspend` 等。
- 底层存取库：参数由索尼官方备份库管理——
  - `0800_appli/usr/lib/libAppBackupApi.so`：上层 C 接口库（导出 `Bkup_init`、`Bkup_start`、`Bkup_read`、`Bkup_write`、`Bkup_pread`、`Bkup_pwrite`、`Bkup_flush`、`Bkup_reset`、`Bkup_getState` 等函数）。
  - `0800_appli/usr/lib/libBackupCore.so`：核心引擎（C++ 类 `CategoryTable`、`ShadowTable`、`ShadowAccesser`、`FileAccesser`、`CommonMethod`、`DetectMethod`、`PackageTable`、`ResetTable` 等）。
  - `0800_appli/usr/lib/libBackupTable.so`：参数描述表 `DataTable` 与重置表 `ResetTable` 等数据表。

---

## 二、EEPROM 文件是否加密？（已反汇编证实：不做密码学加密）

- 在 `libBackupCore.so` 中核查动态依赖（`DT_NEEDED`）：只有 `libsonyc.so`（索尼 C 库）、`libsonygcc_s.so.1`、`libsonysupc++.so.6`、`libsonypthread.so`。
- 核查未定义导入符号（`UND`）：只有 `slibc_open`、`slibc_close`、`slibc_lseek`、`slibc_read`、`slibc_write`、`slibc_fsync`、`slibc_fcntl`、`mmap`、`memcmp`、`memcpy` 等常规文件与内存操作函数，**没有任何 AES/DES/SHA 等加解密算法库导入**。
- 反汇编最底层文件读写函数 `backupFileRead`（VA `0x27F0`）与 `backupFileWrite`（VA `0x2714`）：逻辑均为 **`open` → `lseek`（定位到计算出的偏移）→ `read` / `write` → `close`**，中间没有任何 XOR、置换或密文编码步骤。

**结论**：持久参数 `.bin` 文件本身不做密码学加密，参数值以原始二进制数值形式按表驱动存放。**但这绝不意味着可以直接改字节！**（见第四节防篡改与镜像机制）

---

## 三、参数 ID 到存储文件的映射规则（已从 libBackupTable.so / libBackupCore.so 反汇编验证）

### 1. DataTable 虚表与字段映射公式
在 `libBackupTable.so` 中，`DataTable` 的查询方法逻辑极简：
- `getCategoryId(id)`（VA `0x2F0`）：`return id >> 24`（取最高 1 字节作为类别号 `category`）。
- `getOffset(id)`（VA `0x2F8`）：`return (id >> 8) & 0xFFFF`（取中间 2 字节作为类别内字节偏移）。
- `getSize(id)`（VA `0x304`）：通过内部二分查找表（记录步长 20 字节 = 5 个 uint32）查到该 `id` 对应的记录并返回 `[记录+4]` 字段（大小）。

已在 `libBackupTable.so` 数据表中实地检索验证的相邻参数记录（5 个 uint32 一组，形如 `[id, size, 0, 0, 1]`）：

| 参数 ID（十六进制） | 表内记录 | 对应含义（结合 main 逆向与真机测试） | 计算出的 category | 计算出的偏移 offset | 大小 |
|---|---|---|---|---|---|
| `0x00120000` | `[0x120000, 0x1, ...]` | 某基础参数 | `0` | `0x1200` | 1 |
| `0x00120200` | `[0x120200, 0x1, ...]` | **`LANG_GROUP`（stgsrv 参数 165，语言组）** | `0` | `0x1202` | 1 字节 |
| `0x00120300` | `[0x120300, 0x1, ...]` | 另一参数 | `0` | `0x1203` | 1 字节 |
| **`0x00120400`** | **`[0x120400, 0x4, ...]`** | **语言组 1（日版 `LANG_GROUP=1`）对应的语言启用掩码**（`main` 的 `0x10D258` / `0x10D508` 用 `Bkup_read` 读取并统计 bit） | `0` | `0x1204` | **4 字节** |
| `0x00120800` | `[0x120800, 0x4, ...]` | 语言组 2（`LANG_GROUP=2`）语言启用掩码 | `0` | `0x1208` | 4 字节 |
| `0x00120C00` | `[0x120C00, 0x4, ...]` | 语言组 3 语言启用掩码 | `0` | `0x120C` | 4 字节 |
| `0x00121000` | `[0x121000, 0x4, ...]` | 语言组 4（`LANG_GROUP=4`）语言启用掩码 | `0` | `0x1210` | 4 字节 |
| `0x00121400` | `[0x121400, 0x4, ...]` | 语言组 5 / 0x88 语言启用掩码 | `0` | `0x1214` | 4 字节 |

> 说明：以上“文件内偏移”由 `DataTable::getOffset` 直接换算得到；最终落到磁盘文件的偏移还需要经过 `FileAccesser` 的 `headerSize`（文件头长度）换算（`FileAccesser::read` 逻辑为 `文件读取位置 = headerSize + offset`）。不同类别（category）的 `headerSize` 在 `FileAccesser::getHeaderSize` 中分支返回，研究时尚未把所有子类（如 `FileAccesserMeasures2BattOff` 的 `getDataOffset`）的完整偏移完全核对完——这也是**不能贸然拿公式直接去改文件**的原因之一。

### 2. 类别文件名表与主备/双组文件（重要发现）
`libBackupCore.so` 字符串表中的参数文件名（位于 `/boot/factory/` 与 `/boot/backup/` 下）：
- `factory/` 下：`Areg.bin`、`Hreg.bin`、`Asys.bin`、`Hsys.bin`、`Preg.bin`
- `backup/` 下：`Ausr.bin`、`Husr.bin`、`Ausr2.bak`、`Husr2.bak`

可以看到存在 **A 组与 H 组**两套相似命名，以及 `.bin` 与 `.bak` 备份扩展名，配合 `libBackupCore` 中 `selectDataArea`（选择数据区）、`compareMirrorData`（镜像比对）函数，表明**索尼参数存储具有多区冗余/主备镜像结构**。只改其中一个文件极易造成不同区之间不一致。

---

## 四、核心安全结论：为什么不能“强行硬写 EEPROM 参数文件”？

以下 5 点均有真实代码或实测依据：

### 1. Senser 维修协议接口受 HASP 密码保护（`error 128`）
- `pmca` 的 `readBackup`/`writeBackup` 走的是 Senser `AdjustControl`（功能码 `0x40`，子块 `0x603`，命令 `1`/`2`/`3`）。
- 机内处理库 `libsencore.so` 中导出了 `Regist_HaspId`、`Read_Hasp`、`Reset_Hasp` 等 HASP（服务钥匙保护）函数。
- **真机实测**：调用 Senser `readBackup` 返回 `Senser adjust control error 128`。这属于索尼售后维修密码/保护级别限制，普通用户和开源脚本无法直接用此通道读写参数。

### 2. 调试后门 `stgsrv setval` 只改运行内存，断电丢失
- 机内 `testcmd`（11KB 小程序）只是往命名管道 `/tmp/test_fifo` 写字符串，由运行中的 `main` 主进程接收处理。
- `main` 中 `stgsrv` 测试子命令表（文件 `0xDDCD08` 起）只有 `ver, help, setval, getval, enaval, getshm, clrvals, setvals, getvals, printvals, reset, ss, rel, id, val, tbl, paramId, exit` 共 18 项；其中 `ss` 与 `rel` 只是“显示同步状态 / 显示释放状态”，不提供直接落盘命令。
- `setval` 后端（`main` VA `0x106DBC`）走的是向服务进程发送内部消息（构建命令号 `0x8C` 的消息结构后调发送函数），更新运行时影子参数，**不触发官方菜单提交流程**。
- **真机实测**：`setval` 改 `LANGUAGE`（164）或 `LANG_GROUP`（165）后屏幕确实立即变化，但**拔掉电池彻底断电再开机后，参数恢复原值**（实测恢复为 `166=1, 165=1, 164=1`）。同时运行中改语言**不重载字库**，中文汉字用日文字体渲染产生大量方框。

### 3. 官方备份库存在专门的“防篡改检测与保护模式”（`DetectMethod`）
在 `libBackupCore.so` 符号表中存在完整的安全防护类 `DetectMethod`，成员函数包括：
- `detectFalsification`（VA `0x4078`）/ `compareMirrorData`（VA `0x3F64`）：反汇编可见它会从受保护文件中读取偏移 `0x10` 起 `0x400`（1024）字节的数据块，循环多个区段与当前数据进行比对（调用比对函数）。
- `protectionOn`（VA `0x41E0`）/ `protectionProcess`（VA `0x3F38`）：反汇编 `protectionOn` 可见它会遍历 **9 个类别**执行保护性 flush 操作、调用 `makeMirrorData` 建立保护镜像，最后设置全局保护状态标志（`setProtectionFlg`）。
- `recoverData`（VA `0x3E88`）：从保护数据恢复受损参数。

**这意味着**：如果外部强行改写参数文件导致保护镜像、受保护基准文件（如 `Preg.bin`）或主备区之间不一致，系统一旦执行防篡改检查，**轻则把参数恢复回镜像值（修改失效），重则进入保护模式锁定参数读写或触发初始化**。

### 4. 影子内存（Shadow RAM）与文件不同步导致的覆盖/竞争
- 反汇编官方写参数路径 `Bkup_write`（VA `0x894`）→ `Bkup_pwrite`（`0x83C`）→ `CommonMethod::write`（`0x1E44`）→ `CommonMethod::writeData`（`0x1CC4`）→ `BasicMethod::write`（`0x1680`）：
  1. `Bkup_pwrite` 首先检查库初始化状态与 `DataTable` 属性（例如类别 `3`、`4` 会被直接拒绝读写返回 0）；
  2. `BasicMethod::write` 通过 `ShadowAccesser` 的虚表方法获取地址、执行带锁/带标记的写入（`markDirty` 标记脏页），**写入的是 Shadow 影子内存，而不是直接写磁盘文件**；
  3. 真正写磁盘由 `Bkup_flush` / `BasicMethod::flush`（`0x174C`）→ `FileAccesser`（含 `writeSafely`、`checkFlushFlg` 落盘标志检查）完成。
- 因此，如果绕过库直接改磁盘上的 `.bin` 文件，**正在运行的系统影子内存里仍是旧值，下一次官方 flush 会直接把磁盘上的修改覆盖掉**；与正在进行的 flush 并发写同一文件还会产生文件内容竞争风险。

### 5. 存在参数联动表（`PackageTable`）与出厂重置表（`ResetTable`）
- `Bkup_init` 同时实例化了 `PackageTable`（打包/联动参数表）与 `ResetTable`（重置参数表）。部分参数修改需要成组同步更新；而相机菜单执行 `Reset`（恢复出厂）时会依据 `ResetTable` 把可重置参数恢复到出厂默认值——**即使通过某种方式写入了语言开关，Reset 后是否保持也需要专门实测，不能想当然**。

---

## 五、更深入的研究发现：官方 `Bkup` 库的进程内引擎架构（供后续安全研究参考）

进一步反汇编 `libAppBackupApi.so` 发现，这套库的架构比“客户端-守护进程 IPC”更直接：

- **`Bkup_init`（VA `0x208`）是在调用进程内部直接 `operator new` 构造出整个引擎对象树**：
  - `CategoryTable`（`0x1F90`）、`ShadowTable`（`0x2030`）、`DataTable`（`0x1F50`）、`PackageTable`（`0x1FA0`）、`ResetTable`（`0x2040`）、`BackupSemaphoreSet`（`0x1F80`，信号量集，用于多进程/多线程加锁）；
  - `ShadowAccesserMeasures2BattOff`（`0x1F60`）与 `FileAccesserMeasures2BattOff`（`0x1F70`）；
  - `CommonMethod`（`0x1FE0`）与 `DetectMethod`（`0x1FB0`）；
  - 随后调用虚方法初始化并创建 `BackupWorker` 线程（`0x10CC`）。
- **`Bkup_read(id)`（VA `0x91C`）是 1~4 字节整数值读取包装**：内部调用 `Bkup_pread(id, &栈上变量)` 并把该 uint32 作为函数返回值返回（`main` 里正是直接拿 `r0` 当掩码值用）。
- **`Bkup_write(id, val)`（VA `0x894`）是按值传递写入包装**：把值放在栈上后调用 `Bkup_pwrite(id, &val)`。
- **`Bkup_flush`（VA `0xCC8`）**：包装调用 `Bkup_flush_async`（`0xBC8`，内部通过消息队列向 `BackupWorker` 投递 flush 任务并等待完成）。

### 由此推导出的“理论安全”研究方向（尚未在真机写测试，仅作研究路线记录）
相对安全的官方 API 路线应当是：**在正常相机 OS（不是精简升级模式 ramfs）的 Linux shell 下，运行一个链接官方 `libAppBackupApi.so` 的精简 ARM 程序，完整走 `Bkup_init()` → `Bkup_start()` → 官方读/写接口 → `Bkup_flush` 落盘流程**，由索尼自己的库去处理信号量加锁、影子内存更新、防篡改检查和主备镜像写入——**绝不在外部直接改 `.bin` 文件**。

在考虑任何写入实验之前，必须先完成的**安全前提（缺一不可）**：
1. **只在正常相机 OS 测试只读路径**：先验证小程序能否在 `Bkup_init`/`Bkup_start` 成功后用 `Bkup_read(0x00120400)` 和 `Bkup_read(0x00120200)` 读出与预期吻合的数值（例如组 1 掩码只有日语对应 bit 置位、`LANG_GROUP` 值为 `1`），全程不写一个字节；同时确认 `ShadowAccesser` 映射的是与 `main` 共享的物理影子内存（`/dev/mem` 映射一致性）。
2. **确认属性可写性与保护标志**：静态核查 `libBackupTable.so` 中 `0x00120400` 对应记录的第 5 个字段（`1`）与 `DataTable` 中 `dataKind`/`PackageTable` 的含义，确认它是否属于受保护不可写项（`Bkup_pwrite` 中对类别 3、4 的拦截已验证，但是否还有其他写保护检查需继续追踪 `CommonMethod::write` 的虚表调用 `vtable+0x14` 校验函数）。
3. **完整备份所有参数文件到电脑**：任何写测试前，把 `/boot/backup/` 和 `/boot/factory/` 下**全部文件原样只读下载到电脑留底并记录 SHA256**，确保万一异常可按原字节恢复。
4. **验证官方 API 在参数无效/拒绝时的行为**：避免在触发 `DetectMethod` 保护后无法自行解除。

> **当前结论**：由于上述前提尚未全部完成验证，本项目对外推荐的安全方案仍是**最小固件补丁放开语言菜单 + 用户通过官方菜单切换语言**（由官方菜单走正规参数提交和字库切换）。本研究笔记公开于此，作为后续安全探索的基础资料。

---

## 六、关键库文件哈希（便于他人核对分析的是同一版本固件）
- 本研究基于索尼官方 `NEX-5V5_Update1112a`（内部版本 `5.00`）解包文件，路径前缀 `0800_appli/usr/lib/`。
- 原始固件 `firmware.dat` SHA256：`409355e5afac691d0ad835a109e6ee353ead4ef8af792fc221ade336e16e5360`。
- `main`（ARM ELF，16,024,292 字节）官方原版 SHA256：`8bf19c42261e4cd8a06a367ff752da4a6e106218eb8d556cb92a14bab5c26e96`。
官方 Backup 三个共享库 SHA256（供核对同一版本分析目标）：
- libAppBackupApi.so: 501658a7ad008d6e5225aea63cca63d5adbef67da1bff6ecea94cad864c1791a
- libBackupCore.so: 662287060bd4845dbff416f60646230187c92882744027c0cf070d8b430362d6
- libBackupTable.so: b359a0c9db6a91fbb404a23ffa99f17d2b074fdb693122ddd27bbffa57135642


---

## 七、补充验证结论（本轮深入反汇编最新核准，修正早期推测）

以下结论均通过 `.dynsym` 符号表函数地址与重定位后虚表槽位自动对照确认（注意 Itanium C++ ABI 中这些类的 `_ZTV` 符号 `st_value` 起始处包含 `offset_to_top` 与 `typeinfo` 两个头字，对象内的 `vptr` 指向 `_ZTV` 的 `st_value + 8`）：

### 1. `DataTable` 真实虚表槽位（符号名实测对照）
| 对象 `vptr` 偏移 | 槽位函数 VA | 导出符号名 | 实际功能 |
|---|---|---|---|
| `+0x08` | `0x2B4` | `_ZN9DataTable13isValidDataIdEj` | `isValidDataId`（校验 ID 是否存在于 DataTable） |
| `+0x0C` | `0x2F0` | `_ZN9DataTable13getCategoryIdEj` | `getCategoryId`（`id >> 24`） |
| `+0x10` | `0x2F8` | `_ZN9DataTable9getOffsetEj` | `getOffset`（`(id >> 8) & 0xFFFF`） |
| `+0x14` | `0x304` | `_ZN9DataTable7getSizeEj` | `getSize` |
| `+0x18` | `0x318` | `_ZN9DataTable11getDataKindEj` | `getDataKind`（记录第 5 个 uint32 字段） |
| `+0x1C` | `0x32C` | `_ZN9DataTable10getBitMaskEj` | `getBitMask`（记录第 4 个 uint32 字段） |

- **修正早期一个槽位偏移偏差**：在 `libAppBackupApi.so` 的 `Bkup_pwrite`（VA `0x83C`）中：
  - 开头的局部检查函数 `0x1068` 反汇编为读取全局状态结构 `[r1 + 0x30]`（初始化引用计数，位于 BSS 结构基址处），若该计数为 `0` 则返回错误码 `5` 直接退出——**即必须先调用 `Bkup_init` 初始化后才能调用读写**。`0x1068` 返回非零时 `Bkup_pwrite` 把该错误码返回给调用者。
  - 状态检查通过后，读取全局结构 `[r4 + 4]` 的对象（经核对 `Bkup_init` 中 `str` 存储序列与 BSS 基址一致，确认该对象就是 **`DataTable` 实例**），调用其虚表 `+0xC` 方法（即 `getCategoryId(id)`）。若返回值为 `3` 或 `4`（两个无对应磁盘文件的废弃类别，文件名数组与大小表中类别 `3`、`4` 均为空），则执行 `mvneq r0, #0`（`mvn` 按位取反，返回 **`-1` = `0xFFFFFFFF`**，不是 `0`）拒绝操作。
  - 对于语言掩码 ID **`0x00120400`**：`getCategoryId` 返回 `0`（不等于 `3` 或 `4`），因此**通过这道类别检查**；随后调用 `CommonMethod::write(id, buf)`（其中 `Bkup_write` 的第二参数是值本身，`Bkup_pwrite` 的第二参数是数据缓冲区指针 `void*`，两者不要混淆）。

### 2. 官方写入链路的完整参数检查与 Shadow 写入顺序（已逐层反汇编确认）
1. `CommonMethod::write`（`0x1E44`）：先调 `DataTable::isValidDataId`（`vptr+8`）——若 ID 无效返回 `0` 则返回 `-1` 不写；再调 `DataTable::getBitMask`（`vptr+0x1C`），`0x00120400` 的记录中 `bitMask` 字段为 `0`，因此走普通整值写入分支 `writeData`，不走按位写分支 `writeBit`。
2. `CommonMethod::writeData`（`0x1CC4`）→ `BasicMethod::write`（`0x1680`）：
   - 第一步调用虚方法 **`BasicMethod::checkParameter(category, offset, size)`**（VA `0x1A38`）：检查 `category < CategoryTable::getCategoryNum()`（9），并检查 **`offset + size <= CategoryTable::getCategorySize(category)`**（防止越界写坏其他参数），不满足则返回 `-1` 拒绝写入；
   - 检查通过后依次对 `ShadowAccesser` 调用：`getAddr`（`vptr+0x10`）→ `lock`（`vptr+0x14`）→ `memcpy` 写入影子内存 → `markDirty`（`vptr+0x20`）→ `release`（`vptr+0x18`）。**至此官方 `Bkup_write` 只完成了带锁的 Shadow 影子内存写入**。
3. **落盘持久化由 `Bkup_flush`（`0xCC8` → `Bkup_flush_async`）触发**，经 `CommonMethod::flush` / `BasicMethod::flush` 调用 `FileAccesserMeasures2BattOff` 的文件写入方法（其 `write` 按类别分发到专门的 `writeUser`（`0x1170`）或 `writeDslr`（`0x1294`）内部方法——由索尼自己的代码同时维护对应类别的多份参数/镜像文件与落盘标志）。
   - **这从代码层面直接证明了**：索尼自己的写盘逻辑本身就分多个内部函数来维护主备/镜像文件（`writeUser`、`writeDslr`、`writeSafely`），外部人工只改其中一个 `.bin` 文件必然破坏其内部一致性设计。

### 3. 已离线构建并静态验证通过的“只读官方 API 探测工具”（未上机）
为后续安全验证 `Bkup_init`/`Bkup_start`/`Bkup_read` 在机内的行为，已在纯电脑上离线生成并静态验证了最小 ARM 动态 ELF（`bk_probe_readonly.elf`）：
- **零 libc 依赖**：只依赖 `DT_NEEDED = libAppBackupApi.so`（加载器自动连带加载 `libsonyc.so` 等），通过 `/lib/libsonyld.so` 动态链接，`DF_BIND_NOW` 立即绑定 PLT 外部函数；
- **绝对只读保证**：经脚本静态断言扫描，全文件所有 `BL` 调用只指向 `Bkup_init`、`Bkup_start`、`Bkup_read` 三个 PLT 桩和内部 hex 打印子程序，所有系统调用 `svc 0` 只使用 `write(4)` 与 `exit_group(248)`——**没有任何写文件、写参数或刷机调用**；
- 生成器脚本、产物 ELF 和只读参数文件拉取脚本已整理进仓库 [`research/bkup-readonly/`](../research/bkup-readonly/) 目录（附完整说明与 SHA256），供后续经用户授权后安全开展**只读**实测验证使用。

---

## 八、基于真机只读拉取的真实参数文件交叉验证（决定性铁证）

### 1. 11 个真实参数文件已只读备份到电脑（全程零写入相机）
在 `/dev/nflasha2` 只读挂载（`mount -t vfat -o ro`）下，通过升级工具 shell 的 `PULL`（严格串行：shell 线程退出后再传文件）将 `backup/` 与 `factory/` 下 11 个 `.bin`/`.bak` 文件原样下载到电脑备份。真机文件大小与 `CategoryTable::getCategorySize` 表完全吻合：

| 类别号 `category` | 真机文件路径（分区 `/dev/nflasha2` 内） | 真机实测大小 | 类别大小表中的值 |
|---|---|---|---|
| `0` | `factory/Hreg.bin` | 8,192 (`0x2000`) | `0x2000` |
| `1` | `factory/Hsys.bin` | 8,192 (`0x2000`) | `0x2000` |
| `2` | `backup/Husr.bin` | 8,192 (`0x2000`) | `0x2000` |
| `3`, `4` | （无文件，`FILE_NAME` 表中为 NULL） | — | `0x0`（不可读写，`Bkup_pwrite` 拒绝） |
| `5` | `factory/Areg.bin` | 245,504 (`0x3BF00`) | `0x3BF00` |
| `6` | `factory/Asys.bin` | 28,672 (`0x7000`) | `0x7000` |
| `7` | `backup/Ausr.bin` | 45,056 (`0xB000`) | `0xB000` |

同时实测发现：`backup/Ausr.bin` 与 `backup/Ausr2.bak` **SHA256 完全相同（逐字节相等）**，`Husr.bin` 与 `Husr2.bak` 也完全相同——每个 `.bin` 参数文件确实都有一个内容完全一致的 `.bak` 备份副本。这进一步印证手动只改单个文件必然导致与 `.bak` 不一致。

### 2. 参数文件头落盘完成标志 `"BUOK"`
对真实文件头部字节分析发现，带正常落盘标记的文件（如 `Ausr.bin`）在第 `0x0C` 偏移处有 ASCII **`"BUOK"`（Backup OK）魔数**，首 uint32 为 `0xCD`；而 `FileAccesserMeasures2BattOff::read` 代码中判断异常未完成标志用的常量是 `0xAAAAAAAA`。这证明参数文件头包含落盘完成状态标志，正常写入流程必须按规范更新头部标志与文件体，手工写文件跳过此机制会造成状态异常。

### 3. `0x00120200`（LANG_GROUP）与语言组掩码在真机 `Hreg.bin` 中的位置和内容 100% 吻合公式
对类别 `0` 对应的文件 **`factory/Hreg.bin`** 按 `getOffset(id)` 读取，结果与真机实测参数值惊人地一致：
- 文件偏移 `0x1202`（`0x00120200` 的偏移）处的 1 字节 = **`0x01`** —— 正是真机 `stgsrv` 读出的 **`LANG_GROUP = 1`**！
- 文件偏移 `0x1204`（`0x00120400` 的偏移，4 字节小端）处 = **`0x00000002`** —— 按语言位映射恰好只有 `bit 1` 置位，即 **只启用日语**！
- 后续 4 个组掩码依次紧邻排列（`0x1208`、`0x120C`、`0x1210`、`0x1214`，与 `DataTable` 中 `0x00120800`、`0x00120C00`、`0x00121000`、`0x00121400` 偏移一一对应），真机读出的 5 组掩码及解码语言数如下：

| `LANG_GROUP` 组号 | 掩码 Backup ID | `Hreg.bin` 中偏移 | 真机实测 uint32 掩码 | 开启语言数 | 包含的语言（按语言位映射解码） |
|---|---|---|---|---|---|
| **1（日版当前组）** | `0x00120400` | `0x1204` | `0x00000002` | **1 种** | 日语（bit 1） |
| 2 | `0x00120800` | `0x1208` | `0x000001B5` | **6 种** | 英、法、意、西、**简体中文**、繁中 |
| 3 | `0x00120C00` | `0x120C` | `0x00FF387D` | 17 种 | 英、法、意、德、西、荷、俄、葡、希腊、土、波、捷、匈、瑞典、挪威、丹、芬（欧洲组） |
| 4 | `0x00121000` | `0x1210` | `0x0100C7D5` | 11 种 | 英、法、西、**简体中文**、葡、繁中、韩、阿、波斯、泰、罗马尼亚 |
| **5（或 `0x88`）** | `0x00121400` | `0x1214` | **`0xFFFFFFFF`** | **全部 25 种** | **内置的“全语言组”档位——组 5 对应的掩码在真机 EEPROM 里本来就是全 1！** |

**重要研究推论**：理论上无需修改任何 4 字节掩码，只要把 `LANG_GROUP` 从 `1` 改为 `5`，语言过滤/计数函数就会从 `Hreg` 的组 5 位置读到现成的全语言掩码，从而让官方原生语言菜单放开全部 25 种语言（但必须由官方 API/流程写入，原因见下条铁证！）。

### 4. 铁证：语言组参数与语言掩码全部位于 `Preg.bin` 防篡改基准保护区段内
- `factory/Preg.bin` 文件大小实测为 **1,040 字节**（= **16 字节头 + 1,024 字节数据**），与 `libBackupCore.so` 的 `DetectMethod::compareMirrorData` 反汇编中读取参数完全吻合（该函数用 `offset = 0x10`（16）、`size = 0x400`（1024）读取文件保护数据）。
- 滑动窗口逐字节比对实测：`Preg.bin` 从偏移 `0x10` 起的 1,024 字节数据，对应的是 **`Hreg.bin` 从 `0x1200` 起的连续 1,024 字节区域（`0x1200`–`0x1600`）**：
  - **第 1 个 256 字节子段（`Hreg.bin` `0x1200`–`0x1300`）与 `Preg.bin` 中对应数据 256/256 字节 100% 完全一致（从未被改动过）**；
  - 后续 3 个 256 字节子段（`0x1300`–`0x1600`）与 `Preg` 快照匹配率约 35–39%（这些区段里的普通参数在出厂后的正常使用中已被合法修改过，属于差异基线快照的正常现象）。
- **`LANG_GROUP`（位于 `0x1202`）和 5 个语言组掩码（位于 `0x1204`–`0x1217`）全部落在这个从未变动、与 `Preg.bin` 受保护数据 100% 吻合的第 1 个子段内！**

**结论（决定性安全证据）**：语言组参数和语言掩码所在的 `0x1200`–`0x1300` 区段**被索尼防篡改基准文件 `Preg.bin` 覆盖保护**。如果用文件写入工具直接修改 `Hreg.bin` 中的 `LANG_GROUP` 或语言掩码而不经过官方库的防篡改/保护同步处理，一旦 `DetectMethod` 执行 `compareMirrorData` 将该区段与 `Preg.bin` 比对，就会判定数据不一致，触发恢复覆盖或进入保护模式（`protectionOn`）。

### 5. 对后续研究的指导意义
1. **绝对不能手动硬改 `Hreg.bin`** 中的 `LANG_GROUP` 或掩码——它们就在 `Preg.bin` 保护段里，手改必触发保护检查。
2. 要探索“官方原版固件 + 改 EEPROM 配置”，唯一安全可行的道路是**让索尼官方 `Bkup` 引擎自己去处理写入和保护同步**（在只读验证了 `Bkup_init`/`Bkup_start`/`Bkup_read` 在机内正常返回预期值、并查清 `CommonMethod`/`DetectMethod` 写入保护逻辑之后，再慎重评估 `Bkup_write` 对受保护属性是否被允许、以及 `Preg.bin` 是否会由官方流程同步更新）。
3. 若官方 `Bkup_write` 本身拒绝修改受保护属性（或 `Preg.bin` 只读保护不随 `Bkup_write` 更新），则说明索尼将该语言组锁定为硬件出厂属性，只能通过最小固件补丁放行语言菜单（即当前已在真机完美运行的 `v5.06` 方案），这也是一种干净且有价值的结论。

---

## 九、终极闭环：保护开关实锤、精确保护段表与后台自动恢复机制（路线 2 最终结论）

本节结论全部来自对官方原版 `libBackupCore.so` / `libAppBackupApi.so` 的精确符号级反汇编，并**逐字节用本机只读拉取的真实参数文件交叉验证通过**（验证脚本纯离线运行，未向相机写入任何数据）。

### 1. 保护开关位置与真机当前状态：`Preg.bin[0] == 1`（保护开启中）
- 反汇编 `getProtectionFlgv`（`libBackupCore.so` VA `0x3E10`）与 `setProtectionFlgb`（VA `0x40A4`）证实：二者通过 `backupFileRead` / `backupFileWrite` 读写的文件指针取自 GOT 槽 `0x124E8`，该槽经重定位后指向字符串 **`"/boot/factory/Preg.bin"`**，读写的正是 **`Preg.bin` 文件偏移 `0` 处的 1 个字节（保护开关标志）**。`DetectMethod::getProtectionState`（VA `0x3E6C`）将该字节非零归一化为 `1`。
- **真机拉取的 `factory/Preg.bin` 第 0 字节实测值 = `0x01`** → 证明本机 **参数防篡改保护当前确实处于开启状态**。这也直接解释了此前通过 Senser `BKRD` 直读部分受保护备份属性时返回 `error 128`（`Protection enabled`）的原因。

### 2. `Preg.bin` 精确保护段表（2 个区段，均经真机文件逐字节 100% 吻合验证）
反汇编 `DetectMethod::makeMirrorData`（VA `0x4114`）与 `DetectMethod::recoverData`（VA `0x3E88`）中的循环结构（`ldmda r5, {r1, r2, r4}` 步长 `0xC` 遍历 3 字三元组 `(category, offset, size)`）并读取静态表地址 `0x4824`（经 PIC 偏移 `0x12340 + 0xFFFF24E4` 计算），得到**精确的 2 个保护三元组**：

| 区段 | 三元组 `(category, offset, size)` | 对应文件与区间 | 存放于 `Preg.bin` 的位置 | 真机实测逐字节比对 |
|---|---|---|---|---|
| 区段 0 | `(0x0, 0x1200, 0x100)` | `Hreg.bin[0x1200 : 0x1300]`（256 字节） | `Preg.bin[0x10 : 0x110]` | **256 / 256 字节 100% 相等** |
| 区段 1 | `(0x6, 0x1F00, 0x10)` | `Asys.bin[0x1F00 : 0x1F10]`（16 字节，实测内容 `10 ff ff ff ff ff ff ff ff ff ff ff ff ff ff`） | `Preg.bin[0x110 : 0x120]` | **16 / 16 字节 100% 相等** |

- `Preg.bin` 总长 1,040 字节 = **16 字节头（含第 0 字节保护标志 `0x01`）+ 1,024（`0x400`）字节镜像数据区**（其中前 272 字节有效存放上述 2 个保护段，与 `compareMirrorData`/`makeMirrorData` 每次按段累加缓冲偏移 `r7`/`r8` 的逻辑一致）。
- **语言组参数 `LANG_GROUP`（`Hreg.bin` 偏移 `0x1202`）与全部 5 个语言组掩码（`0x1204`–`0x1217`）100% 位于区段 0 内部。**

### 3. 防篡改检测、自动触发点与恢复覆盖机制（反汇编实锤）
1. **比对函数 `DetectMethod::compareMirrorData`（VA `0x3F64`）**：
   - 用 `backupFileRead(Preg.bin, offset=0x10, size=0x400)` 读入 `Preg` 镜像数据；
   - 按上述 2 个三元组，通过 `FileAccesser` 虚表 `+0x14`（`read`）读取参数当前数据，逐段调用 **`memcmp`** 与 `Preg` 基准比对；
   - 任一区段不一致即返回 **`mvn r0, #0x4f` = `-80`（`0xFFFFFFB0`）**，表示检测到篡改（falsification）。
2. **检测入口 `detectFalsification`（VA `0x4078`）与保护处理入口 `protectionProcess`（VA `0x3F38`）**：
   - 二者第一步都调 `getProtectionState()`；若保护未开启（标志为 0）则直接返回不做任何事；
   - **若保护开启（本机即为开启）**：`detectFalsification` 尾部跳转执行 `compareMirrorData`；`protectionProcess` **尾部直接跳转执行 `recoverData`**。
3. **恢复覆盖 `DetectMethod::recoverData`（VA `0x3E88`）**：
   - 从 `Preg.bin` 偏移 `0x10` 读出 1,024 字节基准数据，按上述 2 个三元组依次调用 **`BasicMethod::write(this, category, offset, size, data_buf)`**（`0x3EF4` 处 `bl 0x1680`）——**把 `Preg.bin` 里保存的出厂基准值强行写回参数存储区（覆盖掉任何外部或 API 改动）**。`r7` 源缓冲指针每轮按段大小 `r4` 累加（`0x3EFC: add r7, r7, r4`），与镜像布局完全自洽。
4. **`Preg.bin` 基准只在 `protectionOn` 生成一次，日常 `Bkup_write` 绝不更新它**：
   - 全库直接调用扫描证实：`makeMirrorData`（VA `0x4114`，负责重新读取当前参数并写回 `Preg.bin` 镜像数据区）**在整个库中唯一的调用点是 `0x4240`，位于 `DetectMethod::protectionOn`（`0x41E0`–`0x4257`）内部**；
   - `protectionOn` 的执行流程为：检查当前未处于保护状态 → 对全部 9 个类别执行 `BasicMethod::flush` 落盘 → 调用 `makeMirrorData` 生成新 `Preg` 基准 → 尾跳 `setProtectionFlgb(1)` 写入保护标志 `1`；
   - `protectionOff`（VA `0x40F0`）只把保护标志写为 `0`，不重写基准；普通的 `Bkup_write` / `Bkup_pwrite` / `CommonMethod::write` / `FileAccesserMeasures2BattOff::write` / `Bkup_flush` 链路中**均无任何更新 `Preg.bin` 镜像数据或保护标志的调用**。索尼的 `protectionOn`/`protectionOff` 属于受 HASP 权限体系保护的售后级操作（本机 `factory/.hasp` 文件存在，未授权调用会被权限机制拒绝）。
5. **后台线程自动触发点（`libAppBackupApi.so` 精确调用点扫描）**：
   - 在正常相机 Linux 系统运行期间（`stgsrv` / 备份工作线程活动），防篡改检测与恢复**无需外部程序手动调用，由索尼自己的后台线程自动执行**：
     - `BackupWorker::handleTimeout`（后台超时定时器处理）在 VA **`0x124C`** 自动调用 `DetectMethod::detectFalsification`（触发 `compareMirrorData` 比对）；
     - `BackupWorker::handleMessage`（处理备份消息）在 VA **`0x1178`** 调用 `DetectMethod::protectionProcess`（保护开启时触发 `recoverData` 恢复覆盖）；
     - `BackupWatcher::executeEvent`（处理备份事件）在 VA **`0x1698`** 同样调用 `DetectMethod::protectionProcess`。
   - 导出 API 中也提供 `Bkup_detectFalsification`（VA `0xE4C`）与 `Bkup_recoverFalsification`（VA `0xF08`，直接调用 `DetectMethod::recoverData`）供系统显式调用。

### 4. 路线 2 的最终科学结论
基于以上反汇编与真机文件双重铁证，我们可以对“日版 NEX-5 能否通过改 EEPROM/官方 Bkup API 解锁多语言”给出**确定性的最终回答**：

1. **手动改文件不可行**：直接改 `Hreg.bin` 的 `LANG_GROUP`（`0x1202`）或组掩码（`0x1204` 等），不仅破坏 `.bin`/`.bak` 镜像一致性、绕过影子内存导致被覆盖，而且改的是 `Preg.bin` 区段 0 明确保护的字节，必然被 `compareMirrorData` 判为篡改（`-80`）并遭 `recoverData` 自动恢复或触发保护。
2. **绕开保护锁硬写也不安全**：语言区段处于已开启的 `Preg` 保护之下，硬改会触发后台自动恢复覆盖与保护锁风险。
3. **即使调用索尼官方 `Bkup_write` API 修改 `LANG_GROUP` 或组掩码，同样会被后台自动还原**：因为 `Bkup_write` + `Bkup_flush` 只更新参数文件（`Hreg.bin` 等）和它的 `.bak` 副本，**不会重新生成 `Preg.bin` 中的保护基准**；在保护标志为 `1` 的本机上，写入生效后，索尼自己的后台 `BackupWorker`/`BackupWatcher` 线程会在下一次超时定时器（`detectFalsification`）或备份消息/事件（`protectionProcess`）处理时检测到 `Hreg[0x1200:0x1300]` 与 `Preg` 基准不符，随即通过 `recoverData` **把 `LANG_GROUP` 等保护字节恢复回出厂值（日版组 `1`）**。除非拥有索尼售后 HASP 密码先执行 `protectionOff`、修改后再 `protectionOn` 重设基准——而这属于厂商售后授权范畴，不具备普通用户可操作性，也不应强闯。
4. **由此反证：`v5.06`（12 字节最小固件解锁）是这台机器最优、最安全、唯一稳定的方案**：
   - 它**完全不修改 `Preg` 保护段内的任何 EEPROM 字节**，`Hreg[0x1200:0x1300]` 与 `Preg.bin` 基准永远保持 100% 一致，因此**后台防篡改自检永远通过、永不触发恢复覆盖**；
   - 它只让程序里的 `is_lang_in_group` / `count_lang_in_group` 返回全语言掩码，从而把**官方原生的语言选择菜单**显示出来；
   - 用户每次切换语言时，修改的是 **`LANGUAGE`（当前语言编号）这一普通用户设置参数**（不在 `Preg` 保护区段内），且保存动作完全由**索尼官方菜单流程**经官方库与影子内存完成——这正是真机实测切换自如、断电记忆、字库自动匹配、中文清晰无方框且长期稳定的根本原因。

> 研究 2 至此完成了从“怀疑 EEPROM 加密”到“破解 `Preg` 防篡改基准与自动恢复闭环”的完整科学探索。它虽未导向“改 EEPROM”的替代刷法，但以确凿的代码与数据证据证明了现有最小固件补丁方案的正确性，也为所有后来者留下了完整的避坑地图。

### 5. 关于机内只读 ELF（`bk_probe_readonly.elf`）的重要安全勘误
- 后续深入反汇编 `Bkup_init` 发现：它除实例化 `CommonMethod`/`FileAccesser`/`ShadowAccesser` 外，还会**创建并初始化后台消息工作线程（`BackupWorker`，内部使用 `/dev/ipcm` 进程间通信）**，且影子内存子系统包含通过 `/dev/mem` 映射共享物理内存的路径（`ShadowAccesser::createSharedArea`）。
- **实测教训**：在索尼精简的**升级模式（Updater）**下运行调用 `Bkup_init` 的 ELF，会因缺少正常拍摄系统的后台消息/守护环境而导致升级 shell 通道断开、相机 USB SCSI 停止响应，必须断电（拔电池）重启才能恢复（闪存固件与用户语言设置不受影响）。
- 因此，`research/bkup-readonly/bk_probe_readonly.elf` **已被明确标记为“禁止在升级模式（Updater）下运行，仅作离线 ELF 构建技术研究留档”**。本研究后续也未再对相机做任何写入，路线 2 的全部核心结论均通过安全的只读文件拉取与离线反汇编交叉验证完成。
