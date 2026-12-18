set -eu
f=/src/external/liborcus/ExternalProject_liborcus.mk
if ! grep -q 'lboost_filesystem -lzlib' "$f"; then
 sed -i 's/-lboost_iostreams -lboost_filesystem$/-lboost_iostreams -lboost_filesystem -lzlib/' "$f"
fi
grep -q 'lboost_filesystem -lzlib' "$f"
