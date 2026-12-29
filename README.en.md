# Sony NEX-5 (Japanese Model) — Native Simplified Chinese & English Firmware Patch

> Chinese main documentation (much more detailed): [README.md](README.md) · Downloads: [Release v1.0.0](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/tag/v1.0.0)

## What is this?
This project provides offline-verified firmware patches and tools to permanently switch the menu language of the **Japanese domestic model Sony NEX-5 (1st generation, 2010, non-touchscreen APS-C mirrorless camera)** from Japanese to **Simplified Chinese (with proper GB18030 font mapping)** or **English**, plus an official-content Japanese recovery package.

Verified on real hardware: factory `3.01` (`Ver.03`) -> English `5.01` -> Simplified Chinese `5.03` -> **Multi-language `v5.06`**. All three goals verified by the owner on LCD:
- **Multi-language `v5.06` (new, recommended)**: unlocks Sony native `Language` menu so you can switch freely between 简体中文 / English / 日本語 etc. inside the camera menu (no PC needed after flashing). Keeps official language tables and per-language font auto-selection intact; only 12 bytes changed in `main` to feed an all-enabled language mask `0x01FFFFFF` to `is_lang_in_group` / `count_lang_in_group`. Verified: Chinese crisp without tofu boxes, English also switches and displays properly. (First boot may be Japanese because the stored `LANGUAGE` param was JP: `MENU -> セットアップ -> 言語 -> 简体中文`.)
- **Fixed ZH `5.03` / Fixed EN `5.01`**: lock UI permanently to one language (survives power loss and factory `Reset`).

Build the multi-language firmware offline: `python scripts/build_firmware.py --mode multilang --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe` (byte-identical to Release).

## Compatibility — Read Before Flashing!
- **Designed for and tested on: Japanese domestic `NEX-5` (1st gen, non-touch)**, USB `Product code 0032820400`, FDAT `model=0x10300205`.
- Relation to `NEX-5C`: Mainland China retail model is `NEX-5C` (same platform and official updater `NEX-5V5_Update1112a.exe`; `C` officially means no Eye-Fi card support). The mainland `NEX-5C` **already ships with Simplified Chinese**, so it does not need the Chinese patch.
- **DO NOT FLASH onto NEX-5N, NEX-5R, NEX-5T, NEX-6, NEX-3, NEX-3N, NEX-7, A5000/A6000, or any other model.** Doing so may brick the camera.

## Downloads (Release v1.0.0)

| File | Purpose | Version | SHA256 |
|---|---|---|---|
| [NEX-5_AllLang_MultiLanguage_v5.06_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_AllLang_MultiLanguage_v5.06_patched.dat) | **Multi-language selectable build (recommended for most users: native Language menu with ZH / EN / JP etc.)** | 5.06 | `6b204471f189317f2e0a10ad00898cda587f5401745cfa22a83e7293ec265604` |
| [NEX-5_zh-CN-native_v5.03_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_zh-CN-native_v5.03_patched.dat) | Fixed Simplified Chinese + GB18030 font patch (locked to ZH) | 5.03 | `20e7655a303921a37f473680ce90832301ee19d84eb0c2a8009dee761d084913` |
| [NEX-5_J1-to-EN_v5.01_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_J1-to-EN_v5.01_patched.dat) | Classic permanent English patch (Someone1.00 equivalent logic) | 5.01 | `d269c7ff83bd8e4b6793f8e9afe92a0e42c4d2fcedff432c5865f9b80f62fcf4` |
| [NEX-5_EN_v5.09_rollback_patched.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_EN_v5.09_rollback_patched.dat) | English patch with higher version `5.09` (to overwrite ZH `5.03`) | 5.09 | `29c59e6073b2227d66f47464cbfd09440b6b721a52cb7b4ae28266de19597f3f` |
| [NEX-5_JP-recovery_official_content_v5.32.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_JP-recovery_official_content_v5.32.dat) | 100% official original program bytes, version raised to `5.32` to overwrite lower versions | 5.32 | `4d0f8cc3913a960b437814d666e2b56492a400187b0f1d47968952f117bc845a` |
| [NEX-5_official_original_v5.00.dat](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5_official_original_v5.00.dat) | Unmodified official `5.00` (archive only; blocked by anti-downgrade on upgraded cameras) | 5.00 | `409355e5afac691d0ad835a109e6ee353ead4ef8af792fc221ade336e16e5360` |
| [NEX-5V5_Update1112a_Sony_official_updater.exe](https://github.com/terrytuqiang/sony-nex5-jp-to-zh-en/releases/download/v1.0.0/NEX-5V5_Update1112a_Sony_official_updater.exe) | Official Sony updater EXE (input for offline reproducer only; **cannot flash patched .dat**) | 5.00 | `f92857e0379b907a9abfa9613b33e8ca6e77ab65bbee666812cd7c75bb5a9d3a` |


> Note on safety & design: This project does NOT overwrite raw EEPROM parameter files. On 2010 NEX-5, EEPROM backup is protected by service-password locks (HASP), shadow-RAM flushing, mirror files and an anti-tamper protection class (`DetectMethod`). Instead, minimal firmware patches unlock Sony native menus while all language switching/saving goes through Sony official UI & settings flow. See [docs/官方Bkup机制与EEPROM安全研究.md](docs/) (research notes in Chinese).

## Critical Rules
1. **Battery must be FULL (charged in an external charger)**. NEX-5 **does NOT charge via USB**. Sony hardware `checkGuard` blocks flashing with `Low battery` before writing anything.
2. **USB Connection mode = `Mass Storage`**, not MTP. Insert an SD card into the camera (native Windows MSC mode enumerates via drive letters).
3. **Anti-downgrade is one-way**: you can only flash a version strictly higher than the current version (`0x142 Invalid version` otherwise). Version ladder: `5.03 ZH -> 5.09 EN -> 5.32 JP recovery`.
4. To switch back from a higher branch (e.g., from `5.32` JP back to Chinese), build the same Chinese patch with a higher minor version using `--version-minor` (see below). No disassembly or exploit needed.
5. Never disconnect USB or remove battery during flashing (~3 minutes, then the camera reboots by itself).

## Method 1: Pure-stdlib offline builder (`scripts/build_firmware.py`)
Requires only Python 3.8+ standard library (no third-party packages, runs no external exe). Verifies official SHA256 baselines, proves cryptographic roundtrip equality with Sony ciphertext, verifies all 80 `.sum` CRC32/size entries, and asserts byte-identical reproduction of release files.

```bash
# Build all 5 standard variants (byte-identical to Release assets):
python scripts/build_firmware.py --mode all --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware

# Bypass anti-downgrade when switching branches: build a ZH image with minor version 33 (5.33 > 5.32):
python scripts/build_firmware.py --mode zh --version-minor 33 --official-exe NEX-5V5_Update1112a_Sony_official_updater.exe --out-dir ./out_firmware
```

## Method 2: Safe flashing helper (`scripts/flash_firmware.py`) or Windows one-click `.bat`
Uses [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) official `firmwareUpdateCommandInternal` (hardware `checkGuard` always runs before any write), avoiding `comtypes` MTP import errors and mixed-driver enumeration issues.

```bash
# 1. Get Sony-PMCA-RE and Python deps:
git clone https://github.com/ma1co/Sony-PMCA-RE.git Sony-PMCA-RE
python -m pip install pyusb pywin32 pyyaml pycryptodomex asn1crypto axmlparserpy certifi pycparser tlslite-ng

# 2. Dry-run hardware pre-check only (writes NOTHING):
python scripts/flash_firmware.py NEX-5_zh-CN-native_v5.03_patched.dat --guard-only

# 3. Real flash (asks for YES):
python scripts/flash_firmware.py NEX-5_zh-CN-native_v5.03_patched.dat --pmca-dir ./Sony-PMCA-RE
```

Windows driver notes:
- With default Windows `USBSTOR` driver (and an SD card inserted so a drive letter exists), `flash_firmware.py --driver native` works **without Zadig** via native SCSI pass-through (`Windows-MSC`).
- If `PID_048E` is bound to WinUSB via Zadig (`drivers/zadig-2.9.exe`, select `NEX-5` with `VID_054C`/`PID_048E` only!), use `--driver auto` (libusb for initial check/switchMode, native Windows-MSC for updater write). Place official `libusb-1.0.dll` in `drivers/` (or pass `--libusb-dll <path>`) so pyusb finds it.
- Using official `pmca-console.py firmware -f file.dat -d libusb` directly: after `switchMode()`, if you get `Operation timed out. Please run this command again...`, that is normal on Windows — the camera is now in updater mode bound to native `USBSTOR`. Simply run again immediately with `-d native` (`python pmca-console.py firmware -f file.dat -d native`) to complete the write. If `-d native` fails on `comtypes` import, run `pip install "comtypes==1.1.14"` or use our `flash_firmware.py`.

To restore SD card drive letters in Windows after Zadig: Device Manager -> find `NEX-5` (`USB\VID_054C&PID_048E`) -> Uninstall device (check delete driver) -> unplug & replug USB.

## How the patches work (technical summary)
- In `main` (ARM926EJ-S ELF, 16,024,292 bytes): file offset `0x00DCB198` holds 25 pointers to language string tables (UTF-16LE): `[0]=EN 0xDA3A18`, `[1]=JP 0xDA5D98`, `[8]=ZH-CN 0xDB5618`, etc.
- English patch redirects slots `[1..9]` to `0xDA3A18` (Someone1.00 method). Chinese patch redirects all 25 slots to `0x00DB5618` **and** patches the font loader (`VA 0x20FF54`, file offset `0x207F58`) instruction `movs r4, r0` (`0xE1B04000`) to `movs r4, #3` (`0xE3B04003`), forcing `case 3` = embedded GB18030 font `NewSansMTGB18030` (16,425 glyphs) instead of the Japanese font `NewHeiStickJ0208S` (3,591 glyphs, which lacks 376 of the 1,016 codepoints in the ZH table).
- Repackaging updates `main` CRC32 in `0801_appli_sum/appli.sum`, rebuilds FDAT header CRC32, encrypts with `CXD4115_ilc` SHA1 stream cipher, and updates outer DEND CRC32 — without changing tar entry offsets or permissions (`0755`).

## License & Credits
Original scripts and documentation are MIT licensed. Sony firmware, fonts, and binaries remain copyrighted by **Sony Corporation**, shared solely for personal repair/localization/research. Zadig is © Akeo Consulting.
Huge thanks to **Someone1.00** (jap2eng patcher), **ma1co** and Sony-PMCA-RE / `fwtool` contributors, **nex-hack** community, and **Zadig / Akeo Consulting**.
