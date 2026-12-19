#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
src=/src/comphelper/source/streaming/memorystream.cxx
obj=$w/CxxObject/comphelper/source/streaming/memorystream.o
# The replay has already transformed the source. Standalone relinks use
# the same transform on the original input without editing /src.
python3 - "$src" <<'PYTHON'
from pathlib import Path
import runpy, sys
text = Path(sys.argv[1]).read_text()
if 'maData.capacity() > 8192' not in text:
    text = runpy.run_path('/out/payload-storage.py')['stream'](text)
if 'maData.reserve(' in text or 'decltype(maData)().swap(maData)' not in text:
    raise ValueError('Unexpected memory stream storage')
Path('stream251.cxx').write_text(text)
PYTHON
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DCOMPHELPER_DLLIMPLEMENTATION -D_GLIBCXX_HAS_GTHREADS \
-I/src/include -I/src/comphelper/inc -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -c stream251.cxx -o stream251.o
list=$w/LinkTarget/Library/libcomphelper.so.objectlist
grep -Fq "$obj" "$list"
sed "s|$obj|$PWD/stream251.o|" "$list" >stream251.list
