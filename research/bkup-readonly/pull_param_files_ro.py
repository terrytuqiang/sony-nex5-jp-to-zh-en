# -*- coding: utf-8 -*-
import sys, os, io, time, socket, threading, hashlib, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
for _cand in [os.environ.get("NEX5_LANG_COMMON_DIR", ""), r"D:\deepseek-harness\default-workspace\nex5c-deliverables\scripts", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))]:
    if _cand and os.path.isfile(os.path.join(_cand, "nex5_lang_common.py")):
        sys.path.insert(0, _cand)
        break
else:
    raise SystemExit("Cannot find nex5_lang_common.py; set env NEX5_LANG_COMMON_DIR to its directory.")
from nex5_lang_common import setup_pmca_env
usb_cmds, _, _ = setup_pmca_env()
from pmca.commands.usb import UsbDriverList, getDevice, listDevices, firmwareUpdateCommandInternal
from pmca.usb.driver.windows.msc import MscContext as WinMscContext
from pmca.usb.sony import SonyUpdaterCamera, SonyUpdaterDevice
from pmca.platform.backend.usb import UsbPlatformBackend

FDAT_DIR = r"D:\deepseek-harness\default-workspace\nex5c-research\repos\ma1co__Sony-PMCA-RE\updatershell\fdat"
shell_fdat = open(os.path.join(FDAT_DIR, "CXD4115_ilc", "NEX-5.hdr"), "rb").read() + open(os.path.join(FDAT_DIR, "CXD4115_ilc.dat"), "rb").read()
class _ShellDone(Exception): pass

def sh_cmd(s1, cmd, timeout=10):
    tok = "Z%dQ" % int(time.time() * 1000000)
    s1.sendall((cmd + "; echo " + tok).encode() + b"\n")
    buf = b""
    end_t = time.time() + timeout
    while time.time() < end_t:
        s1.settimeout(max(0.2, end_t - time.time()))
        try:
            ch = s1.recv(65536)
            if not ch:
                break
            buf += ch
            t = buf.decode("utf-8", errors="replace")
            lines = [x.strip() for x in t.replace("\r", "").split("\n")]
            if sum(1 for x in lines if x == tok) >= 1:
                time.sleep(0.1)
                break
        except Exception:
            break
    lines = [ln for ln in buf.decode("utf-8", errors="replace").replace("\r", "").split("\n") if ln.strip() != tok]
    txt = "\n".join(lines)
    parts = txt.split("\n")
    if parts and tok in parts[0]:
        parts = parts[1:]
    return "\n".join(parts).strip()

def run_shell_cmds(backend, cmd_list):
    s1, s2 = socket.socketpair(socket.AF_INET, socket.SOCK_STREAM)
    thread_err = []
    def _t():
        try:
            backend.interactiveShell(s2)
        except Exception as e:
            thread_err.append(str(e))
        finally:
            try: s2.close()
            except Exception: pass
    t = threading.Thread(target=_t, daemon=True)
    t.start()
    outputs = []
    try:
        time.sleep(1.0)
        s1.settimeout(0.3)
        try:
            while s1.recv(65536): pass
        except Exception: pass
        for c in cmd_list:
            outputs.append((c, sh_cmd(s1, c, timeout=10)))
        s1.close()  # signal EOF to usb_transfer_socket
    finally:
        try: s1.close()
        except Exception: pass
        t.join(timeout=10)  # WAIT until thread exits completely so no background USB traffic remains!
        if t.is_alive():
            raise RuntimeError("Background shell thread still active after 10s; refusing subsequent USB PULL to prevent sequence collision.")
        time.sleep(0.3)
    return outputs

if "--yes" not in sys.argv:
    _ans = input("Read-only pull: mounts settings partition with -o ro and downloads files to PC. Nothing is written to camera. Type YES to continue: ").strip()
    if _ans != "YES":
        raise SystemExit("Cancelled by user. Nothing done.")
ts = time.strftime("%Y%m%d_%H%M%S")
save_dir = os.path.join(r"D:\deepseek-harness\default-workspace\nex5c-research\multilang_fw", "paramfiles_" + ts)
os.makedirs(save_dir, exist_ok=True)

ls_results = []
def on_shell(device):
    backend = UsbPlatformBackend(device)
    backend.start()
    try:
        # Phase A: shell read-only mount + ls only
        outs = run_shell_cmds(backend, [
            "mkdir -p /mnt1",
            "mount -t vfat -o ro /dev/nflasha2 /mnt1 && echo MNT_OK || echo MNT_FAIL",
            "ls -la /mnt1/backup",
            "ls -la /mnt1/factory",
            "ls -la /mnt1"
        ])
        for c, o in outs:
            print(">>> " + c + "\n" + o + "\n" + "-"*30)
            ls_results.append((c, o))
    finally:
        # Shell already closed; safe to PULL sequentially on main thread now (ONLY regular files!)
        # Parse ls output lines: mode starts with '-' (regular file), last token is filename (no spaces expected in .bin names)
        to_pull = []
        for c, o in ls_results:
            dir_name = "/mnt1/backup" if "backup" in c else ("/mnt1/factory" if "factory" in c else None)
            if not dir_name: continue
            for ln in o.replace("\r", "").splitlines():
                ln = ln.strip()
                if not ln.startswith("-"): continue  # regular files only, never directories!
                parts = ln.split()
                if len(parts) < 6: continue
                try:
                    fsz = int(parts[4]) if parts[4].isdigit() else 0
                except Exception:
                    fsz = 0
                fn = parts[-1]
                if fn and "/" not in fn and not fn.startswith(".") and (fn.lower().endswith(".bin") or fn.lower().endswith(".bak")) and 0 < fsz <= 2000000:
                    to_pull.append((dir_name + "/" + fn, fsz, fn))
        # deduplicate remote paths
        seen = set()
        uniq_pull = []
        for rpath, fsz, fn in to_pull:
            if rpath not in seen:
                seen.add(rpath)
                uniq_pull.append((rpath, fsz, fn))
        try:
            print("Files to PULL (regular only):", [(p, s) for p, s, _ in uniq_pull])
            for rpath, fsz, fn in uniq_pull:
                local_p = os.path.join(save_dir, rpath.replace("/", "_"))
                try:
                    with open(local_p, "wb") as f:
                        backend.readFile(rpath, f)
                    rsz = os.path.getsize(local_p)
                    print("  [PULL OK] %s -> %d bytes (expected %d) saved %s" % (rpath, rsz, fsz, local_p))
                except Exception as e:
                    print("  [PULL ERR] %s: %s" % (rpath, e))
            outs2 = run_shell_cmds(backend, ["umount /mnt1 && echo UMOUNT_OK || echo UMOUNT_FAIL"])
            for c, o in outs2: print(">>> " + c + " -> " + o.replace("\n", " ")[:120])
        except Exception as e:
            print("PULL/umount phase note (aborting safely without any flash write):", type(e).__name__, e)
        try:
            backend.stop()
            print("EXIT sent cleanly.")
        except Exception as e:
            print("EXIT note:", e)
    raise _ShellDone("Read-only pull finished; never flash/commit")

# Connect
drv = UsbDriverList(WinMscContext())
drv.__enter__()
dev = getDevice(drv)
if not dev:
    drv.__exit__(None, None, None)
    raise SystemExit("No Sony device on USB")

try:
    if not isinstance(dev, SonyUpdaterDevice):
        print("Switching to updater mode (no flash write)...")
        up = SonyUpdaterCamera(dev)
        up.init()
        f_guard = io.BytesIO(shell_fdat)
        up.checkGuard(f_guard, len(shell_fdat))
        print("checkGuard on 9KB shell FDAT passed (hardware handshake only, no firmware written).")
        up.switchMode()
        drv.__exit__(None, None, None)
        time.sleep(3)
        upd = None
        t_end = time.time() + 90
        while time.time() < t_end and upd is None:
            drv2 = UsbDriverList(WinMscContext())
            drv2.__enter__()
            ds = [d for d in list(listDevices(drv2, True)) if isinstance(d, SonyUpdaterDevice)]
            if ds:
                upd = ds[0]
                drv = drv2
                break
            drv2.__exit__(None, None, None)
            time.sleep(1.5)
        dev = upd
    assert isinstance(dev, SonyUpdaterDevice), "Updater device not found"
    try:
        firmwareUpdateCommandInternal(None, dev, io.BytesIO(shell_fdat), 0, len(shell_fdat), on_shell)
    except _ShellDone as e:
        print("Session finished cleanly:", e)
finally:
    try: drv.__exit__(None, None, None)
    except Exception: pass

# Analyze pulled files on PC:
print("\n================ Pulled files summary & offset probe ================")
for fn in sorted(os.listdir(save_dir)):
    p = os.path.join(save_dir, fn)
    b = open(p, "rb").read()
    print("%s: size=%d sha256=%s first16=%s" % (fn, len(b), hashlib.sha256(b).hexdigest()[:16], b[:16].hex(" ")))

# Probe LANG_GROUP (0x00120200) & group1 mask (0x00120400) at candidate offsets:
# getOffset(0x00120200) = 0x1202 (size 1), getOffset(0x00120400) = 0x1204 (size 4) -> adjacent offsets 0x1202 and 0x1204 (gap 2 bytes)!
# So check for byte[0x1202] == 1 (LANG_GROUP) and uint32 at [0x1204] plausible mask (e.g. popcount 1..20)!
for fn in sorted(os.listdir(save_dir)):
    b = open(os.path.join(save_dir, fn), "rb").read()
    for base_off in (0x1200, 0x1202, 0x1204):
        if base_off + 8 <= len(b):
            seg = b[base_off:base_off+12]
            print("  %-28s @0x%04X: %s | byte@+2=0x%02X u32@+4=0x%08X" % (fn, base_off, seg.hex(" "), b[base_off+2], struct.unpack_from("<I", b, base_off+4)[0]))
