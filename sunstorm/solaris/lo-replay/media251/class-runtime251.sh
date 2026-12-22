#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Use the four class-RTTI members from the compiler that linked the desktop.
# Never import exception handling, allocation or general C++ library code.
set -euo pipefail
if [[ $# != 3 ]]; then
    echo "Usage: $0 PROFILE SDK_USR SERVICES_RDB" >&2
    exit 2
fi
recipe=$(cd "$(dirname "$0")" && pwd)
profile=$(cd "$1" && pwd)
u=$(cd "$2" && pwd)
o=$profile/lib
frames=$recipe/readonly-frames251.ld
dest=$PWD
source "$recipe/desktop-link251.sh"
ar=sparc-sun-solaris2.7-ar
nm=sparc-sun-solaris2.7-nm
mkdir inputs
python3 "$recipe/desktop-inputs251.py" prepare "$profile" "$u" "$dest"
python3 "$recipe/resident-core251.py" "$3" --bindings "$dest"
desktop_adapter "$dest"
sparc-sun-solaris2.7-strip --strip-unneeded libsofficeapp.so
(cd "$profile"; sparc-sun-solaris2.7-as -32 -Av7 --fatal-warnings -o "$dest/pool.o" "$recipe/data-pool251.s")
pool_args=(-Wl,-u,sst_pool_anchor "$dest/pool.o")

archive=$("$cxx" -print-file-name=libsupc++.a)
members=(class_type_info.o si_class_type_info.o vmi_class_type_info.o tinfo.o)
(cd inputs; "$ar" x "$archive" "${members[@]}"; sha256sum "${members[@]}" >members.sha256)
"$nm" -g --defined-only inputs/*.o >defined.txt
python3 - "$profile/visibility.map" "$dest/body" <<'PY'
from pathlib import Path
import sys
mapping,body=map(Path,sys.argv[1:])
names=set()
tables=set()
classes=('N10__cxxabiv117__class_type_infoE','N10__cxxabiv120__si_class_type_infoE',
         'N10__cxxabiv121__vmi_class_type_infoE','St9type_info')
for row in Path('defined.txt').read_text().splitlines():
    if not row or row.endswith(':'):continue
    _,kind,name=row.split()
    if kind=='V':
        tables.add(name)
    elif kind=='T' and name.startswith(('_ZN10__cxxabiv1','_ZNK10__cxxabiv1',
                                      '_ZNSt9type_info','_ZNKSt9type_info')):
        names.add(name)
    elif (kind,name)!=('W','__sparc_get_pc_thunk.l7'):
        raise ValueError(row)
if tables!={'_ZT'+k+cls for cls in classes for k in 'IVS'} or len(names)!=27:
    raise ValueError((tables,len(names)))
s=mapping.read_text()
if not s.startswith('{ local:\n') or any(('  '+n+';') in s for n in tables):
    raise ValueError('review visibility control')
Path('trial.map').write_text(s[:9]+''.join('  '+n+';\n' for n in sorted(names))+s[9:])
if any(x.endswith(('libsupc++.a','/class_type_info.o','/si_class_type_info.o',
                  '/vmi_class_type_info.o','/tinfo.o')) for x in body.read_text().split()):
    raise ValueError('duplicate class runtime input')
PY
for mode in control trial;do
    out=$dest/$mode
    mkdir "$out"
    flags=$profile/visibility.map
    class_args=()
    if [[ $mode == trial ]];then
        flags=$dest/trial.map
        class_args=("${members[@]/#/$dest/inputs/}")
    fi
    # Preserve the profile's unspecialized control and verify the ordered
    # constructor and destructor sequences before using either new link.
    old=$dest/before/$mode
    mkdir -p "$old"
    desktop_binary "$dest" "$flags" "$profile/main.o" -Wl,-Map="$old/exec.map" -o "$old/exec"
    if [[ $mode == control ]];then
        sparc-sun-solaris2.7-strip --strip-unneeded -o "$old/soffice.bin" "$old/exec"
        cp "$dest/libsofficeapp.so" "$old/"
        (cd "$dest/before"; sha256sum --strict -c "$profile/control.sha256")
    fi
    python3 "$recipe/stream-init251.py" prepare "$old/exec.map" "$out/streams.ld"
    desktop_binary "$dest" "$flags" "$profile/main.o" -Wl,-T,"$out/streams.ld" \
        -Wl,-Map="$out/exec.map" -o "$out/exec"
    python3 "$recipe/stream-init251.py" verify "$old/exec" "$old/exec.map" "$out/exec" "$out/exec.map"
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$out/soffice.bin" "$out/exec"
    cp "$dest/libsofficeapp.so" "$out/"
done
python3 "$recipe/class-map251.py" "$dest"
sha256sum trial/soffice.bin
