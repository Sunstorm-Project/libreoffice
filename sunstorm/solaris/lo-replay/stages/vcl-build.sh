set -eu
cd /tmp/check
s=/src/vcl/unx/generic/gdi/cairotextrender.cxx
l=instdir/program/libvcllo.so
d=$(mktemp -d)
echo "$d"
cp -p "$s" "$d/source"
cp -p "$l" "$d/orig"
o=workdir/CxxObject/vcl/unx/generic/gdi/cairotextrender.o
cp -p "$o" "$d/object"
trap 'cp -p "$d/source" "$s"; cp -p "$d/object" "$o"; cp -p "$d/orig" "$l"; cmp "$d/orig" "$l" && echo restored' EXIT
python3 /out/stages/vcl8.py "$s"
diff -u "$d/source" "$s" > /out/stages/vcl8.diff || test $? -eq 1
bash /out/make.sh WITH_GSSAPI= Library_vcl >"$d/build.log" 2>&1 || { tail -10 "$d/build.log"|cut -c1-155;exit 1; }
! cmp -s "$d/orig" "$l" || exit 1
sha256sum "$l" "$d/orig"
gzip -nc "$l" >/out/stages/vcl8.gz
