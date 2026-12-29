#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sony NEX-5 (Japanese model / JP market first-gen NEX-5, sister model of CN NEX-5C)
Offline Firmware Patch Reproducer - Pure Python 3 Standard Library (no third-party deps, no external exe run).

Supported output variants (all derived from Sony official V5 NEX-5V5_Update1112a.exe):
  - zh       : Native Simplified Chinese fixed-table + GB18030 font firmware (internal version 5.03)
  - en       : Proven English fixed-table patch, equivalent to Someone1.00 (internal version 5.01)
  - en509    : English fixed-table rollback build with higher version field 5.09 (to overwrite 5.03 ZH)
  - recovery : 100% official original program/data bytes, only version field raised to 5.32 to overwrite anything
  - official : Unmodified official 5.00 .dat (for archival; note downgrade guard blocks flashing below current ver)

Key technical facts verified on real hardware:
  1. main ELF (ARM926EJ-S) file offset 0x00DCB198 holds 25 pointers to language string tables.
     [0]=English(0xDA3A18), [1]=Japanese(0xDA5D98), [8]=Simplified Chinese(0xDB5618), ...
  2. Firmware embeds 4 OpenType fonts. Font loader switch function is at VA 0x20FF54 (file offset 0x207F54):
       case 0 -> NewHeiStickJ0208S (Japanese, 3,591 glyphs; lacks 376 of 1,016 chars used by ZH table -> tofu!)
       case 1 -> Utah MT (Latin/Cyrillic)
       case 2 -> SansMTK1001S (Korean)
       case 3 -> NewSansMTGB18030 (GB18030 Chinese, 16,425 glyphs; covers all ZH menu glyphs)
     Instruction at VA 0x20FF58 (file offset 0x207F58) is `movs r4, r0` (0xE1B04000).
     Changing it in place to `movs r4, #3` (0xE3B04003) forces case 3 (GB18030 Chinese font) regardless of r0.
  3. All UI strings in language tables are UTF-16LE. Forcing ZH string table + GB18030 font produces clean Chinese.
  4. Why not just `testcmd stgsrv setval`? Tested on real NEX-5: stgsrv setval writes RAM shadow only, lost on battery
     removal, and font library does not reload on parameter change. Patching main makes it permanent (even after Reset).

Usage:
  python build_firmware.py --mode all --official-exe NEX-5V5_Update1112a.exe --out-dir ./out
  python build_firmware.py --mode zh  --official-dat firmware.dat --out-dir ./out
"""
import argparse
import hashlib
import io
import os
import struct
import tarfile
import zipfile
import zlib

# Official Sony NEX-5V5_Update1112a (Ver.05) reference SHA256 digests:
OFFICIAL_EXE_SHA256 = "f92857e0379b907a9abfa9613b33e8ca6e77ab65bbee666812cd7c75bb5a9d3a"
OFFICIAL_DAT_SHA256 = "409355e5afac691d0ad835a109e6ee353ead4ef8af792fc221ade336e16e5360"
OFFICIAL_TAR_SHA256 = "636c528031d3d15ce006e106cfe7b7f6587f1144775f7bc7f3c0736cd8c46984"
OFFICIAL_FDAT_SHA256 = "a9b068528db70a3db3af373da16d5b6917aa626714b5a3ca645c61792bd5f0e5"
OFFICIAL_MAIN_SHA256 = "8bf19c42261e4cd8a06a367ff752da4a6e106218eb8d556cb92a14bab5c26e96"

# Sony CXD4115_ilc FDAT stream cipher key (SHA1-based keystream, from open-source fwtool.py):
KEY = bytes.fromhex("8de5a856d2ee76e06c45dd9f5712c63a0adb05c1af808fc3977b2187752269de83cca6c612f0dc49")
FDAT_HDR_SIZE = 512
MASTER_LANG_TABLE_OFF = 0x00DCB198
FONT_SELECTOR_INSTR_OFF = 0x207F58   # VA 0x20FF58 in .text (delta VA - file offset = 0x8000)
# Multi-language unlock patch locations in main (.text segment, VA = file offset + 0x8000):
#   is_lang_in_group   (VA 0x10D258): call site of Bkup_read at VA 0x10D2C0 (file 0x1052C0)
#   count_lang_in_grp  (VA 0x10D508): call site of Bkup_read at VA 0x10D56C (file 0x10556C)
#   shared literal pool word at VA 0x10D748 (file 0x105748), originally Backup ID 0x00120400 (LANG_GROUP=1 mask).
ML_LIT_POOL_OFF = 0x00105748
ML_PATCH_SITE1_OFF = 0x001052C0
ML_PATCH_SITE2_OFF = 0x0010556C
EN_LANG_PTR = 0x00DA3A18
ZH_LANG_PTR = 0x00DB5618
DAT_MAGIC = b"\x89UFU\r\n\x1a\n"


def sha256_hex(b):
    return hashlib.sha256(b).hexdigest()


def crc32_u32(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def _xor_bytes(a, b):
    return (int.from_bytes(a, "little") ^ int.from_bytes(b, "little")).to_bytes(len(a), "little")


def _keystream_bytes(n, state):
    digest = state[0]
    out = bytearray()
    while len(out) < n:
        digest = hashlib.sha1(digest + KEY[20:40]).digest()
        out.extend(digest)
    state[0] = digest
    return bytes(out[:n])


def decrypt_fdat(enc):
    if len(enc) % 1000 != 0:
        raise ValueError("Encrypted FDAT length is not a multiple of 1000: %d" % len(enc))
    out = bytearray()
    state = [KEY[:20]]
    for p in range(0, len(enc), 1000):
        blk = _xor_bytes(enc[p:p + 1000], _keystream_bytes(1000, state))
        csum, szflag = struct.unpack_from("<HH", blk, 0)
        sz = szflag & 0x7FFF
        calc = sum(struct.unpack("<499H", blk[2:1000])) & 0xFFFF
        if csum != calc:
            raise ValueError("FDAT block %d checksum mismatch: %04x != %04x" % (p // 1000, csum, calc))
        is_last = (p + 1000 >= len(enc))
        if bool(szflag & 0x8000) != is_last:
            raise ValueError("FDAT block %d end-flag mismatch" % (p // 1000))
        out.extend(blk[4:4 + sz])
    return bytes(out)


def encrypt_fdat(plain):
    out = bytearray()
    state = [KEY[:20]]
    nblocks = (len(plain) + 995) // 996
    for b in range(nblocks):
        chunk = plain[b * 996:(b + 1) * 996]
        szflag = len(chunk) | (0x8000 if b == nblocks - 1 else 0)
        body = struct.pack("<H", szflag) + chunk + b"\xff" * (996 - len(chunk))
        csum = sum(struct.unpack("<499H", body)) & 0xFFFF
        blk = struct.pack("<H", csum) + body
        out.extend(_xor_bytes(blk, _keystream_bytes(1000, state)))
    return bytes(out)


def parse_outer_dat(d):
    if d[:8] != DAT_MAGIC:
        raise ValueError("Not a valid Sony .dat container (bad magic)")
    pos = 8
    chunks = []
    while True:
        if pos + 8 > len(d):
            raise ValueError("Missing DEND trailer")
        sz, typ = struct.unpack_from(">I4s", d, pos)
        body = d[pos + 8:pos + 8 + sz]
        if len(body) != sz:
            raise ValueError("Chunk %r incomplete" % typ)
        chunks.append((typ, body, pos))
        pos += 8 + sz
        if typ == b"DEND":
            break
    if pos != len(d):
        raise ValueError("Trailing bytes after DEND")
    stored_crc = struct.unpack(">I", chunks[-1][1][:4])[0]
    if crc32_u32(d[:pos - 12]) != stored_crc:
        raise ValueError("Outer DEND CRC32 check failed")
    return chunks


def build_outer_dat(fdat_enc, orig_chunks):
    out = bytearray(DAT_MAGIC)
    for typ, body, _ in orig_chunks:
        if typ == b"FDAT":
            body = fdat_enc
        if typ == b"DEND":
            crc = crc32_u32(bytes(out))
            out.extend(struct.pack(">I4sI", 4, b"DEND", crc))
            break
        out.extend(struct.pack(">I4s", len(body), typ))
        out.extend(body)
    return bytes(out)


def verify_tar_and_sums(tar_bytes):
    tf = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:")
    members = {m.name: m for m in tf.getmembers()}
    main_member = members["0800_appli/usr/bin/app/main"]
    main_bytes = tf.extractfile(main_member).read()
    sum_dirs = sorted(n for n in members if n.endswith("_sum"))
    total_ok = 0
    for sd in sum_dirs:
        sm = [m for n, m in members.items() if m.isfile() and m.name.startswith(sd + "/")][0]
        txt = tf.extractfile(sm).read().decode("ascii")
        grp = sd[:2]
        for line in txt.splitlines():
            p = line.split(",")
            if len(p) > 10 and p[0] == "0":
                rel = p[10]
                cands = [n for n, m in members.items() if m.isfile() and n[:2] == grp and (n == rel or n.endswith("/" + rel))]
                if len(cands) != 1:
                    raise ValueError("Cannot uniquely locate %s for %s" % (rel, sd))
                data = tf.extractfile(members[cands[0]]).read()
                if len(data) != int(p[2], 16):
                    raise ValueError("Size mismatch in manifest for %s" % rel)
                if ("%08x" % crc32_u32(data)) != p[1]:
                    raise ValueError("CRC32 mismatch in manifest for %s" % rel)
                total_ok += 1
    tf.close()
    if main_member.mode != 0o755:
        raise ValueError("Unexpected main binary mode: %o" % main_member.mode)
    return main_bytes, total_ok


def extract_official_dat_from_exe(exe_path):
    with zipfile.ZipFile(exe_path, "r") as z:
        dats = [n for n in z.namelist() if n.lower().endswith(".dat") and "resour" in n.lower()]
        if not dats:
            dats = [n for n in z.namelist() if n.lower().endswith(".dat")]
        if len(dats) != 1:
            raise ValueError("Expected exactly one Resource/*.dat inside official EXE, found %r" % dats)
        return z.read(dats[0])


def replace_main_in_tar(tar_orig, m_new):
    with tarfile.open(fileobj=io.BytesIO(tar_orig), mode="r:") as tf:
        mm = [x for x in tf.getmembers() if x.name == "0800_appli/usr/bin/app/main"][0]
        sm = [x for x in tf.getmembers() if x.name == "0801_appli_sum/appli.sum"][0]
        m_off, m_sz, s_off, s_sz = mm.offset_data, mm.size, sm.offset_data, sm.size
    m_new_crc = crc32_u32(m_new)
    sum_orig = tar_orig[s_off:s_off + s_sz]
    out_lines = []
    replaced = 0
    for ln in sum_orig.splitlines(keepends=True):
        parts = ln.split(b",")
        if len(parts) > 10 and parts[10] == b"usr/bin/app/main":
            if m_new != tar_orig[m_off:m_off + m_sz]:
                parts[1] = ("%08x" % m_new_crc).encode("ascii")
            nl = b",".join(parts)
            assert len(nl) == len(ln), "CRC string length changed unexpectedly"
            out_lines.append(nl)
            replaced += 1
        else:
            out_lines.append(ln)
    assert replaced == 1
    tar_new = bytearray(tar_orig)
    tar_new[m_off:m_off + m_sz] = m_new
    tar_new[s_off:s_off + s_sz] = b"".join(out_lines)
    return bytes(tar_new)


def build_variant(mode, dec, tar_orig, main_orig, orig_chunks, version_minor=None):
    if mode == "zh":
        m_new = bytearray(main_orig)
        for i in range(25):
            struct.pack_into("<I", m_new, MASTER_LANG_TABLE_OFF + 4 * i, ZH_LANG_PTR)
        assert struct.unpack_from("<I", m_new, FONT_SELECTOR_INSTR_OFF)[0] == 0xE1B04000
        struct.pack_into("<I", m_new, FONT_SELECTOR_INSTR_OFF, 0xE3B04003)  # movs r4, #3
        tar_new = replace_main_in_tar(tar_orig, bytes(m_new))
        ver_minor = 0x03
        filename = "NEX-5_zh-CN-native_v5.03_patched.dat"
        expected_sha = "20e7655a303921a37f473680ce90832301ee19d84eb0c2a8009dee761d084913"
    elif mode == "multilang":
        # Multi-language selectable firmware: keep ALL 25 language table pointers and the font selector
        # 100% official (so native UI picks the right font automatically: ZH->GB18030, EN->Latin, JP->JP...),
        # and only make is_lang_in_group() and count_lang_in_group() use a fixed all-25-languages mask 0x01FFFFFF
        # instead of reading the EEPROM group-1 mask (which on J1 contains only Japanese -> hides menu).
        m_new = bytearray(main_orig)
        assert struct.unpack_from("<I", m_new, ML_LIT_POOL_OFF)[0] == 0x00120400
        struct.pack_into("<I", m_new, ML_LIT_POOL_OFF, 0x01FFFFFF)  # low 25 bits set = 25 languages enabled
        # VA 0x10D2C0 -> ldr r0, [pc, #0x480] (0x10D2C0 + 8 + 0x480 = 0x10D748)
        assert struct.unpack_from("<I", m_new, ML_PATCH_SITE1_OFF)[0] == 0xEBFEC9A5
        struct.pack_into("<I", m_new, ML_PATCH_SITE1_OFF, 0xE59F0480)
        # VA 0x10D56C -> ldr r0, [pc, #0x1D4] (0x10D56C + 8 + 0x1D4 = 0x10D748)
        assert struct.unpack_from("<I", m_new, ML_PATCH_SITE2_OFF)[0] == 0xEBFEC8FA
        struct.pack_into("<I", m_new, ML_PATCH_SITE2_OFF, 0xE59F01D4)
        tar_new = replace_main_in_tar(tar_orig, bytes(m_new))
        ver_minor = 0x06
        filename = "NEX-5_AllLang_MultiLanguage_v5.06_patched.dat"
        expected_sha = "6b204471f189317f2e0a10ad00898cda587f5401745cfa22a83e7293ec265604"
    elif mode == "en":
        m_new = bytearray(main_orig)
        for i in range(1, 10):
            struct.pack_into("<I", m_new, MASTER_LANG_TABLE_OFF + 4 * i, EN_LANG_PTR)
        tar_new = replace_main_in_tar(tar_orig, bytes(m_new))
        ver_minor = 0x01
        filename = "NEX-5_J1-to-EN_v5.01_patched.dat"
        expected_sha = "d269c7ff83bd8e4b6793f8e9afe92a0e42c4d2fcedff432c5865f9b80f62fcf4"
    elif mode == "en509":
        m_new = bytearray(main_orig)
        for i in range(1, 10):
            struct.pack_into("<I", m_new, MASTER_LANG_TABLE_OFF + 4 * i, EN_LANG_PTR)
        tar_new = replace_main_in_tar(tar_orig, bytes(m_new))
        ver_minor = 0x09
        filename = "NEX-5_EN_v5.09_rollback_patched.dat"
        expected_sha = "29c59e6073b2227d66f47464cbfd09440b6b721a52cb7b4ae28266de19597f3f"
    elif mode == "recovery":
        tar_new = tar_orig
        ver_minor = 0x20  # 0x20 = decimal 32 -> displayed as 5.32, higher than 5.03 and 5.09
        filename = "NEX-5_JP-recovery_official_content_v5.32.dat"
        expected_sha = "4d0f8cc3913a960b437814d666e2b56492a400187b0f1d47968952f117bc845a"
    elif mode == "official":
        tar_new = tar_orig
        ver_minor = 0x00
        filename = "NEX-5_official_original_v5.00.dat"
        expected_sha = OFFICIAL_DAT_SHA256
    else:
        raise ValueError("Unknown mode: " + mode)

    if version_minor is not None:
        if mode == "official":
            raise SystemExit("--version-minor cannot be used with mode official.")
        if not (1 <= int(version_minor) <= 99):
            raise SystemExit("--version-minor must be an integer between 1 and 99 (displayed as 5.01 .. 5.99).")
        ver_minor = int(version_minor)
        stem, ext = os.path.splitext(filename)
        filename = "%s_custom_v5.%02d%s" % (stem.split("_v5.")[0], ver_minor, ext)
        expected_sha = None

    main_back, sum_ok = verify_tar_and_sums(tar_new)
    f_off, f_sz = struct.unpack_from("<II", dec, 48)
    assert f_sz == len(tar_new)
    fdat_new = bytearray(dec)
    fdat_new[f_off:f_off + f_sz] = tar_new
    fdat_new[32] = ver_minor
    struct.pack_into("<I", fdat_new, 8, crc32_u32(bytes(fdat_new[12:FDAT_HDR_SIZE])))
    out_dat = build_outer_dat(encrypt_fdat(bytes(fdat_new)), orig_chunks)
    out_sha = sha256_hex(out_dat)
    if expected_sha is not None:
        assert out_sha == expected_sha, "Output SHA256 mismatch for %s: got %s expected %s" % (mode, out_sha, expected_sha)
    assert decrypt_fdat([b for t, b, _ in parse_outer_dat(out_dat) if t == b"FDAT"][0]) == bytes(fdat_new)
    return filename, out_dat, out_sha, sum_ok


def main():
    ap = argparse.ArgumentParser(description="Offline pure-stdlib builder for NEX-5 JP -> ZH / EN patched firmware.")
    ap.add_argument("--mode", default="all", choices=["all", "multilang", "zh", "en", "en509", "recovery", "official"])
    ap.add_argument("--official-exe", help="Sony official NEX-5V5_Update1112a.exe")
    ap.add_argument("--official-dat", help="Official unmodified 5.00 firmware.dat (alternative input)")
    ap.add_argument("--out-dir", default="./out_firmware", help="Output directory")
    ap.add_argument("--version-minor", type=int, default=None, help="Optional custom minor version (1..99, displayed as 5.01..5.99). Use a value HIGHER than camera current version to bypass Sony anti-downgrade.")
    args = ap.parse_args()

    if args.official_dat:
        dat_orig = open(args.official_dat, "rb").read()
    elif args.official_exe:
        exe_b = open(args.official_exe, "rb").read()
        exe_sha = sha256_hex(exe_b)
        print("Official EXE SHA256 =", exe_sha)
        if exe_sha != OFFICIAL_EXE_SHA256:
            raise SystemExit("Official EXE SHA256 does NOT match Sony NEX-5V5_Update1112a.exe! Aborting for safety.")
        dat_orig = extract_official_dat_from_exe(args.official_exe)
    else:
        raise SystemExit("Please provide --official-exe (Sony updater EXE) or --official-dat (unmodified firmware.dat)")

    if sha256_hex(dat_orig) != OFFICIAL_DAT_SHA256:
        raise SystemExit("Input official .dat SHA256 mismatch! Aborting.")
    dec = decrypt_fdat([b for t, b, _ in parse_outer_dat(dat_orig) if t == b"FDAT"][0])
    assert sha256_hex(dec) == OFFICIAL_FDAT_SHA256
    f_off, f_sz = struct.unpack_from("<II", dec, 48)
    tar_orig = dec[f_off:f_off + f_sz]
    assert sha256_hex(tar_orig) == OFFICIAL_TAR_SHA256
    main_orig, _ = verify_tar_and_sums(tar_orig)
    assert sha256_hex(main_orig) == OFFICIAL_MAIN_SHA256
    orig_chunks = parse_outer_dat(dat_orig)
    orig_enc = [b for t, b, _ in orig_chunks if t == b"FDAT"][0]
    assert encrypt_fdat(dec) == orig_enc, "Crypto self-test failed: re-encryption != Sony official ciphertext"
    print("[OK] Official baseline hashes verified; crypto roundtrip 100% identical to Sony ciphertext.")

    if args.version_minor is not None and args.mode == "all":
        raise SystemExit("Please specify a single --mode (zh / en / en509 / recovery) together with --version-minor.")
    modes = ["multilang", "zh", "en", "en509", "recovery", "official"] if args.mode == "all" else [args.mode]
    os.makedirs(args.out_dir, exist_ok=True)
    for m in modes:
        fn, dat, sha, sum_ok = build_variant(m, dec, tar_orig, main_orig, orig_chunks, version_minor=args.version_minor)
        out_p = os.path.join(args.out_dir, fn)
        with open(out_p, "wb") as f:
            f.write(dat)
        note = "matches release baseline" if args.version_minor is None else ("custom minor=%d" % args.version_minor)
        print("[BUILT] %-55s size=%d sum_checks=%d OK" % (fn, len(dat), sum_ok))
        print("        SHA256 = %s (%s)" % (sha, note))


if __name__ == "__main__":
    main()