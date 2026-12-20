# -*- coding: utf-8 -*-
r"""스위치 1편 동영상 자막(12-20, 하스피 «가벼우니까 본 패치에 통합») — 엔진이 movies/<영상>.bik.<언어>sub.txt 를 읽어 화면에 띄움(동영상은 그대로)
  · 틀 = 원본 ensub.txt(01a 크롤은 ensub 가 없어 jpsub 틀) · <BLANK> 아닌 구간 차례대로 data/movie_sub_ko.tsv 의 KO 로 바꿈
  · 출력 = work/build/romfs/movies/*.bik.ensub.txt (install_ns·make_dist_ns 가 함께 넣음) (UTF-8 BOM 없음·CRLF, 원본 jpsub 와 같은 꼴)
  · 검사 = 구간 수 = 번역 수 · 글자가 본편 글꼴 글자 모음 안 · 남은 영문 0
  python tools/build_movsub_ns.py [--install]   (--install = 에덴 모드 폴더 Korean)"""
import hashlib, os, re, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r'E:\kotor1ns\upd\romfs\movies'
OUT = os.path.join(ROOT, 'work', 'build', 'romfs', 'movies')
M = os.path.join(os.environ['APPDATA'], 'eden', 'load', '0100854015868000', 'Korean')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from mkfont_ns import charset

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ko = {}
    for l in open(os.path.join(ROOT, 'data', 'movie_sub_ko.tsv'), encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        c = l.rstrip('\n').split('\t'); ko.setdefault(c[0], []).append((int(c[1]), c[2]))
    font = set(charset()); os.makedirs(OUT, exist_ok=True); outs = []
    for mv, rows in ko.items():
        assert [i for i, _ in rows] == list(range(1, len(rows) + 1)), mv
        tpl = os.path.join(SRC, mv + '.bik.ensub.txt')
        if not os.path.exists(tpl): tpl = os.path.join(SRC, mv + '.bik.jpsub.txt')
        lines = open(tpl, encoding='utf-8').read().splitlines(); k = 0; out = []
        for ln in lines:
            m = re.match(r'^(\d+:\d\d\s*-\s*\d+:\d\d(?:\s*:)?\s)(.*)$', ln); assert m, (mv, ln)
            if m.group(2).strip() == '<BLANK>': out.append(ln); continue
            out.append(m.group(1) + rows[k][1]); k += 1
        assert k == len(rows), (mv, '구간', k, '번역', len(rows))
        for t in [r[1] for r in rows]:
            miss = [ch for ch in t if '가' <= ch <= '힣' and ch not in font]; assert not miss, (mv, t, miss)
            assert not re.search(r'[A-Za-z]', t), (mv, '영문 남음', t)
        p = os.path.join(OUT, mv + '.bik.ensub.txt')
        open(p, 'wb').write(('\r\n'.join(out) + '\r\n').encode('utf-8')); outs.append(p)
        print(mv, '구간', k)
    if '--install' in sys.argv:
        h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest(); bad = []
        for p in outs:
            t = os.path.join(M, 'romfs', 'movies', os.path.basename(p)); os.makedirs(os.path.dirname(t), exist_ok=True)
            shutil.copy(p, t); bad += [t] if h(p) != h(t) else []
        print('설치', len(outs), '개 →', M, '· 대조 다름', len(bad))

if __name__ == '__main__':
    main()
