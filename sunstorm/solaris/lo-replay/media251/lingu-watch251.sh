#!/bin/ksh
# Diagnostic only. Run inside the office process's private profile directory.
set -eu
pid=$1
target=$2
check() {
    kill -0 "$pid" 2>/dev/null || exit 0
    {
        echo "snapshot $1"
        tail -1 process.log
        grep '^lingu251 ' log || :
        /usr/proc/bin/pldd "$pid" | egrep 'liblnglo|libswlo|libsclo|libsdlo|libspelllo|libhyphenlo|liblnthlo|libLanguageToollo|curl' || :
        echo "end snapshot $1"
    } >/dev/cua/a
}
sleep 55
check start
while kill -0 "$pid" 2>/dev/null; do
    if test "$target" -nt process.start; then
        sleep 7
        check save
        break
    fi
    sleep 3
done
