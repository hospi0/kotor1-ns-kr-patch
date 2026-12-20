# -*- coding: utf-8 -*-
r"""NSO 재배치(R_AARCH64_RELATIVE) 표 — MOD0 → .dynamic → DT_RELA/RELASZ → {대상 주소: [그 포인터가 놓인 자리…]} work/rela.pkl
  python tools/rela.py build · python tools/rela.py who <주소hex…>"""
import os, pickle, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def build():
    d = open(os.path.join(ROOT, 'work', 'main.bin'), 'rb').read()
    m = struct.unpack_from('<I', d, 4)[0]; assert d[m:m + 4] == b'MOD0'
    dyn = m + struct.unpack_from('<i', d, m + 4)[0]; tags = {}
    for k in range(0, 0x1000, 16):
        t, v = struct.unpack_from('<qQ', d, dyn + k)
        if t == 0: break
        tags.setdefault(t, v)
    rela, sz = tags[7], tags[8]; out = {}; n = 0
    for k in range(rela, rela + sz, 24):
        off, info, add = struct.unpack_from('<QQq', d, k)
        if info & 0xFFFFFFFF == 1027: out.setdefault(add, []).append(off); n += 1
    pickle.dump(out, open(os.path.join(ROOT, 'work', 'rela.pkl'), 'wb')); print('RELATIVE', n)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'build': build()
    else:
        R = pickle.load(open(os.path.join(ROOT, 'work', 'rela.pkl'), 'rb'))
        for a in sys.argv[2:]: print(a, [hex(x) for x in R.get(int(a, 16), [])])
