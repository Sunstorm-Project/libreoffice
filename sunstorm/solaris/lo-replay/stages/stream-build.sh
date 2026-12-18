set -eu
cd /tmp/check
s=/src/comphelper/source/streaming/memorystream.cxx
l=instdir/program/libcomphelper.so
d=$(mktemp -d)
echo "$d"
cp -p "$s" "$d/source"
cp -p "$l" "$d/orig"
o=workdir/CxxObject/comphelper/source/streaming/memorystream.o
cp -p "$o" "$d/object"
trap 'cp -p "$d/source" "$s"; cp -p "$d/object" "$o"; cp -p "$d/orig" "$l"; cmp "$d/orig" "$l" && echo restored' EXIT
sed 's/maData.reserve(1 \* 1024 \* 1024);/maData.reserve(16 * 1024);/' "$d/source" >"$s"
grep 'maData.reserve(16 ' "$s"
bash /out/make.sh WITH_GSSAPI= Library_comphelper >"$d/build.log" 2>&1 || { tail -10 "$d/build.log"|cut -c1-155;exit 1; }
! cmp -s "$d/orig" "$l" || exit 1
sha256sum "$l" "$d/orig"
gzip -nc "$l" >/out/stages/stream.gz
