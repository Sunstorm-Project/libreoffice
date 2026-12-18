#!/bin/ksh
set -eu
umask 077
ulimit -c 0
base=/mnt/libreoffice/program
d=/var/tmp/curl251.$$
mkdir "$d"
cd "$d"
export SST251_CURL_TRACE=1
LD_LIBRARY_PATH=/mnt /mnt/curl-check251 missing
export LD_LIBRARY_PATH="$base:/usr/openwin/lib"
. "$base/start-prng.sh"
for mode in direct demand; do
    echo "$mode"
    if test "$mode" = direct; then
        LD_PRELOAD=libsolcompat.so.1 /mnt/curl-direct251
    else
        /mnt/curl-check251
    fi
done
