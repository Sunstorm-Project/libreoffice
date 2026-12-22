#!/bin/bash
# Native Linux. Use a private copy of the same Fontconfig sources configured
# for the host, a matching pristine build and a separate empty output folder.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
host=$(cd "$1" && pwd)
inputs=$(cd "$2" && pwd)
out=$PWD
name=libfontconfig-lo.so.1.16.1
mkdir pristine candidate rules
cp "$host/src/.libs/$name" pristine/$name
cc -std=gnu11 -I"$host" -Wall -Wextra -Werror "$here/check-installed-fonts251.c" \
    "$out/pristine/$name" -ldl -o probe
cc -fPIC -shared -Wall -Wextra -Werror "$here/font-rules251.c" -lexpat -Wl,-z,defs \
    -o rules/libsstfontrules.so
cp "$here/font-rules251.h" "$host/src/"
cp "$inputs/trial/"{fccache,fcxml}.c "$host/src/"
touch "$host/src/"{fccache,fcxml}.c
make -j3 -C "$host/src" libfontconfig.la EXPAT_LIBS= >host.log 2>&1 || { tail -20 host.log;exit 1; }
cp "$host/src/.libs/$name" candidate/$name
if nm -D candidate/"$name" | grep -E ' U XML_';then exit 1;fi
export SST251_UI_TRACE=1 HOME="$out"
LD_LIBRARY_PATH="$out/pristine" ./probe "$inputs/fonts.conf" normal "$inputs/fc_local.conf" >old.txt 2>old.log
LD_LIBRARY_PATH="$out/candidate:$out/rules" ./probe "$inputs/fonts.conf" normal "$inputs/fc_local.conf" >new.txt 2>new.log
cmp old.txt new.txt
LD_LIBRARY_PATH="$out/candidate" ./probe "$inputs/fonts.conf" missing "$inputs/fc_local.conf" >missing.txt 2>missing.log
for f in new.log missing.log;do
    test "$(grep -cx 'fontdirs251 installed' "$f")" = 3
    test "$(grep -cx 'fontdirs251 local' "$f")" = 3
    test "$(grep -cx 'fontdirs251 xml' "$f")" = 6
done
test "$(grep -c 'font rules provider:' missing.log)" = 6
grep -Fx /tmp/a new.txt
grep -Fx /tmp/c new.txt
grep -F 'line 1:' new.log
echo 'directory list, local alias and bitmap rules, edited, override, broken XML, missing provider and unload passed'
