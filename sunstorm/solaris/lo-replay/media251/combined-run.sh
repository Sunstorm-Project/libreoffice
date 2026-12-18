#!/bin/ksh
set -eu
umask 077
d=/var/tmp/loall.$$
mkdir "$d"
base=$(pwd)/combined
cd "$d"
export LD_LIBRARY_PATH="$base:/usr/openwin/lib" LC_ALL=C
ulimit -c 0
echo "$d"
. "$base/start-prng.sh"
failed=0
for test in check chartest test test7 filetest locale-test ximage-test cxx-test maptest saltest checkuno uretest; do
 echo "$test"
 "$base/$test" || { echo status=$?; failed=1; }
done
echo "failed=$failed"
exit "$failed"
