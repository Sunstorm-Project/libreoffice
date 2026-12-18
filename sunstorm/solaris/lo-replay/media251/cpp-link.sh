#!/bin/bash
set -eu
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
d=/tmp/lo-sdk251/cxx
o=/out/media251/combined
mkdir -p "$d"; cd "$d"
crt() { "$cc" -print-file-name="$1.o"; }
$cc -mcpu=v7 -nostdlib $(cat /out/media251/mutex/wrap.flags) -shared -Wl,-soname,libstdc++.so.6,-z,defs,-z,text,--eh-frame-hdr -L"$u/lib" "$(crt crti)" "$(crt crtbeginS)" -Wl,--whole-archive "$($cc -print-file-name=libstdc++.a)" -Wl,--no-whole-archive "$o/libsolcompat.so.1" -Wl,-rpath-link,"$u/lib" -lposix4 -lpthread -lthread -lm -lc -lw -lgcc_eh -lgcc "$(crt crtendS)" "$(crt crtn)" -o libstdc++.so.6 >c.log 2>&1 || { head -4 c.log;tail -3 c.log;exit 1; }
sparc-sun-solaris2.7-readelf -d libstdc++.so.6 |grep -E 'NEEDED|TEXTREL'
cp libstdc++.so.6 "$o/"
sparc-sun-solaris2.7-g++ -mcpu=v7 -std=c++20 -Os -D_FILE_OFFSET_BITS=64 -D_REENTRANT -D__EXTENSIONS__ -c /out/media251/native/cxx-test.cxx -o cxx-test.o
$cc -mcpu=v7 -nostdlib $(cat /out/media251/mutex/wrap.flags) -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" cxx-test.o ./libstdc++.so.6 "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -lm -lc -lw -lgcc_eh -lgcc "$(crt crtend)" "$(crt crtn)" -o "$o/cxx-test"
