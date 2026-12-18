from pathlib import Path
p=Path('/src/external/nss/ExternalProject_nss.mk')
s=p.read_text()
if '/out/nss-pre.sh' not in s:
 s=s.replace('unset Platform &&','unset Platform && bash /out/nss-pre.sh &&')
 s=s.replace('NSS_DISABLE_GTESTS=1','OS_ARCH=SunOS OS_TARGET=SunOS OS_RELEASE=5.7 OS_TEST=sparc CPU_ARCH=sparc ARCHFLAG=-mcpu=v7 NSS_DISABLE_NSPR_TESTS=1 NSS_DISABLE_GTESTS=1')
 s=s.replace('CC="$(CC) $(gb_DEBUGINFO_FLAGS)', 'CC="$(CC) -std=gnu17 -mcpu=v7 -D__EXTENSIONS__ -D_POSIX_PTHREAD_SEMANTICS -Wno-error=incompatible-pointer-types')
 if '/out/nss-pre.sh' not in s:
  a='$(if $(filter ANDROID FREEBSD LINUX MACOSX,$(OS)),'
  assert a in s
  s=s.replace(a,'bash /out/nss-pre.sh && '+a)
 p.write_text(s)
