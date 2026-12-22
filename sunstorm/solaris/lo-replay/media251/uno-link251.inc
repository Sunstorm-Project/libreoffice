# SPDX-License-Identifier: MPL-2.0
# Source from the configured cross build. Keep the version scripts,
# ordered dependencies and platform libraries common to all UNO links.
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
m=/out/media251
o=$m/combined
crt() { "$cc" -print-file-name="$1.o"; }
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait)
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc)

link_uno251() {
 local name=$1 list=$2 output=$3 runtime=$4 f needed
 local -a opts
 shift 4
 opts=()
 case $name in
 libuno_salhelper*) opts+=(-Wl,--version-script=/src/salhelper/source/gcc3.map);;
 libuno_cppu.so*) opts+=(-Wl,--version-script=/src/cppu/util/cppu.map);;
 libuno_purp*) opts+=(-Wl,--version-script=/src/cppu/util/uno_purpenvhelpergcc3.map);;
 libuno_cppuhelper*) opts+=(-Wl,--version-script=/src/cppuhelper/source/gcc3.map workdir/LinkTarget/StaticLibrary/libfindsofficepath.a);;
 esac
 needed=$(sparc-sun-solaris2.7-readelf -d instdir/program/"$name"|sed -n 's/.*NEEDED.*\[\(.*\)\].*/\1/p')
 for f in $needed; do
   if [[ -e $o/$f && $f != libstdc++.so.6 && $f != libsolcompat.so.1 ]]; then opts+=("$o/$f");fi
 done
 "$cc" "${link[@]}" -shared -Wl,-soname,"$name",-z,defs,-z,text "$@" \
     "$(crt crti)" "$(crt crtbeginS)" "@$list" "${opts[@]}" \
     "$runtime" "${deps[@]:1}" "$(crt crtendS)" "$(crt crtn)" -o "$output"
}
