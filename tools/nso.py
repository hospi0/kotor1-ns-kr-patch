# -*- coding: utf-8 -*-
r"""스위치 NSO 풀기·다시 싸기(12-20) — 머리: +0x0C 깃발(bit0~2 = text/ro/data 압축) · +0x10/0x20/0x30 구역(파일 위치, 메모리 위치, 크기)
  · +0x60/0x64/0x68 압축 크기 · +0xA0 구역 SHA256 3개(깃발 bit3~5 검사)
  python tools/nso.py unpack <nso> <out.bin>   → 메모리 배치 그대로 평면 이미지(text·ro·data)"""
import hashlib, struct, sys
import lz4.block
def segs(d):
    fl = struct.unpack_from('<I', d, 0xC)[0]; out = []
    for k, (h, cs) in enumerate(((0x10, 0x60), (0x20, 0x64), (0x30, 0x68))):
        fo, mo, sz = struct.unpack_from('<III', d, h); csz = struct.unpack_from('<I', d, cs)[0]
        out.append(dict(fo=fo, mo=mo, sz=sz, csz=csz, comp=bool(fl >> k & 1)))
    return fl, out
def unpack(d):
    fl, S = segs(d); img = bytearray(S[2]['mo'] + S[2]['sz'])
    for s in S:
        raw = d[s['fo']:s['fo'] + s['csz']]
        b = lz4.block.decompress(raw, uncompressed_size=s['sz']) if s['comp'] else raw[:s['sz']]
        assert len(b) == s['sz']; img[s['mo']:s['mo'] + s['sz']] = b
    return bytes(img), S
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    d = open(sys.argv[2], 'rb').read(); img, S = unpack(d)
    open(sys.argv[3], 'wb').write(img)
    for n, s in zip(('text', 'ro', 'data'), S): print(n, hex(s['mo']), hex(s['sz']), '압축' if s['comp'] else '')
    print('→', sys.argv[3], len(img))
