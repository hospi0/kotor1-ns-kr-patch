# -*- coding: utf-8 -*-
r"""에덴 GDB 스텁(포트 6543) 최소 연결기(12-20) — 메모리·레지스터 읽기, 중단점, 계속
  python -I tools/gdbrsp.py info            모듈 목록(monitor get info)·main 시작 주소
  python -I tools/gdbrsp.py cont            그냥 진행(c) 보내고 끊기
  python -I tools/gdbrsp.py brk <오프셋hex>  main+오프셋에 중단점 → 걸리면 레지스터·글꼴 정보 출력 후 중단점 지우고 계속"""
import socket, struct, sys, re, time

HOST, PORT = '127.0.0.1', 6543


class RSP:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=10); self.buf = b''

    def _raw(self):
        while True:
            m = re.search(rb'\$([^#]*)#([0-9a-fA-F]{2})', self.buf)
            if m:
                self.buf = self.buf[m.end():]; self.s.sendall(b'+'); return m.group(1)
            d = self.s.recv(65536)
            if not d: raise EOFError
            self.buf += d

    def cmd(self, c, wait=True):
        if isinstance(c, str): c = c.encode()
        self.s.sendall(b'$' + c + b'#%02x' % (sum(c) & 0xFF))
        if not wait: return None
        while True:
            r = self._raw()
            if r.startswith(b'O') and len(r) > 1 and not r.startswith(b'OK'):   # 콘솔 출력
                sys.stdout.write(bytes.fromhex(r[1:].decode()).decode('latin1')); continue
            return r

    def mem(self, a, n):
        out = b''
        while n > 0:
            k = min(n, 0x800); r = self.cmd('m%x,%x' % (a, k))
            if r.startswith(b'E'): raise IOError('읽기 실패 %x' % a)
            out += bytes.fromhex(r.decode()); a += k; n -= k
        return out

    def regs(self):
        r = bytes.fromhex(self.cmd('g').decode())
        x = list(struct.unpack_from('<31Q', r, 0)); sp, pc = struct.unpack_from('<QQ', r, 31 * 8)
        return x, sp, pc

    def monitor(self, text):
        return self.cmd('qRcmd,' + text.encode().hex())


def main_base(g):
    r = g.monitor('get info')
    txt = ''
    if r and r not in (b'OK',):
        try: txt = bytes.fromhex(r.decode()).decode('latin1')
        except ValueError: txt = r.decode('latin1')
    print(txt)
    m = re.search(r'(0x[0-9a-fA-F]+)\s*-\s*0x[0-9a-fA-F]+\s+\S+\.nss', txt) or re.search(r'(0x[0-9a-fA-F]+)\s*-\s*0x[0-9a-fA-F]+\s+main', txt)
    return int(m.group(1), 16) if m else None


def f32(b, o): return struct.unpack_from('<f', b, o)[0]


def dump_font(g, font):
    q = lambda a: struct.unpack('<Q', g.mem(a, 8))[0]
    info = q(font + 0x18); tex = q(font + 0x20)
    hd = g.mem(info, 0x38)
    numc, fh, bh, tw, sr, sb = struct.unpack_from('<iffff f', hd, 0)
    ul, uln = struct.unpack_from('<Qi', hd, 0x18); lr, lrn = struct.unpack_from('<Qi', hd, 0x28)
    print('글꼴 %x  정보 %x  텍스처 %x' % (font, info, tex))
    print('  numchars %d fontheight %.4f baseline %.4f texturewidth %.4f spacingR %.4f spacingB %.4f' % (numc, fh, bh, tw, sr, sb))
    print('  ul %x (%d개)  lr %x (%d개)' % (ul, uln, lr, lrn))
    for c in (0x20, 0x41, 0x45):
        u = g.mem(ul + c * 12, 12); l = g.mem(lr + c * 12, 12)
        print('  %02x %r  ul (%.6f, %.6f)  lr (%.6f, %.6f)' % (c, chr(c), f32(u, 0), f32(u, 4), f32(l, 0), f32(l, 4)))
    # 텍스처 객체 앞부분(이름 등 단서)
    t = g.mem(tex, 0x100)
    print('  텍스처 앞 0x100:', t.hex())
    print('  ', re.findall(rb'[ -~]{4,}', t))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    g = RSP(); print('연결됨 · 멈춘 이유:', g.cmd('?'))
    base = main_base(g); print('main 시작', hex(base) if base else '모름')
    op = sys.argv[1]
    if op == 'info': return
    if op == 'cont': g.cmd('c', wait=False); print('진행시킴'); return
    if op == 'brk':
        a = base + int(sys.argv[2], 16)
        print('중단점', hex(a), g.cmd('Z0,%x,4' % a))
        g.s.settimeout(None)
        r = g.cmd('c'); print('멈춤:', r[:60])
        x, sp, pc = g.regs(); print('pc %x (main+%x)' % (pc, pc - base))
        for i in range(0, 8): print('  x%d = %x' % (i, x[i]))
        try: dump_font(g, x[0])
        except Exception as e: print('글꼴 읽기 실패', e)
        # 문자열 인자(x1) 앞부분
        try: print('  글(x1):', g.mem(x[1], min(max(x[2], 1), 80)))
        except Exception as e: print('  글 읽기 실패', e)
        print('중단점 지움', g.cmd('z0,%x,4' % a)); g.cmd('c', wait=False); print('계속 진행')


if __name__ == '__main__':
    main()
