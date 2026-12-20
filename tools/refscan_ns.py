# -*- coding: utf-8 -*-
r"""스위치판 1편 tlk 번호 참조 모으기(12-20) — 넉넉하게(«안 쓰는 줄» 은 아래쪽 추정)
  · GFF(대화·아이템·생물·GUI·일지 등): LocString(12) 의 strref + 이름에 strref 가 든 정수 칸
  · 2DA: 정수 칸 전부 · NCS: CONSTI(04 03) 정수 전부
  · 실행 파일(main): movz/movk/add/sub/cmp/orr 즉치값 전부(2편 교훈: «기준 번호 + 오프셋»으로 부르는 인터페이스 글)
  자원 = chitin.key·data/*.bif + modules·rims 폴더 rim/mod/erf + Patch.erf + override 폴더 낱장
  python tools/refscan_ns.py → work/refs_ns.json {번호: [출처 종류…]}"""
import collections, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch', 'tools')); import aurora
R = r'E:\kotor1ns\upd\romfs'
GFF_EXT = {'dlg', 'utc', 'uti', 'utp', 'utd', 'ute', 'utm', 'uts', 'utt', 'utw', 'git', 'are', 'ifo', 'jrl', 'gui', 'fac', 'bic', 'utx', 'ptm', 'ptt', 'gff', 'pth'}


def gff_refs(d, out):
    if len(d) < 56 or d[4:8] != b'V3.2': return
    so, sc, fo, fc, lo, lc, fdo, fds, fio, fis, lio, lis = struct.unpack_from('<12I', d, 8)
    labels = [d[lo + 16 * i:lo + 16 * i + 16].rstrip(b'\0').decode('latin1').lower() for i in range(lc)]
    for i in range(fc):
        t, li, v = struct.unpack_from('<III', d, fo + 12 * i)
        if t == 12:
            sr = struct.unpack_from('<I', d, fdo + v + 4)[0]
            if sr != 0xFFFFFFFF: out.add(sr)
        elif t in (4, 5) and 'strref' in labels[li]:
            if v != 0xFFFFFFFF: out.add(v)


def twoda_refs(d, out):
    if d[:8] == b'2DA V2.0':                       # 글자 2DA(override 등) — 정수 낱말 전부
        for w in d.split():
            if w.isdigit(): out.add(int(w))
        return
    if d[:9] != b'2DA V2.b\n': return
    p = d.index(b'\0', 9); hdr = d[9:p]; cols = [c for c in hdr.split(b'\t') if c]; p += 1
    nr, = struct.unpack_from('<I', d, p); p += 4
    for _ in range(nr): p = d.index(b'\t', p) + 1
    nc = len(cols); offs = struct.unpack_from('<%dH' % (nr * nc), d, p); p += 2 * nr * nc
    ds, = struct.unpack_from('<H', d, p); p += 2; data = d[p:p + ds]
    for o in set(offs):
        e = data.index(b'\0', o); s = data[o:e]
        if s.isdigit(): out.add(int(s))


def ncs_refs(d, out):
    i = d.find(b'\x04\x03')
    while i != -1:
        if i + 6 <= len(d): out.add(struct.unpack_from('>i', d, i + 2)[0])
        i = d.find(b'\x04\x03', i + 1)


FAIL = collections.Counter()


def scan(name, ext, d, src):
    s = set()
    try:
        if ext in GFF_EXT: gff_refs(d, s); kind = 'gff'
        elif ext == '2da': twoda_refs(d, s); kind = '2da'
        elif ext == 'ncs': ncs_refs(d, s); kind = 'ncs'
        else: return
    except Exception:
        FAIL[ext] += 1; return
    for x in s: src[x].add(kind)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    src = collections.defaultdict(set); n = 0
    key = aurora.Key(os.path.join(R, 'chitin.key')); bifs = {}
    for (nm, t), (bi, ri) in key.res.items():
        ext = aurora.tname(t)
        if ext not in GFF_EXT and ext not in ('2da', 'ncs'): continue
        p = os.path.join(R, key.bifs[bi])
        if not os.path.exists(p): p = os.path.join(R, key.bifs[bi].replace('data/', 'data\\'))
        if bi not in bifs: bifs[bi] = aurora.Bif(p)
        try: scan(nm, ext, bifs[bi].get(ri), src); n += 1
        except Exception as e: print('bif 자원 실패', nm, ext, e)
    for sub in ('modules', 'rims'):
        for f in os.listdir(os.path.join(R, sub)):
            if not f.lower().endswith(('.rim', '.mod', '.erf')): continue
            try: r = aurora.Rim(os.path.join(R, sub, f))
            except Exception as e: print('묶음 실패', f, e); continue
            for (nm, t), d in r.res.items(): scan(nm, aurora.tname(t), d, src); n += 1
    for f in ('Patch.erf',):
        r = aurora.Rim(os.path.join(R, f))
        for (nm, t), d in r.res.items(): scan(nm, aurora.tname(t), d, src); n += 1
    for root, _, fs in os.walk(os.path.join(R, 'override')):
        for f in fs:
            ext = f.rsplit('.', 1)[-1].lower()
            if ext in GFF_EXT or ext in ('2da', 'ncs'):
                scan(f, ext, open(os.path.join(root, f), 'rb').read(), src); n += 1
    # 실행 파일 즉치값
    import capstone
    img = open(os.path.join(ROOT, 'work', 'main_upd.bin'), 'rb').read(); TEXT = 0x5acd30; ex = 0
    for off in range(0, TEXT, 4):
        w = struct.unpack_from('<I', img, off)[0]
        if (w & 0x1F800000) == 0x12800000:            # MOVZ/MOVN/MOVK (wide)
            imm = (w >> 5) & 0xFFFF; hw = (w >> 21) & 3; v = imm << (16 * hw)
        elif (w & 0x1F000000) == 0x11000000:          # ADD/SUB imm (+CMP/CMN)
            v = (w >> 10) & 0xFFF
            if (w >> 22) & 1: v <<= 12
        else: continue
        if v < 60000: src[v].add('exe'); ex += 1
    json.dump({str(k): sorted(v) for k, v in src.items()}, open(os.path.join(ROOT, 'work', 'refs_ns.json'), 'w', encoding='utf-8'))
    print('자원', n, '· 참조 번호', len(src), '· 실행 파일 즉치값', ex, '· 읽기 실패', dict(FAIL))


if __name__ == '__main__':
    main()
