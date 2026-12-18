#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
dir=/tmp/desktop251-local/lazy-ui
mkdir -p "$dir"
cp /src/configmgr/source/*.{hxx,cxx} "$dir/"
python3 lazy-ui251.py "$dir"
flags+=(-UVCL_DLLIMPLEMENTATION -I/src/configmgr/inc -I/src/configmgr/source)
printf '%s\n' $(cat "$w/LinkTarget/Library/libconfigmgrlo.so.objectlist") | sed "s|.*/|$dir/|" > "$dir/objects"
printf '%q ' sparc-sun-solaris2.7-g++ "${flags[@]}" -c > "$dir/compile"
echo '"${1%.o}.cxx" -o "$1"' >> "$dir/compile"
xargs -P 3 -n 1 bash "$dir/compile" < "$dir/objects"
tr '\n' ' ' < "$dir/objects" > lazy-ui251.list
LAZY_UI251=1 SERVICE_ADVICE251=1 python3 module-advice251.py
