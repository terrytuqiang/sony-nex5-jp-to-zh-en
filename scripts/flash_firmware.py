#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Safe firmware flash helper for Japanese Sony NEX-5 (patched ZH / EN firmware).

Uses ma1co official Sony-PMCA-RE Python API (SonyUpdaterCamera, firmwareUpdateCommandInternal).
Safety properties:
  - Never runs third-party patcher .exe files; only calls official open-source pmca Python functions.
  - Always executes camera hardware checkGuard BEFORE any flash write (built into pmca official flow).
  - Avoids importing pmca MTP driver (`wpd.py` -> `comtypes`), which can fail on newer comtypes versions.
  - Avoids mixing native Windows-MSC and libusb in the same open list (libusb cannot open USBSTOR devices
    on Windows and throws NotImplementedError, which can abort whole-list enumeration).
  - Optional SHA256 pin check so you can never accidentally flash a wrong file.

Requirements:
  1. Python 3.8+
  2. A local clone of https://github.com/ma1co/Sony-PMCA-RE
     Pass it via --pmca-dir <path> or set environment variable PMCAROOT=<path>.
     Its Python dependencies must be importable (pyusb, pywin32, pyyaml, pycryptodomex, ecdsa, tlslite-ng, ...).
     For libusb driver on Windows: install libusb-win32 / WinUSB driver with Zadig and ensure libusb-1.0.dll is available.

Usage:
  # Step 1: Hardware pre-check ONLY (init + checkGuard + getFirmwareVersion, writes NOTHING):
  python flash_firmware.py path/to/NEX-5_zh-CN-native_v5.03_patched.dat --pmca-dir C:/Sony-PMCA-RE --guard-only

  # Step 2: Real flash (asks for typing YES on stdin as well unless --yes given):
  python flash_firmware.py path/to/NEX-5_zh-CN-native_v5.03_patched.dat --pmca-dir C:/Sony-PMCA-RE
"""
import argparse
import hashlib
import io
import os
import sys
import time


def locate_pmca(pmca_arg):
    cands = []
    if pmca_arg: cands.append(pmca_arg)
    env = os.environ.get("PMCAROOT")
    if env: cands.append(env)
    here = os.path.dirname(os.path.abspath(__file__))
    cwd = os.getcwd()
    for base in (cwd, here, os.path.dirname(here)):
        cands.append(os.path.join(base, "Sony-PMCA-RE"))
        cands.append(os.path.join(base, "repos", "Sony-PMCA-RE-git"))
    for c in cands:
        if os.path.isfile(os.path.join(c, "pmca-console.py")):
            return os.path.abspath(c)
    raise SystemExit(
        "Cannot find Sony-PMCA-RE checkout. Please clone https://github.com/ma1co/Sony-PMCA-RE "
        "and pass --pmca-dir <path> (or set env PMCAROOT)."
    )


def main():
    ap = argparse.ArgumentParser(description="Safe NEX-5 firmware flasher via official pmca API.")
    ap.add_argument("dat", help="Path to .dat firmware file")
    ap.add_argument("--pmca-dir", default=None, help="Path to cloned Sony-PMCA-RE repository root")
    ap.add_argument("--sha256", default=None, help="Optional expected SHA256 of the .dat file to verify before use")
    ap.add_argument("--driver", default="auto", choices=["auto", "native", "libusb"],
                    help="USB backend: auto (libusb for WinUSB-bound mass storage, native Windows-MSC for updater mode); native (Windows-MSC only); libusb (libusb only)")
    ap.add_argument("--guard-only", action="store_true", help="ONLY run init + checkGuard + getFirmwareVersion. NEVER writes firmware.")
    ap.add_argument("--yes", action="store_true", help="Skip interactive YES confirmation prompt")
    ap.add_argument("--libusb-dll", default=None, help="Path to libusb-1.0.dll (or set env LIBUSB_DLL, or place libusb-1.0.dll in repo drivers/ folder)")
    args = ap.parse_args()

    # Optional explicit libusb-1.0.dll resolution (helps Windows users avoid copying DLLs into System32):
    dll_cands = []
    if args.libusb_dll: dll_cands.append(args.libusb_dll)
    if os.environ.get("LIBUSB_DLL"): dll_cands.append(os.environ["LIBUSB_DLL"])
    here_dir = os.path.dirname(os.path.abspath(__file__))
    dll_cands.append(os.path.join(here_dir, "libusb-1.0.dll"))
    dll_cands.append(os.path.join(os.path.dirname(here_dir), "drivers", "libusb-1.0.dll"))
    dll_cands.append(os.path.join(os.getcwd(), "libusb-1.0.dll"))
    dll_path = next((os.path.abspath(d) for d in dll_cands if d and os.path.isfile(d)), None)
    if dll_path:
        import ctypes, ctypes.util
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(os.path.dirname(dll_path))
        ctypes.CDLL(dll_path)
        _orig_find_lib = ctypes.util.find_library
        def _patched_find_lib(name):
            if name and ("usb-1.0" in name or "libusb-1.0" in name):
                return dll_path
            return _orig_find_lib(name)
        ctypes.util.find_library = _patched_find_lib
        print("Using libusb DLL:", dll_path)

    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    if not os.path.isfile(args.dat):
        raise SystemExit("File not found: " + args.dat)
    b_all = open(args.dat, "rb").read()
    h = hashlib.sha256(b_all).hexdigest()
    print("File SHA256 =", h)
    if args.sha256 and h.lower() != args.sha256.lower():
        raise SystemExit("SHA256 mismatch! Refusing to touch camera.")

    pmca_root = locate_pmca(args.pmca_dir)
    sys.path.insert(0, pmca_root)
    os.chdir(pmca_root)  # pmca expects cwd or scriptRoot for config/fdat lookups

    from pmca import firmware
    from pmca.commands.usb import UsbDriverList, getDevice, listDevices, firmwareUpdateCommandInternal
    from pmca.usb.driver.windows.msc import MscContext as WinMscContext
    from pmca.usb.driver.generic.libusb import MscContext as LibMscContext
    from pmca.usb.sony import SonyUpdaterCamera, SonyUpdaterDevice, SonyExtCmdDevice
    from pmca.io import ProgressFile

    print("Loaded pmca from:", pmca_root)
    f = open(args.dat, "rb")
    offset, size = firmware.readDat(f)
    print("FDAT segment offset=%d size=%d parsed OK" % (offset, size))

    def do_guard_and_initial_switch(ctx):
        with ctx as drv_list:
            device = getDevice(drv_list)
            if not device:
                return False, False
            print("Found device:", type(device).__name__)
            dev = SonyUpdaterCamera(device)
            try:
                print("Initializing update session (init) & hardware checkGuard...")
                dev.init()
                f.seek(offset)
                dev.checkGuard(f, size)
                vs = dev.getFirmwareVersion()
                print("checkGuard PASSED! Version transition: current %s -> target %s" % vs)
            except Exception as e:
                msg = str(e)
                if "Low battery" in msg:
                    raise SystemExit("\n[ABORT] Camera reports Low battery (电量不足). No flash written. Please charge NP-FW50 battery to FULL using an external charger (NEX-5 does NOT charge via USB) and retry.")
                raise
            if args.guard_only:
                print("[GUARD ONLY] Pre-check succeeded; NOTHING was written to flash.")
                return True, True
            if not args.yes:
                ans = input("Type YES to start real firmware writing NOW (ensure battery FULL): ").strip()
                if ans != "YES":
                    print("Cancelled before switchMode/writeFirmware. Nothing written.")
                    return True, True
            if isinstance(device, SonyUpdaterDevice):
                print("Already in updater mode. Starting official write...")
                f.seek(offset)
                firmwareUpdateCommandInternal(None, device, f, offset, size, None)
                f.close()
                print("FLASH DONE (official flow returned cleanly).")
                return True, True
            print("Sending switchMode() to enter official updater mode...")
            dev.switchMode()
            return True, False

    # Choose context(s):
    if args.driver == "native":
        ok, done = do_guard_and_initial_switch(UsbDriverList(WinMscContext()))
    elif args.driver == "libusb":
        ok, done = do_guard_and_initial_switch(UsbDriverList(LibMscContext()))
    else:  # auto
        ok, done = do_guard_and_initial_switch(UsbDriverList(WinMscContext()))
        if not ok:
            ok, done = do_guard_and_initial_switch(UsbDriverList(LibMscContext()))

    if done:
        f.close()
        return 0

    # Switch was sent: wait for native USBSTOR-bound updater device (PID 03E2 typically binds native USBSTOR on Windows):
    print("Waiting for updater-mode device via native Windows-MSC (up to 120s)...")
    print("NOTE: If timeout occurs because Windows left PID_03E2 without a usable driver, re-run this script after binding WinUSB (or native USBSTOR) to that interface; official flow is safe to resume in updater mode.")
    upd = None
    deadline = time.time() + 120
    with UsbDriverList(WinMscContext()) as wdrv:
        while time.time() < deadline:
            try:
                devs = list(listDevices(wdrv, True))
                ups = [d for d in devs if isinstance(d, SonyUpdaterDevice)]
                if ups:
                    upd = ups[0]
                    break
            except Exception:
                pass
            time.sleep(1.5)
        if upd is None:
            print("Timeout waiting for updater device in native Windows-MSC. Trying libusb...")
        if upd is not None:
            print("Updater device found! Invoking official firmwareUpdateCommandInternal...")
            firmwareUpdateCommandInternal(None, upd, f, offset, size, None)
            print("FLASH DONE! Camera will finish internally and reboot.")
            f.close()
            return 0

    with UsbDriverList(LibMscContext()) as ldrv:
        for _ in range(30):
            try:
                devs = list(listDevices(ldrv, True))
                ups = [d for d in devs if isinstance(d, SonyUpdaterDevice)]
                if ups: upd = ups[0]; break
            except Exception:
                pass
            time.sleep(1.5)
        if not upd:
            raise SystemExit("Could not find updater device via native or libusb driver. Check PnP driver binding on new USB PID (e.g. 03E2).")
        print("Updater device found via libusb! Writing firmware...")
        firmwareUpdateCommandInternal(None, upd, f, offset, size, None)
        print("FLASH DONE!")
    f.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())