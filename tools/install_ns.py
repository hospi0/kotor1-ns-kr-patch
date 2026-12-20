# -*- coding: utf-8 -*-
r"""에덴 모드 폴더 설치(12-20) — work/build 의 IPS·dialog.tlk·override(.tpc/.txi, textures/ 포함)를 KoreanPoC 에 복사하고 md5 대조
  ⛔ exefs/main 은 넣지 않음(업데이트판 위에선 IPS 만) · 미리보기용 .tga 는 안 넣음
  python tools/install_ns.py"""
import os, shutil, hashlib, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(ROOT, 'work', 'build')
M = os.path.join(os.environ['APPDATA'], 'eden', 'load', '0100854015868000', 'Korean')   # 12-20 1편 스위치 모드 폴더
pairs = []
for f in os.listdir(os.path.join(B, 'exefs_ips')): pairs.append((os.path.join(B, 'exefs_ips', f), os.path.join(M, 'exefs', f)))
pairs.append((os.path.join(B, 'romfs', 'dialog.tlk'), os.path.join(M, 'romfs', 'dialog.tlk')))
for sub in ('', 'Textures', 'xbox_gui'):
    d = os.path.join(B, 'romfs', 'override', sub)
    if not os.path.isdir(d): continue
    for f in os.listdir(d):
        if f.lower().endswith(('.tpc', '.txi', '.gui')): pairs.append((os.path.join(d, f), os.path.join(M, 'romfs', 'override', sub, f)))
md = os.path.join(B, 'romfs', 'movies')   # 12-20 동영상 자막 파일(build_movsub_ns.py)
if os.path.isdir(md):
    for f in os.listdir(md):
        if f.endswith('sub.txt'): pairs.append((os.path.join(md, f), os.path.join(M, 'romfs', 'movies', f)))
h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
bad = []
for s, t in pairs:
    os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy(s, t)
    if h(s) != h(t): bad.append(t)
mainp = os.path.join(M, 'exefs', 'main'); assert not os.path.exists(mainp), 'exefs/main 이 있음 — 지울 것(업데이트판을 기본판으로 되돌림)'
sys.stdout.reconfigure(encoding='utf-8'); print('설치', len(pairs), '개 · 대조 다름', len(bad), bad[:3])
