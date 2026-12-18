#!/bin/bash
set -euo pipefail
o=/out/media251
cd "$o/cairo251"
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
w=/tmp/check/workdir
p=/tmp/check/instdir/program
t=$w/UnpackedTarball
c=$o/combined
mapfile -t wrap < "$o/mutex/wrap.flags"
begin=("$($cc -print-file-name=crti.o)" "$($cc -print-file-name=crtbeginS.o)")
end=("$($cc -print-file-name=crtendS.o)" "$($cc -print-file-name=crtn.o)")
link=(-mcpu=v7 -shared -nostdlib -Wl,-z,defs,--as-needed -L"$u/lib" -L"$u/openwin/lib" -Wl,-rpath-link,"$c:$u/lib:$u/openwin/lib:$p" "${wrap[@]}")
"$cc" "${link[@]}" "${begin[@]}" -Wl,-soname,libXrender.so.1 -o libXrender.so.1 /tmp/xr/libXrender-0.9.7/src/.libs/*.o "$c/libx251.so" -lX11 "$c/libsolcompat.so.1" -lc -lgcc "${end[@]}"
. ./deps.inc
b=$t/cairo/builddir
read -ra objs <<<"$(sed -n 's/^build src\/libcairo-lo.so.2.11804.4: c_LINKER //p' "$b/build.ninja"|cut -d'|' -f1)"
test "${#objs[@]}" -gt 50
echo "Cairo objects: ${#objs[@]}"
"$cc" "${link[@]}" "${begin[@]}" -Wl,-soname,libcairo-lo.so.2,-Bsymbolic-functions -o libcairo-lo.so.2 "${objs[@]/#/$b/}" -Wl,--start-group -lpthread -lm -ldl "$w/LinkTarget/StaticLibrary/libzlib.a" "$w/LinkTarget/StaticLibrary/liblibpng.a" ./libfontconfig-lo.so.1.16.1 "$t/freetype/instdir/lib/libfreetype.a" "$c/libx251.so" -lX11 -lXext ./libXrender.so.1 ./libpixman-1.so.0 "$c/libsolcompat.so.1" -lthread -lc -lgcc -Wl,--end-group "${end[@]}"
for f in liblcms2.so.2 libpixman-1.so.0 libfontconfig-lo.so.1.16.1 libXrender.so.1 libcairo-lo.so.2;do
    old="$p/$f"
    if [[ "$f" == libXrender.so.1 ]];then old="$o/extra/$f";fi
    symbols() { sparc-sun-solaris2.7-nm -D --defined-only "$1"|awk '{print $2,$3}'|LC_ALL=C sort; }
    symbols "$old" >"$f.old"
    symbols "$f" >"$f.new"
    diff -u "$f.old" "$f.new"
    echo "Matching exports $f $(wc -l <"$f.new")"
    sparc-sun-solaris2.7-readelf -d "$f" >"$f.dynamic"
    grep -E 'NEEDED|INIT|FINI|SONAME' "$f.dynamic"
    if grep -E 'librt\.so|TEXTREL|RPATH|RUNPATH|VERNEED|VERSYM' "$f.dynamic"; then exit 2; fi
    sparc-sun-solaris2.7-readelf -V "$f"
done
