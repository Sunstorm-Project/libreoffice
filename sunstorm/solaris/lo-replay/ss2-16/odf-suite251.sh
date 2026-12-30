#!/bin/ksh
# SPDX-License-Identifier: MPL-2.0
# Run from a CDE terminal on private, untimed media.
set -eu
umask 077
ulimit -c 0
cd /var/tmp
case ${1-} in
    native|features251.odt|drawing251.od[tsg]|streams251.od[tsg]) ;;
    *) exit 2 ;;
esac
name=$1
exec 3>/dev/cua/a
echo "fixture251 begin $name" >&3
trap 'echo "fixture251 failed $name" >&3' 0
if test "$name" = native; then
    LD_LIBRARY_PATH=/usr/openwin/lib:/usr/dt/lib /mnt/checks251/check-native-font251 >&3 2>&1
else
    source=/mnt/checks251/$name
    dir=/var/tmp/fixtures251.$$
    mkdir "$dir"
    cp "$source" "$dir/$name"
    chmod 600 "$dir/$name"
    SST251_XSCROLL=1 SST251_PARENT_VMSTAT=1 SST251_PHASE_MARKS=1 SST251_PROVIDER_MAPS=0 \
        /bin/ksh /mnt/office-run.sh reopen "$dir/$name" &
    pid=$!
    wait "$pid" || { tail "/var/tmp/lo251.$pid/log" >&3; exit 1; }
    test -s "$dir/$name"
    result=0
    cmp -s "$source" "$dir/$name" || result=$?
    test "$result" = 1
    uuencode "$dir/$name" "$name" >&3
fi
echo "fixture251 done $name" >&3
trap - 0
