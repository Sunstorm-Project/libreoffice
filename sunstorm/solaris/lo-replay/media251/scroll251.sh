#!/bin/ksh
set -eu
cd /var/tmp
umask 077
export SST251_SAMPLE_1S=1 PIPE251=1
case "$1" in
 writer) ext=odt ;;
 calc) ext=ods ;;
 *) exit 2 ;;
esac
case "$2" in
 x) export SST251_XSCROLL=1 ;;
 base) ;;
 *) exit 2 ;;
esac
tag="$1-$2"
cp "/mnt/strip-$1.$ext" "$tag.$ext"
chmod 600 "$tag.$ext"
/bin/ksh /mnt/office-run.sh reopen "/var/tmp/$tag.$ext" &
pid=$!
wait "$pid"
cd "lo251.$pid"
uuencode process.log "$tag.txt" >/dev/cua/a
awk '/^scroll/ || ($1=="large" && $5>=500000)' log > large.log
uuencode large.log "$tag.log" >/dev/cua/a
