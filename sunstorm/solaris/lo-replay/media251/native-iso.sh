set -eu
test ! -e "$1"
COPYFILE_DISABLE=1 tar --format iso9660 -cf "$1" native/check locks/librw251.so locks/test-rw251 files/file251.so files/filetest run-native.sh
