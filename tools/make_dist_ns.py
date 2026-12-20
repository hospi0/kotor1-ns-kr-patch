# -*- coding: utf-8 -*-
r"""스위치판 1편 배포 묶음(12-20, 2편 도구 옮김) — dist/KOTOR_Switch_KR_<버전>.zip
  · 실기(Atmosphere): atmosphere/contents/0100854015868000/romfs/… + atmosphere/exefs_patches/kotor_kr/<빌드ID>.ips
  · 에뮬레이터(에덴·yuzu 계열): 모드 폴더 KOTOR_KR/romfs/… + KOTOR_KR/exefs/<빌드ID>.ips
  · 업데이트 v1.0.4(빌드 ID 814D285C…) 전용 — 실행 파일은 IPS 로만(통째 교체 금지)
  · 넣는 것 = 에덴 모드 폴더 설치본과 같은 파일(.tpc/.txi·dialog.tlk·IPS), 미리보기 .tga 는 뺌
  python tools/make_dist_ns.py v<버전>"""
import hashlib, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(ROOT, 'work', 'build')
assert len(sys.argv) == 2 and re.fullmatch(r'v\d+(\.\d+)+', sys.argv[1]), '버전: python tools/make_dist_ns.py v0.9'
VER = sys.argv[1]; TID = '0100854015868000'; PKG = 'KOTOR_Switch_KR_' + VER; BID = '814D285CFA9F4AADC0E8BC151AE3B5EE25F60E5A'
M = os.path.join(os.environ['APPDATA'], 'eden', 'load', TID, 'Korean')
README = """스타워즈 구공화국의 기사단 (Nintendo Switch) 한글 패치 {ver}

[필요한 것]
- 게임 본편(북미판, 0100854015868000) + 업데이트 v1.0.4 (빌드 ID 814D285CFA9F4AADC0E8BC151AE3B5EE25F60E5A)
  업데이트 v1.0.4 가 깔려 있어야 합니다. 다른 버전에서는 실행 파일 패치가 적용되지 않습니다.

[실기 (Atmosphere 커스텀 펌웨어)]
- 압축 안의 atmosphere 폴더를 SD 카드 최상위에 그대로 덮어 넣으세요.
  atmosphere/contents/0100854015868000/romfs/ 와 atmosphere/exefs_patches/kotor_kr/ 가 생깁니다.

[에뮬레이터 (Eden 등 yuzu 계열)]
- 게임 목록에서 게임을 오른쪽 클릭 → 모드 데이터 위치 열기(Open Mod Data Location)
- 열린 폴더에 압축 안의 emulator/KOTOR_KR 폴더를 통째로 넣으세요.
- 게임 속성의 추가 기능(Add-Ons)에서 KOTOR_KR 가 켜져 있는지 확인하세요.

[안내]
- 동영상(오프닝 등)의 영어 자막은 아직 한글로 바뀌지 않았습니다.
- 엔딩 제작진 명단은 원문 그대로입니다.

잘못된 곳을 알려 주시면 고치겠습니다.
zip sha256 은 배포 페이지에 적습니다.
"""


def files():
    """모드 폴더 설치본 기준(설치=실기 확인된 구성) — exefs/main 이 있으면 멈춤"""
    assert not os.path.exists(os.path.join(M, 'exefs', 'main')), '모드 폴더에 exefs/main — 지울 것'
    out = []
    for root, _, fs in os.walk(M):
        for f in fs:
            if f.lower().endswith('.tga'): continue
            p = os.path.join(root, f); out.append((p, os.path.relpath(p, M).replace('\\', '/')))
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    # 모드 폴더 = 빌드 결과와 같은지 먼저(설치 도구 대조)
    h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    fl = files(); ips = [r for p, r in fl if r.startswith('exefs/')]; assert ips == ['exefs/%s.ips' % BID], ips
    for p, r in fl:
        q = os.path.join(B, 'exefs_ips', os.path.basename(r)) if r.startswith('exefs/') else os.path.join(B, r)
        assert os.path.exists(q) and h(p) == h(q), ('빌드 결과와 다름', r)
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    z = os.path.join(ROOT, 'dist', PKG + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as Z:
        Z.writestr(PKG + '/readme.txt', README.format(ver=VER).replace('\n', '\r\n').encode('utf-8-sig'))
        for p, r in fl:
            Z.write(p, PKG + '/emulator/KOTOR_KR/' + r)
            if r.startswith('exefs/'): Z.write(p, PKG + '/atmosphere/exefs_patches/kotor_kr/' + os.path.basename(r))
            else: Z.write(p, PKG + '/atmosphere/contents/%s/%s' % (TID, r))
    sha = hashlib.sha256(open(z, 'rb').read()).hexdigest().upper()
    txt = README.format(ver=VER)
    assert '시험 단계' not in txt and '검증을 마치지' not in txt
    print(PKG + '.zip', os.path.getsize(z), 'B · 파일', len(fl), '· sha256', sha)


if __name__ == '__main__':
    main()
