#!/usr/bin/env python3
"""Disassemble a function in an ELF shared object using capstone.

Usage: python3 disasm_func.py <lib.so> <start_hex> [end_hex]
Resolves PLT call targets through relocations when possible.
"""
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from elftools.elf.elffile import ELFFile


def main():
    path, start_s = sys.argv[1], sys.argv[2]
    start = int(start_s, 16)
    end = int(sys.argv[3], 16) if len(sys.argv) > 3 else start + 0x1000
    with open(path, "rb") as f:
        elf = ELFFile(f)

        gotmap = {}
        for section in elf.iter_sections():
            if section["sh_type"] != "SHT_RELA":
                continue
            symtab = elf.get_section(section["sh_link"])
            if symtab is None or symtab["sh_type"] != "SHT_SYMTAB":
                continue
            for r in section.iter_relocations():
                if r["r_info_sym"] == 0:
                    continue
                try:
                    sym = symtab.get_symbol(r["r_info_sym"])
                    gotmap[r["r_offset"]] = sym.name
                except Exception:
                    pass

        # PLT stubs: each 16-byte entry loads from a GOT slot; map stub addr -> symbol
        pltmap = {}
        for section in elf.iter_sections():
            if section.name in (".plt", ".iplt"):
                data = section.data()
                base = section["sh_addr"]
                for i in range(0, len(data), 16):
                    stub = data[i : i + 16]
                    for got, name in gotmap.items():
                        # adrp x16, page ; ldr x17, [x16, #off] -> encode roughly
                        if len(stub) >= 8:
                            try:
                                lo = int.from_bytes(stub[0:4], "little")
                                hi = int.from_bytes(stub[4:8], "little")
                                if (lo & 0x9F000000) == 0x90000000 and (hi & 0xFFC00000) == 0xF9400000:
                                    imm12 = (hi >> 5) & 0xFFF
                                    page = base + i + ((lo >> 5 & 0x7FFFF) << 12) * (1 if (lo >> 23) & 1 == 0 else -1)
                                    tgt = (page & ~0xFFF) + (imm12 * 8)
                                    if got == tgt:
                                        pltmap[base + i] = name
                            except Exception:
                                pass

        def vaddr_to_off(v):
            for s in elf.iter_sections():
                if s["sh_addr"] <= v < s["sh_addr"] + s["sh_size"] and s["sh_type"] != "SHT_NOBITS":
                    return s["sh_offset"] + (v - s["sh_addr"])
            return None

        off = vaddr_to_off(start)
        if off is None:
            sys.exit(f"vaddr {start:#x} not backed by a section")
        f.seek(off)
        code = f.read(end - start)
        md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
        for ins in md.disasm(code, start):
            extra = ""
            if ins.mnemonic in ("bl", "b", "blr"):
                try:
                    t = int(ins.op_str.replace("#", ""), 16)
                    if t in pltmap:
                        extra = f"  ; {pltmap[t]}"
                except ValueError:
                    pass
            print(f"{ins.address:#x}  {ins.mnemonic:<8} {ins.op_str}{extra}")


if __name__ == "__main__":
    main()
