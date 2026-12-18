#!/bin/ksh
set -eu
umask 077
d=/var/tmp/lonative.$$
mkdir "$d"
base=$(pwd)
cd "$d"
export LD_LIBRARY_PATH="$base/files:$base/locks:/usr/openwin/lib"
failed=0
for test in native/check locks/test-rw251 files/filetest; do
 echo "$test"
 "$base/$test" || failed=1
done
echo "failed=$failed"
exit "$failed"
