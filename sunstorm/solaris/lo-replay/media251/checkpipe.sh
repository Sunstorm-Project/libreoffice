#!/bin/ksh
umask 077
ulimit -c 0
d=/var/tmp/pipecheck.$$
mkdir "$d" || exit 1
cd "$d" || exit 1
base=/mnt/libreoffice/program
export LC_ALL=C LD_LIBRARY_PATH="$base:/usr/openwin/lib"
. "$base/start-prng.sh"
for lib in "$base" /mnt/pipewake; do
 echo "$lib"
 LD_LIBRARY_PATH="$lib:$base:/usr/openwin/lib" /mnt/pipecheck &
 child=$!
 seconds=0
 while kill -0 "$child" 2>/dev/null; do
    if test "$seconds" -ge 45; then
        echo "external timeout after 45 seconds"
        kill -9 "$child"
        break
    fi
    sleep 1
    seconds=$((seconds + 1))
 done
 wait "$child"
 echo status=$?
done
