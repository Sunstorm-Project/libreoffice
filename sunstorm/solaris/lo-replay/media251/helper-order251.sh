#!/bin/bash
# Rebuild the private helper from the same object list as uno251.sh.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
profile=${SST251_HELPER_PROFILE:?}
out=$(mktemp -d /tmp/helper251.XXXXXXXX)
echo "$out"
cd /tmp/check
name=libuno_cppuhelpergcc3.so.3
o=${SST251_LIBS:-/out/media251/combined}
u=/tmp/lo-sdk251/usr
cc=sparc-sun-solaris2.7-gcc
crt() { "$cc" -print-file-name="$1.o"; }
original=workdir/LinkTarget/Library/$name.objectlist
cp "$original" "$out/base"
args=()
for f in $(cat "$out/base"); do
    case "$f" in
        /tmp/check/workdir/CxxObject/cppuhelper/source/*.o)
            unit=${f#/tmp/check/workdir/CxxObject/}
            args+=(-W "/src/${unit%.o}.cxx");;
        *) echo "unexpected helper input $f" >&2; exit 1;;
    esac
done
for f in workdir/Headers/Library/*; do args+=(-o "$PWD/$f"); done
for f in workdir/ExternalProject/*; do args+=(-o "$PWD/$f/build"); done
BUILDDIR=$PWD make -f /src/Makefile.gbuild -j3 nodep=1 -n verbose=t "${args[@]}" Library_cppuhelper >"$out/commands" 2>"$out/make.log"
python3 - "$out" <<'PY'
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shlex, subprocess, sys
out = Path(sys.argv[1])
lines = (out/'commands').read_text().splitlines()
def build(obj):
    stem = obj.removeprefix('/tmp/check/workdir/CxxObject/')[:-2]
    cmd, = [line for line in lines if ' -c $S/'+stem+'.cxx ' in line]
    cmd = cmd[cmd.index('sparc-sun-solaris2.7-g++ '):]
    for old, new in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                     ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(old,new)
    args = shlex.split(cmd)
    i = args.index('-o')+1
    if args[i] != obj or '-fPIC' not in args or set(args) & {'&&','-MF','-MMD','-MD'}:
        raise ValueError(stem)
    path = out/Path(obj).name
    args[i] = str(path)
    with path.with_suffix('.log').open('w') as log:
        subprocess.run([*args,'-ffunction-sections'],cwd='/src',stdout=log,stderr=log,check=True)
    return obj, path
with ThreadPoolExecutor(3) as pool:
    rows = list(pool.map(build,(out/'base').read_text().split()))
(out/'changes.tsv').write_text(''.join(f'{old}\t{new}\n' for old,new in rows))
(out/'split').write_text(' '.join(str(new) for _,new in rows)+'\n')
PY
python3 "$recipes/block-order251.py" "$o/$name" "$profile" "$out/changes.tsv" >"$out/executed.ld"
echo '.text : {' >"$out/order.ld"
cat "$out/executed.ld" >>"$out/order.ld"
echo '}' >>"$out/order.ld"
python3 "$recipes/data-order251.py" "$o/$name" "$profile" "$out/changes.tsv" >>"$out/order.ld"
deps=()
for f in $(sparc-sun-solaris2.7-readelf -d instdir/program/"$name"|sed -n 's/.*NEEDED.*\[\(.*\)\].*/\1/p'); do
    if [[ -e $o/$f && $f != libstdc++.so.6 && $f != libsolcompat.so.1 ]]; then deps+=("$o/$f"); fi
done
flags=()
for mode in base split; do
    if [[ $mode == split ]]; then flags+=("-Wl,--section-ordering-file=$out/order.ld"); fi
    "$cc" -mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" \
      $(cat /out/media251/mutex/wrap.flags) -Wl,--wrap=sem_trywait -shared -Wl,-soname,"$name",-z,defs,-z,text \
      "${flags[@]}" "$(crt crti)" "$(crt crtbeginS)" @"$out/$mode" \
      -Wl,--version-script=/src/cppuhelper/source/gcc3.map workdir/LinkTarget/StaticLibrary/libfindsofficepath.a \
      "${deps[@]}" "$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc \
      "$(crt crtendS)" "$(crt crtn)" -o "$out/$mode.so"
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$out/$mode.stripped" "$out/$mode.so"
done
cmp "$out/base.stripped" "${SST251_CONTROL:?}"
python3 - "$recipes" "$out" <<'PY'
from pathlib import Path
import runpy,sys
recipes,out=map(Path,sys.argv[1:])
contract=runpy.run_path(str(recipes/'module-private251.py'))['contract']
if contract(out/'base.stripped') != contract(out/'split.stripped'):
    raise ValueError('helper ABI changed')
print('verified', (out/'base.stripped').stat().st_size, (out/'split.stripped').stat().st_size)
PY
