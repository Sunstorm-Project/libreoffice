#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Use the four class-RTTI members from the compiler that linked the desktop.
# Never import exception handling, allocation or general C++ library code.
set -euo pipefail
prior=$(cd "$1" && pwd)
control=$(cd "$2" && pwd)
frames=$(cd "$3" && pwd)/readonly-frames251.ld
dest=$PWD
cc=sparc-sun-solaris2.7-gcc
cxx=sparc-sun-solaris2.7-g++
ar=sparc-sun-solaris2.7-ar
nm=sparc-sun-solaris2.7-nm
crt() { "$cc" -print-file-name="$1.o"; }
u=/tmp/lo-sdk251/usr
o=/tmp/desktop251-local/lib
archive=$("$cxx" -print-file-name=libsupc++.a)
members=(class_type_info.o si_class_type_info.o vmi_class_type_info.o tinfo.o)
mkdir inputs
(cd inputs; "$ar" x "$archive" "${members[@]}"; sha256sum "${members[@]}" >members.sha256)
"$nm" -g --defined-only inputs/*.o >defined.txt
python3 - "$control/maps/libsofficeapp.so.map" "$prior/body" <<'PY'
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
cd /tmp/check
for mode in control trial;do
    out=$dest/$mode
    mkdir "$out"
    flags=$control/maps/libsofficeapp.so.map
    extra=()
    if [[ $mode == trial ]];then
        flags=$dest/trial.map
        extra=("${members[@]/#/$dest/inputs/}")
    fi
    "$cc" -mcpu=v7 -nostdlib -Wl,-z,defs,-z,text,--eh-frame-hdr -no-pie \
        -Wl,-E,--gc-sections,--wrap=main,--wrap=soffice_main,--wrap=_Unwind_Resume \
        -Wl,-T,"$frames",--section-ordering-file="$prior/order.ld",--version-script="$flags" \
        -L"$u/lib" -L"$u/openwin/lib" -Wl,-rpath-link,"$u/lib:$u/openwin/lib:$o" \
        $(cat /out/media251/mutex/wrap.flags) -Wl,--wrap=sem_trywait \
        "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" -Wl,-u,sst_pool_anchor "$prior/pool.o" \
        "$prior/entry.o" "$prior/bind.o" @workdir/LinkTarget/Executable/soffice.bin.objectlist \
        "${extra[@]}" "@$prior/body" "$prior/libsofficeapp.so" "$(crt crtend)" "$(crt crtn)" \
        -Wl,-Map="$out/exec.map" -o "$out/exec"
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$out/soffice.bin" "$out/exec"
    sha256sum "$out/soffice.bin"
    if [[ $mode == control ]];then cmp "$out/soffice.bin" "$prior/soffice.bin";fi
done
cp "$prior/libsofficeapp.so" "$dest/trial/"
