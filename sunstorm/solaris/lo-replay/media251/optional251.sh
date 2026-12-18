#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
stem=optional
if test "${OPTIONAL_PROBE251:-0}" = 1; then stem=optional-probe; fi
if test "${COMPACT251:-0}" = 1; then test "$stem" = optional; stem=compact; fi
if test "${LEAN_CONFIG251:-0}" = 1; then test "$stem" = compact; stem=lean-config; fi
if [[ ${KEYS251:-0} == 1 ]]; then test "$stem" = lean-config; stem=keys-demand; fi
dir=/tmp/desktop251-local/$stem
mkdir -p "$dir"
cp /src/configmgr/source/*.{hxx,cxx} "$dir/"
python3 lazy-ui251.py "$dir"
if test "${COMPACT251:-0}" = 1; then python3 compact251.py "$dir"; fi
if [[ ${LEAN_CONFIG251:-0} == 1 ]]; then python3 lean-config251.py "$dir"; fi
if test "$stem" = keys-demand; then python3 keys-demand251.py "$dir"; fi
flags+=(-UVCL_DLLIMPLEMENTATION -I/src/configmgr/inc -I/src/configmgr/source)
printf '%s\n' $(cat "$w/LinkTarget/Library/libconfigmgrlo.so.objectlist") | sed "s|.*/|$dir/|" > "$dir/objects"
printf '%q ' sparc-sun-solaris2.7-g++ "${flags[@]}" -c > "$dir/compile"
echo '"${1%.o}.cxx" -o "$1"' >> "$dir/compile"
xargs -P 3 -n 1 bash "$dir/compile" < "$dir/objects"
tr '\n' ' ' < "$dir/objects" > "${stem}251.list"
OPTIONAL251=1 LAZY_UI251=1 SERVICE_ADVICE251=1 python3 module-advice251.py
