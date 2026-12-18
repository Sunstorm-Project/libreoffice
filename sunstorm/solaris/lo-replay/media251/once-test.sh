#!/bin/ksh
ulimit -c 0
cd /mnt
export LD_LIBRARY_PATH=/mnt/libreoffice/program:/usr/openwin/lib LC_ALL=C
for f in /mnt/libreoffice/program/libicuuc.so.78 /mnt/fixed251.so; do
 echo "$f"
 /mnt/once251 "$f"
 echo status=$?
done
