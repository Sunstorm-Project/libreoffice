#!/bin/bash
# Build paired type readers without changing SAL mapping semantics elsewhere.
set -euo pipefail
m=/out/media251
w=/tmp/check/workdir
# Match the configured Library_unoidl compiler settings.
flags=(-mcpu=v7 -mtune=cypress -Os -DCPPU_ENV=gcc3 -DNDEBUG -DOSL_DEBUG_LEVEL=0
 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64
 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -DLO_DLLIMPLEMENTATION_UNOIDL
 -fvisibility=hidden -fno-common -fstack-protector-strong -fvisibility-inlines-hidden
 -fPIC -std=c++20 -O2 -fexceptions -fno-enforce-eh-specs -DLIBO_INTERNAL_ONLY
 -I/src/include -I/usr/local/include -I/tmp/check/config_host -I"$w/YaccTarget/unoidl/source" -I/src/unoidl/source)
dir=$(mktemp -d /tmp/registry251.XXXXXXXX)
echo "$dir"
cd /tmp/check
name=libunoidllo.so
original=$w/CxxObject/unoidl/source/unoidlprovider.o
list=$w/LinkTarget/Library/$name.objectlist
src=/src/unoidl/source/unoidlprovider.cxx
test "$(grep -c 'osl_File_MapFlag_RandomAccess' "$src")" = 1
grep -Fq 'handle, &address, size, 0, osl_File_MapFlag_RandomAccess);' "$src"
grep -Fq "$original" "$list"
sed -n '/^cc=/,/^done$/p' "$m/uno251.sh" |
 sed 's/^for name in .*/for name in libunoidllo.so; do/;s|@workdir/LinkTarget/Library/"$name".objectlist|@"$trial/list"|;s|-o "$o/$name"|-o "$trial/$name"|' > "$dir/link.sh"
grep -Fq '@"$trial/list"' "$dir/link.sh"
grep -Fq ' -o "$trial/$name"' "$dir/link.sh"
for v in staged control demand; do
 trial=$dir/$v
 mkdir "$trial"
 cp "$list" "$trial/list"
 if test "$v" != staged; then
   cp "$src" "$trial/unoidlprovider.cxx"
   if test "$v" = demand; then
     sed -i 's/osl_File_MapFlag_RandomAccess/0/' "$trial/unoidlprovider.cxx"
   fi
   sparc-sun-solaris2.7-g++ "${flags[@]}" -c "$trial/unoidlprovider.cxx" -o "$trial/provider.o"
   sed -i "s|$original|$trial/provider.o|" "$trial/list"
 fi
 (source "$dir/link.sh")
 sparc-sun-solaris2.7-strip --strip-unneeded "$trial/$name"
 readelf -W --dyn-syms "$trial/$name" | awk '$1 ~ /^[0-9]+:/ && $5!="LOCAL" { print $4,$5,$6,($7=="UND"?"U":"D"),$8,($4=="OBJECT"?$3:"-") }' | LC_ALL=C sort > "$trial/symbols"
 readelf -d "$trial/$name" | grep -E 'SONAME|NEEDED' > "$trial/deps"
 cmp "$dir/staged/symbols" "$trial/symbols"
 cmp "$dir/staged/deps" "$trial/deps"
 sha256sum "$trial/$name"
 stat -c %s "$trial/$name"
done
cmp "$dir/staged/$name" "$dir/control/$name"
