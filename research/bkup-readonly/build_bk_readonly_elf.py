#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pure Python 3 stdlib ARM ELF32 dynamic executable generator for a READ-ONLY Bkup probe.
Produces an ARM926EJ-S (ARMv5) ELF executable with:
  - PT_INTERP = /lib/libsonyld.so (Sony dynamic loader, matching official testcmd)
  - DT_NEEDED = libAppBackupApi.so and libsonyc.so
  - Eager binding via DT_FLAGS(30)=8 (DF_BIND_NOW), DT_BIND_NOW(24), DT_FLAGS_1(0x6ffffffb)=1
  - PLT stubs are 8 bytes: ldr pc, [pc, #-4] (0xE51FF004) followed by .word GOT_slot_VA.
  - Prints via Linux ARM EABI syscalls only (write = r7:4, exit_group = r7:248), no libc calls needed.
  - STRICTLY READ-ONLY: only imports Bkup_init, Bkup_start, Bkup_read.
"""
import struct, sys, os
sys.path.insert(0, r"D:\deepseek-harness\default-workspace\nex5c-research\pydeps")
import capstone

def align(n, a):
    return (n + a - 1) & ~(a - 1)
def u32(w):
    return struct.pack("<I", w & 0xFFFFFFFF)
def mov_imm(rd, imm8):
    assert 0 <= imm8 <= 0xFF
    return u32(0xE3A00000 | (rd << 12) | imm8)
def bl_rel(target_va, instr_va):
    off = target_va - (instr_va + 8)
    assert off % 4 == 0
    return u32(0xEB000000 | ((off >> 2) & 0xFFFFFF))
def mov_reg(rd, rm):
    return u32(0xE1A00000 | (rd << 12) | rm)
def svc():
    return u32(0xEF000000)
def str_reg_to_sp(rt, off):
    return u32(0xE58D0000 | (rt << 12) | off)
def ldr_reg_from_sp(rt, off):
    return u32(0xE59D0000 | (rt << 12) | off)
def add_imm(rd, rn, imm8):
    return u32(0xE2800000 | (rn << 16) | (rd << 12) | imm8)
def and_imm(rd, rn, imm8):
    return u32(0xE2000000 | (rn << 16) | (rd << 12) | imm8)
def subs_imm(rd, rn, imm8):
    return u32(0xE2500000 | (rn << 16) | (rd << 12) | imm8)
def lsr_reg_imm(rd, rm, sh):
    return u32(0xE1A00020 | (rd << 12) | (sh << 7) | rm)
def lsl_reg_imm(rd, rm, sh):
    return u32(0xE1A00000 | (rd << 12) | (sh << 7) | rm)
def strb_imm(rd, rn, off):
    return u32(0xE5C00000 | (rn << 16) | (rd << 12) | off)
def cmp_imm(rn, imm8):
    return u32(0xE3500000 | (rn << 16) | imm8)


def build_elf(out_path):
    BASE = 0x8000
    imports = ["Bkup_init", "Bkup_start", "Bkup_read"]  # sym indices 1,2,3

    interp_bytes = b"/lib/libsonyld.so\x00"
    dynstr_parts = [b"\x00"]
    def add_str(s):
        idx = sum(len(x) for x in dynstr_parts)
        dynstr_parts.append(s.encode("ascii") + b"\x00")
        return idx
    st_lib_bkup = add_str("libAppBackupApi.so")
    st_lib_c = add_str("libsonyc.so")
    sym_name_offs = [add_str(n) for n in imports]
    dynstr_bytes = b"".join(dynstr_parts)

    ds_b = bytearray(16)
    for i in range(len(imports)):
        ds_b.extend(struct.pack("<IIIBBH", sym_name_offs[i], 0, 0, 0x12, 0, 0))
    rp_b = b"\x00" * (8 * len(imports))  # filled after GOT addresses known -> build rp after offsets pass 1
    hash_b = struct.pack("<2I", 5, 4) + b"\x00" * ((5 + 4) * 4)
    dyn_placeholder_size = 8 * 16  # 16 entries * 8 = 128 bytes max (our dyn_list has 15 entries -> 120 bytes, build exact now)
    dyn_count = 15
    dyn_size = 8 * dyn_count

    plt_stub_size = 8
    plt_total_size = plt_stub_size * len(imports)
    got_size = 4 * (4 + len(imports))
    rodata_size = 512
    text_size = 2048

    alloc_labels = ["interp", "dynsym", "dynstr", "hash", "relplt", "dynamic", "plt", "got", "rodata", "text", "end"]
    alloc_sizes  = [len(interp_bytes), len(ds_b), len(dynstr_bytes), len(hash_b), len(rp_b), dyn_size, plt_total_size, got_size, rodata_size, text_size, 0]
    alloc_align  = [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4]

    offsets = {}
    cur = 52 + 32 * 3  # ELF hdr 52 + 3 phdrs 96 = 148
    for lbl, sz, al in zip(alloc_labels, alloc_sizes, alloc_align):
        cur = align(cur, al)
        offsets[lbl] = cur
        cur += sz
    file_end = cur
    def va(lbl): return BASE + offsets[lbl]

    # Now rel.plt bytes:
    import_got_vas = [va("got") + 4*(4 + i) for i in range(len(imports))]
    rp_bytes = b"".join(struct.pack("<II", import_got_vas[i], ((1 + i) << 8) | 22) for i in range(len(imports)))
    assert len(rp_bytes) == alloc_sizes[4]

    dyn_list = [
        (1, st_lib_bkup), (1, st_lib_c),
        (5, va("dynstr")), (10, len(dynstr_bytes)),
        (6, va("dynsym")), (11, 16),
        (4, va("hash")),
        (23, va("relplt")), (2, len(rp_bytes)), (20, 17),
        (3, va("got")),
        (30, 8), (24, 0), (0x6FFFFFFB, 1),
        (0, 0)
    ]
    assert len(dyn_list) == dyn_count
    dyn_b = b"".join(struct.pack("<II", t, v) for t, v in dyn_list)

    # PLT stubs:
    plt_b = b"".join(u32(0xE51FF004) + u32(import_got_vas[i]) for i in range(len(imports)))
    got_b = bytearray(got_size)
    struct.pack_into("<I", got_b, 0, va("dynamic"))
    for i in range(len(imports)):
        struct.pack_into("<I", got_b, 4*(4+i), va("plt") + plt_stub_size*i)

    # rodata strings:
    ro_b = bytearray()
    def ro_str_bytes(b_s):
        idx = len(ro_b)
        ro_b.extend(b_s)
        return va("rodata") + idx
    fmt_lbl_init = ro_str_bytes(b"BKUP_PROBE init_ret=")
    fmt_lbl_start = ro_str_bytes(b" start_ret=")
    fmt_id1_lbl = ro_str_bytes(b"\n  [RO] Bkup_read(0x00120200 LANG_GROUP) = 0x")
    fmt_id2_lbl = ro_str_bytes(b"\n  [RO] Bkup_read(0x00120400 group1 mask) = 0x")
    fmt_id3_lbl = ro_str_bytes(b"\n  [RO] Bkup_read(0x00120800 group2 mask) = 0x")
    fmt_done = ro_str_bytes(b"\n  DONE (READ-ONLY, nothing written). exiting.\n")
    ro_full = bytes(ro_b) + b"\x00" * (rodata_size - len(ro_b))

    # Text code builder:
    text_va = va("text")
    plt_va = va("plt")
    code = bytearray()
    lit_refs = []
    call_fixups = []
    hex_calls = []

    def emit(b4):
        code.extend(b4)
    def emit_ldr_rX(rd, value):
        lit_refs.append((len(code), value))
        emit(u32(0xE59F0000 | (rd << 12)))
    def emit_write_lit(str_va, str_len):
        assert str_len < 256
        emit_ldr_rX(1, str_va)
        emit(mov_imm(2, str_len))
        emit(mov_imm(0, 1))
        emit(mov_imm(7, 4))
        emit(svc())

    # 1. Bkup_init()
    call_fixups.append((len(code), plt_va + 0))
    emit(u32(0xEB000000))
    emit(str_reg_to_sp(0, 0x10))
    emit_write_lit(fmt_lbl_init, len(b"BKUP_PROBE init_ret="))
    emit(ldr_reg_from_sp(4, 0x10))
    hex_calls.append(len(code)); emit(u32(0))

    # 2. Bkup_start()
    call_fixups.append((len(code), plt_va + 8))
    emit(u32(0xEB000000))
    emit(str_reg_to_sp(0, 0x10))
    emit_write_lit(fmt_lbl_start, len(b" start_ret="))
    emit(ldr_reg_from_sp(4, 0x10))
    hex_calls.append(len(code)); emit(u32(0))

    # 3. Read-only Bkup_read calls:
    for rid, lbl_va, lbl_len in [
        (0x00120200, fmt_id1_lbl, len(b"\n  [RO] Bkup_read(0x00120200 LANG_GROUP) = 0x")),
        (0x00120400, fmt_id2_lbl, len(b"\n  [RO] Bkup_read(0x00120400 group1 mask) = 0x")),
        (0x00120800, fmt_id3_lbl, len(b"\n  [RO] Bkup_read(0x00120800 group2 mask) = 0x")),
    ]:
        emit_write_lit(lbl_va, lbl_len)
        emit_ldr_rX(0, rid)
        call_fixups.append((len(code), plt_va + 16))
        emit(u32(0xEB000000))
        emit(mov_reg(4, 0))
        hex_calls.append(len(code)); emit(u32(0))

    emit_write_lit(fmt_done, len(b"\n  DONE (READ-ONLY, nothing written). exiting.\n"))
    emit(mov_imm(0, 0))
    emit(mov_imm(7, 248))  # exit_group(0) syscall 248
    emit(svc())

    # Hex printer subroutine (prints r4 as 8 uppercase hex chars to stdout fd 1):
    hex_fn_off = align(len(code), 4)
    while len(code) < hex_fn_off: code.extend(b"\x00")
    hex_fn_va = text_va + hex_fn_off
    emit(u32(0xE92D41F0))  # push {r4, r5, r6, r7, r8, lr} mask=0x41F0 -> check: r4(0x10)+r5(0x20)+r6(0x40)+r7(0x80)+r8(0x100)+lr(0x4000) = 0x41F0 exact!
    emit(add_imm(5, 13, 0x40))  # add r5, sp, #0x40 (above caller [sp+0x10], safe scratch)
    emit(mov_imm(6, 8))
    loop_off = len(code)
    emit(lsr_reg_imm(8, 4, 28))
    emit(and_imm(8, 8, 0xF))
    emit(lsl_reg_imm(4, 4, 4))
    emit(cmp_imm(8, 10))
    bge_pos = len(code); emit(u32(0))
    emit(add_imm(8, 8, ord("0")))
    b_store_pos = len(code); emit(u32(0))
    hex_alpha_va = text_va + len(code)
    emit(add_imm(8, 8, ord("A") - 10))
    store_char_va = text_va + len(code)
    emit(strb_imm(8, 5, 0))
    emit(add_imm(5, 5, 1))
    emit(subs_imm(6, 6, 1))
    emit(u32(0x1A000000))  # bne loop_off (patch below)
    bne_loop_pos = len(code) - 4
    emit(u32(0xE2451008))  # sub r1, r5, #8
    emit(mov_imm(2, 8))
    emit(mov_imm(0, 1))
    emit(mov_imm(7, 4))
    emit(svc())
    emit(u32(0xE8BD8000 | 0x41F0))  # pop {r4, r5, r6, r7, r8, pc} (including pc -> returns to lr!)

    def patch_b(cpos, tgt_va, cond):
        instr_va = text_va + cpos
        off = tgt_va - (instr_va + 8)
        assert off % 4 == 0
        code[cpos:cpos+4] = u32((cond << 28) | 0x0A000000 | ((off >> 2) & 0xFFFFFF))
    patch_b(bge_pos, hex_alpha_va, 0xA)   # GE
    patch_b(b_store_pos, store_char_va, 0xE)
    patch_b(bne_loop_pos, text_va + loop_off, 0x1)  # NE

    # Literal pool appended after hex function:
    while len(code) % 4 != 0: code.extend(b"\x00")
    lit_start_off = len(code)
    cur_lit_off = lit_start_off
    for ldr_pos, val in lit_refs:
        lit_va = text_va + cur_lit_off
        cur_lit_off += 4
        instr_va = text_va + ldr_pos
        imm = lit_va - (instr_va + 8)
        assert 0 <= imm < 4096 and imm % 4 == 0, (hex(instr_va), hex(lit_va), imm)
        w = struct.unpack_from("<I", code, ldr_pos)[0]
        code[ldr_pos:ldr_pos+4] = u32((w & 0xFFFFF000) | imm)
        code.extend(u32(val))

    for cpos, tgt_va in call_fixups:
        code[cpos:cpos+4] = bl_rel(tgt_va, text_va + cpos)
    for cpos in hex_calls:
        code[cpos:cpos+4] = bl_rel(hex_fn_va, text_va + cpos)

    assert len(code) <= text_size, ("Code overflow", len(code))
    code_full = bytes(code) + b"\x00" * (text_size - len(code))

    # testcmd e_flags:
    tc_bytes = open(r"D:\deepseek-harness\default-workspace\nex5c-research\firmware\unpacked\NEX-5V5_Update1112a\firmware.tar_unpacked\0800_appli\usr\bin\testcmd", "rb").read()
    tc_flags = struct.unpack_from("<I", tc_bytes, 0x24)[0]

    ehdr = struct.pack("<4sBBBBB7xHHIIIIIHHHHHH",
        b"\x7fELF", 1, 1, 1, 0, 0, 2, 40, 1, text_va, 52, 0, tc_flags, 52, 32, 3, 40, 0, 0)
    assert len(ehdr) == 52
    ph0 = struct.pack("<8I", 3, offsets["interp"], va("interp"), va("interp"), len(interp_bytes), len(interp_bytes), 4, 1)
    ph1 = struct.pack("<8I", 1, 0, BASE, BASE, file_end, file_end, 7, 0x8000)
    ph2 = struct.pack("<8I", 2, offsets["dynamic"], va("dynamic"), va("dynamic"), len(dyn_b), len(dyn_b), 6, 4)

    img = bytearray(file_end)
    img[0:52] = ehdr
    img[52:52+96] = ph0 + ph1 + ph2
    def place(lbl, data_bytes):
        o = offsets[lbl]
        img[o:o+len(data_bytes)] = data_bytes
    place("interp", interp_bytes)
    place("dynsym", bytes(ds_b))
    place("dynstr", dynstr_bytes)
    place("hash", hash_b)
    place("relplt", rp_bytes)
    place("dynamic", dyn_b)
    place("plt", plt_b)
    place("got", bytes(got_b))
    place("rodata", ro_full)
    place("text", code_full)
    open(out_path, "wb").write(bytes(img))
    return out_path, text_va, hex_fn_va


if __name__ == "__main__":
    out_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bk_probe_readonly.elf")
    os.makedirs(os.path.dirname(out_p), exist_ok=True)
    p, text_va, hex_fn_va = build_elf(out_p)
    b = open(p, "rb").read()
    print("Wrote ELF:", p, "size=", len(b), "entry=0x%X" % text_va)

    # --- Independent static verification ---
    e_entry, e_phoff, e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum = struct.unpack_from("<IIIIHHH", b, 0x18)
    assert e_entry == text_va and e_phoff == 52 and e_phnum == 3 and e_shoff == 0 and e_phentsize == 32
    phs = [struct.unpack_from("<8I", b, 52 + 32*i) for i in range(3)]
    for pt, po, pv, pp, pf, pm, fl, al in phs:
        assert po + pf <= len(b), "PT extends past EOF"
        assert pv % al == po % al if al else True
        if pt == 3: assert b[po:po+pf] == b"/lib/libsonyld.so\x00"
    dyn_ph = phs[2]
    dmap = {}
    for o in range(dyn_ph[1], dyn_ph[1] + dyn_ph[4], 8):
        t, v = struct.unpack_from("<II", b, o)
        if t == 0: break
        dmap.setdefault(t, []).append(v)
    stroff = dmap[5][0] - 0x8000
    needed = []
    for tv in dmap[1]:
        s_off = stroff + tv
        needed.append(b[s_off:b.find(b"\x00", s_off)].decode())
    assert needed == ["libAppBackupApi.so", "libsonyc.so"], needed
    assert dmap[30][0] == 8 and 24 in dmap and dmap[0x6FFFFFFB][0] == 1

    # Verify GOT import slots lie inside RW PT_LOAD (all inside single RWX PT_LOAD here):
    got_va = dmap[3][0]
    assert 0x8000 <= got_va and got_va + 32 <= 0x8000 + len(b)

    # Check PLT & rel.plt:
    rel_off = dmap[23][0] - 0x8000
    rel_sz = dmap[2][0]
    assert rel_sz == 24 and dmap[20][0] == 17
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    found_plt = []
    for o in range(148, len(b)-8, 4):
        w, w2 = struct.unpack_from("<II", b, o)
        if w == 0xE51FF004 and got_va <= w2 < got_va + 64:
            found_plt.append(o)
    assert len(found_plt) == 3, found_plt
    for i, po_plt in enumerate(found_plt):
        got_slot = struct.unpack_from("<I", b, po_plt+4)[0]
        ro, ri = struct.unpack_from("<II", b, rel_off + 8*i)
        assert ro == got_slot and ri == (((i+1) << 8) | 22), (i, hex(ro), hex(got_slot), hex(ri))
        # Verify disassembly of PLT stub: ldr pc, [pc, #-4] loads .word at S+4 = got_slot:
        dis = list(md.disasm(b[po_plt:po_plt+4], po_plt + 0x8000))[0]
        assert dis.mnemonic == "ldr" and dis.op_str.startswith("pc, [pc")

    # Check dynsym names:
    symtab_off = dmap[6][0] - 0x8000
    expected_syms = ["", "Bkup_init", "Bkup_start", "Bkup_read"]
    for i, want in enumerate(expected_syms):
        sn, sv, ssz, info, oth, shndx = struct.unpack_from("<IIIBBH", b, symtab_off + 16*i)
        nm = b[stroff+sn:b.find(b"\x00", stroff+sn)].decode() if sn else ""
        if i == 0:
            assert nm == "" and sv == 0 and ssz == 0 and info == 0 and shndx == 0, (nm, sv, ssz, info, shndx)
        else:
            assert nm == want and shndx == 0 and (info & 0xF) == 2, (i, nm, shndx, info)

    # Scan ENTIRE .text for BL instructions and confirm every single BL targets ONLY Bkup_init/Start/Read PLT or our hex helper:
    text_off = text_va - 0x8000
    plt_vas = [po + 0x8000 for po in found_plt]
    bl_targets = []
    for o in range(text_off, len(b), 4):
        w = struct.unpack_from("<I", b, o)[0]
        if (w & 0x0F000000) == 0x0B000000:
            imm24 = w & 0xFFFFFF
            if imm24 & 0x800000: imm24 -= 0x1000000
            va = o + 0x8000
            tgt = (va + 8 + (imm24 << 2)) & 0xFFFFFFFF
            bl_targets.append((va, tgt))
    plt0_end = hex_fn_va  # hex function is between main and literal pool; check calls:
    assert len(bl_targets) >= 10
    used_plt = []
    for va, tgt in bl_targets:
        ok_plt = tgt in plt_vas
        ok_hex = (tgt == hex_fn_va)
        assert ok_plt or ok_hex, ("BL to non-whitelisted target!", hex(va), hex(tgt))
        if ok_plt: used_plt.append(plt_vas.index(tgt))
    assert set(used_plt) == {0, 1, 2}, used_plt

    # Check svc instructions only use syscall numbers 4 (write) and 248 (exit_group):
    for o in range(text_off, text_off + 1800, 4):
        w = struct.unpack_from("<I", b, o)[0]
        if w == 0xEF000000:
            # preceding mov r7, #imm is at o-4: E3A070xx
            prev = struct.unpack_from("<I", b, o-4)[0]
            assert (prev & 0xFFFFF000) == 0xE3A07000, ("svc syscall nr not mov r7, #imm!", hex(prev))
            nr = prev & 0xFF
            assert nr in (4, 248), ("Unexpected syscall number!", nr)
    print("ELF STATIC VERIFICATION 100% PASSED:")
    print("  - entry =", hex(text_va), "size =", len(b))
    print("  - PLT entries =", [hex(x) for x in plt_vas], "mapped to Bkup_init, Bkup_start, Bkup_read")
    print("  - Every BL in binary only calls Bkup_init / Bkup_start / Bkup_read / internal hex printer")
    print("  - Every svc syscall in binary only uses write(4) or exit_group(248)")
    print("  - ELF is 100% READ-ONLY and does not import or call any EEPROM/flash write function!")
