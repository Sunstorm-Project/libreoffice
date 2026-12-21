#!/bin/bash
set -eu
recipe=$(cd "$(dirname "$0")" && pwd)
if [[ $# == 0 ]]; then
    cd /out/media251
else
    [[ $# == 3 && $1 == --demand && $2 == /* && ! -e $2 && $3 == /* && -f $3 ]]
    export SST251_SHARED_UNWIND="$3"
    mkdir "$2"
    cd "$2"
fi
w=/tmp/check/workdir
t=$w/UnpackedTarball
python3 "$recipe/tag251.py"
if [[ $# != 0 ]]; then
    python3 "$recipe/tag-demand251.py"
    bash "$recipe/known-tags251.sh"
    python3 "$recipe/known-tags251.py"
fi
obj=$w/CxxObject/i18nlangtag/source/languagetag/languagetag.o
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DI18NLANGTAG_DLLIMPLEMENTATION -D_GLIBCXX_HAS_GTHREADS \
-I$t/liblangtag -I/src/include -I/src/i18nlangtag/inc -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -c tag251.cxx -o tag251.o
list=$w/LinkTarget/Library/libi18nlangtag.so.objectlist
grep -Fq "$obj" "$list"
sed "s|$obj|$PWD/tag251.o|" "$list" >tag251.list
if [[ $# != 0 ]]; then
    PYTHONPATH="$recipe" STRICT=1 SST251_LOCAL_CALLS=1 python3 - <<'PY'
from pathlib import Path
out = Path.cwd()
import desktop251 as d
n = 'libi18nlangtag.so'
d.logs = out/'logs'
d.logs.mkdir()
d.liblists[n] = out/'tag251.list'
d.flags.append('-Wl,-T,'+str(Path(d.__file__).with_name('readonly-frames251.ld')))
if d.link(n,out,omit={'liblangtag-lo.so.1','libxml2.so.16'}):
    raise RuntimeError((d.logs/n).read_text()[-1000:])
PY
    sparc-sun-solaris2.7-strip --strip-unneeded libi18nlangtag.so
fi
