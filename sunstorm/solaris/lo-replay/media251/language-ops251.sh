#!/bin/bash
# Run from a private workspace with the ordered core and Calc input directories.
set -euo pipefail
base=$1
calc=$2
[[ $base == /* && $calc == /* ]]
args=()
while read -r unit; do args+=(-W "/src/$unit.cxx"); done < <(
    python3 -c 'import runpy; print(*runpy.run_path("language-ops251.py")["units"], sep="\n")')
for lib in $(cat /tmp/desktop251-local/stock251/members) libsclo.so; do
    args+=(-o "/tmp/check/workdir/Headers/Library/$lib")
done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do
    args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build")
done
bash /out/make.sh -n verbose=t "${args[@]}" Library_tl Library_svl Library_sfx Library_i18nutil Library_sc >commands 2>make.log
python3 language-ops251.py "$base" "$calc"
cc=sparc-sun-solaris2.7-gcc
crt() { "$cc" -print-file-name="$1.o"; }
u=/tmp/lo-sdk251/usr
o=/tmp/desktop251-local/lib
echo '{ global: sst_language_v1; local: *; };' >language.map
"$cc" -mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" \
    -shared -Wl,-soname,libsstlanguage.so,-z,defs,-z,text,--version-script=language.map \
    "$(crt crti)" "$(crt crtbeginS)" provider.o "$o"/{libicui18n.so.78,libicuuc.so.78} \
    "$o"/{libuno_sal.so.3,libstdc++.so.6,libsolcompat.so.1} \
    -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc \
    "$(crt crtendS)" "$(crt crtn)" -o libsstlanguage.so
sparc-sun-solaris2.7-strip --strip-unneeded libsstlanguage.so
