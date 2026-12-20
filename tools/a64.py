# -*- coding: utf-8 -*-
r"""main.bin(ARM64) 디스어셈 캐시·참조 찾기(12-20) — capstone · ADRP+ADD/LDR 로 만든 주소 → work/a64_refs.pkl {대상: [명령 주소…]}
  python tools/a64.py build            (한 번, 몇 분)
  python tools/a64.py ref <주소hex…>    그 주소를 만드는 명령
  python tools/a64.py dis <주소hex> [개수]"""
import os, pickle, sys, struct
import capstone
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_REG, ARM64_OP_MEM
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, 'work', 'main.bin'); TEXT = 0x5ff4f0
def cs():
    c = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM); c.detail = True; return c
def build():
    d = open(IMG, 'rb').read(); c = cs(); refs = {}; adrp = {}
    for off in range(0, TEXT, 4):
        w = struct.unpack_from('<I', d, off)[0]
        if (w & 0x9F000000) == 0x90000000:                 # ADRP
            rd = w & 31; imm = ((w >> 29) & 3) | (((w >> 5) & 0x7FFFF) << 2)
            if imm & (1 << 20): imm -= 1 << 21
            adrp[rd] = ((off & ~0xFFF) + (imm << 12), off); continue
        if (w & 0xFF800000) == 0x91000000:                 # ADD imm (64)
            rn = (w >> 5) & 31; rd = w & 31; imm = (w >> 10) & 0xFFF
            if (w >> 22) & 1: imm <<= 12
            if rn in adrp and off - adrp[rn][1] < 64: refs.setdefault(adrp[rn][0] + imm, []).append(off)
            continue
        if (w & 0x3B000000) == 0x39000000 and ((w >> 22) & 3) in (1,):   # LDR/LDRB unsigned imm (load)
            rn = (w >> 5) & 31; size = w >> 30; imm = ((w >> 10) & 0xFFF) << size
            if rn in adrp and off - adrp[rn][1] < 64: refs.setdefault(adrp[rn][0] + imm, []).append(off)
        if off & 0x3FFFF == 0: adrp.clear()
    pickle.dump(refs, open(os.path.join(ROOT, 'work', 'a64_refs.pkl'), 'wb')); print('참조 대상', len(refs))
def dis(a, n=40):
    d = open(IMG, 'rb').read(); c = cs()
    for i in c.disasm(d[a:a + 4 * n], a): print('%08x  %-8s %s' % (i.address, i.mnemonic, i.op_str))
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'build': build()
    elif sys.argv[1] == 'ref':
        R = pickle.load(open(os.path.join(ROOT, 'work', 'a64_refs.pkl'), 'rb'))
        for a in sys.argv[2:]: print(a, [hex(x) for x in R.get(int(a, 16), [])])
    else: dis(int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 40)
