#!/bin/bash
# Reuse prepared pipewake inputs and validate against the installed control.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
if [[ -n ${SST251_STRING_WORK:-} ]]; then
    trial=$SST251_STRING_WORK
    [[ $trial == /* ]]
    mkdir "$trial"
else
    trial=$(mktemp -d /tmp/strings251.XXXXXXXX)
fi
echo "$trial"
cd /tmp/check
m=${SST251_MEDIA:-/out/media251}
o=${SST251_LIBS:-$m/combined}
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
args=()
units=(strimp string ustring strbuf ustrbuf)
case ${SST251_SIZED_BUFFERS:-0} in
    0) ;;
    1) units+=(bootstrap uri) ;;
    *) exit 2 ;;
esac
for unit in "${units[@]}"; do
    args+=(-W "/src/sal/rtl/$unit.cxx")
done
args+=(-W /src/sal/osl/unx/file.cxx -W /src/sal/osl/unx/file_url.cxx)
for lib in $(cat /tmp/desktop251-local/stock251/members) libuno_sal.so.3; do
    args+=(-o "/tmp/check/workdir/Headers/Library/$lib")
done
for f in /tmp/check/workdir/ExternalProject/*; do args+=(-o "$f/build"); done
if [[ -n ${SST251_STRING_COMMANDS:-} ]]; then
    cp "$SST251_STRING_COMMANDS" "$trial/commands"
else
    BUILDDIR=$PWD make -f /src/Makefile.gbuild -j3 nodep=1 -n verbose=t "${args[@]}" Library_sal >"$trial/commands" 2>"$trial/make.log"
fi
cp "$recipes/string-pages251.hxx" "$trial/"
if [[ -n ${SST251_STRING_TRACE_HELPER:-} ]]; then
    test -s "$SST251_STRING_TRACE_HELPER"
    cp "$recipes/string-events251.hxx" "$trial/"
fi
cd "$trial"
if [[ ${SST251_SIZED_BUFFERS:-0} == 1 ]]; then
    python3 "$recipes/string-capacity251.py" /src/sal/rtl
fi
python3 "$recipes/file-buffer251.py" /src/sal/osl/unx/file.cxx
python3 "$recipes/file-url251.py" /src/sal/osl/unx/file_url.cxx
python3 - "${units[@]}" file file_url <<'PY'
from pathlib import Path
import os, shlex, subprocess, sys
p = Path('/src/sal/rtl/strimp.cxx')
code = p.read_text()
trace = os.environ.get('SST251_STRING_TRACE_HELPER')
if trace:
    code = code.replace('#include "strimp.hxx"', '#include "strimp.hxx"\n#include "string-events251.hxx"')
for name, old, new in [('rtl_allocateString', 'malloc', 'allocate'),
                       ('rtl_freeString', 'free', 'release')]:
    pattern = name+' = '+old+';'
    if code.count(pattern) != 2:
        raise ValueError(pattern)
    code = code.replace(pattern, name+' = sst_strings::'+('tracked_' if trace else '')+new+';')
code = code.replace('#include "strimp.hxx"', '#include "strimp.hxx"\n#include "string-pages251.hxx"')
Path('strimp.cxx').write_text(code)
lines = Path('commands').read_text().splitlines()
objects = Path('/tmp/lo-sdk251/pipewake/list').read_text().split()
for stem in ('pipe', 'socket'):
    if objects.count('/tmp/lo-sdk251/pipewake/'+stem+'.o') != 1:
        raise ValueError('missing Solaris wakeup object '+stem)
for unit in sys.argv[1:]:
    path = 'sal/osl/unx/'+unit if unit in ('file','file_url') else 'sal/rtl/'+unit
    line, = [l for l in lines if ' -c $S/'+path+'.cxx ' in l]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key, value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                       ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key, value)
    args = shlex.split(cmd)
    old = '/tmp/check/workdir/CxxObject/'+path+'.o'
    i = args.index('-o')+1
    if (args[i] != old or objects.count(old) != 1 or '-fPIC' not in args
            or set(args) & {'&&','-MD','-MMD','-MF'}):
        raise ValueError(unit)
    args[i] = str(Path.cwd()/(unit+'.o'))
    objects[objects.index(old)] = args[i]
    if (unit in ('strimp', 'bootstrap', 'uri', 'file', 'file_url')
            or (unit == 'ustring' and os.environ.get('SST251_SIZED_BUFFERS') == '1')):
        args[args.index('/src/'+path+'.cxx')] = str(Path.cwd()/(unit+'.cxx'))
        args.append('-I'+str(Path('/src',path).parent))
    if unit == 'strimp':
        for flag in ('SST251_COMPACT_STRINGS', 'SST251_STRING_STATS', 'SST251_STRING_BANDS'):
            if os.environ.get(flag) == '1':
                args.append('-D'+flag)
        with Path('strimp.cxx').open('a') as source:
            source.write('\nstatic_assert(alignof(rtl_String) <= sst_strings::alignment);\n'
                         'static_assert(alignof(rtl_uString) <= sst_strings::alignment);\n')
    if unit not in ('file', 'file_url'):
        args.append('-Os')
    subprocess.run(args, cwd='/src', check=True)
Path('objects').write_text(' '.join(objects)+'\n')
PY
crt() { "$cc" -print-file-name="$1.o"; }
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait)
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc)
for variant in control candidate; do
    objects=$trial/objects
    if [[ $variant == control ]]; then objects=/tmp/lo-sdk251/pipewake/list; fi
    extra=()
    if [[ $variant == candidate && ${SST251_READONLY_FRAMES:-0} == 1 ]]; then
        extra+=("-Wl,-T,$recipes/readonly-frames251.ld")
    fi
    if [[ $variant == candidate && -n ${SST251_STRING_TRACE_HELPER:-} ]]; then
        deps=("$SST251_STRING_TRACE_HELPER" "${deps[@]}")
    fi
    cmd=("$cc" "${link[@]}" "${extra[@]}" -Wl,--wrap=dlsym -shared -Wl,-soname,libuno_sal.so.3,-z,defs,-z,text,--version-script=/src/sal/util/sal.map \
        "$(crt crti)" "$(crt crtbeginS)" @"$objects" /tmp/check/workdir/LinkTarget/StaticLibrary/libzlib.a \
        "${deps[@]}" "$(crt crtendS)" "$(crt crtn)" -o "$variant.so")
    "${cmd[@]}"
    if [[ $variant == candidate && -n ${SST251_PRIVATE_OUTPUT:-} ]]; then
        test -z "${SST251_STRING_TRACE_HELPER:-}"
        python3 -IB "$recipes/private-unwind251.py" libuno_sal.so.3 "${cmd[@]}"
    fi
    if [[ $variant == candidate ]]; then sparc-sun-solaris2.7-strip --strip-unneeded "$variant.so"; fi
done
cmp control.so "${SST251_CONTROL:?}"
python3 - "$recipes" <<'PY'
from pathlib import Path
import os, runpy, sys
contract = runpy.run_path(str(Path(sys.argv[1])/'module-private251.py'))['contract']
a, b = contract('control.so'), contract('candidate.so')
if os.environ.get('SST251_STRING_TRACE_HELPER'):
    added = [line for line in b[0] if line.endswith('Shared library: [/mnt/heap251.so]')]
    expected = ('sst_string_event251', 'FUNC', 'GLOBAL', 'DEFAULT', True, '')
    if len(added) != 1 or b[1][expected] != 1 or a[1][expected]:
        raise ValueError('diagnostic must import the string event hook and private helper')
    b[0].remove(added[0])
    del b[1][expected]
if a != b:
    raise ValueError((a[0]==b[0],a[1]-b[1],b[1]-a[1]))
for name in ('control.so','candidate.so'):
    print(name, Path(name).stat().st_size)
PY
