#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# In a fresh directory, build the early UNO clients and the local file
# provider with the package's existing private unwinder.
set -euo pipefail
types_only=0
if [[ ${1:-} == --types-only ]]; then
    types_only=1
    shift
fi
if [[ $# != 2 ]];then
    echo "Usage: $0 [--types-only] SHARED_RUNTIME_DIR BASE_PROGRAM_DIR" >&2
    exit 2
fi
base=$(cd "$2" && pwd)
recipes=$(cd "$(dirname "$0")" && pwd)
dest=$PWD
provider=$(cd "$1" && pwd)/libstdc++.so.6
test -s "$provider"
cd /tmp/check
source "$recipes/uno-link251.inc"
mkdir "$dest"/{control,unwind,shared,baseline}
python3 -IB "$recipes/type-directory251.py" "$dest/types"
cppu=libuno_cppu.so.3
link_uno251 "$cppu" "workdir/LinkTarget/Library/$cppu.objectlist" "$dest/baseline/$cppu" "${deps[0]}"
sparc-sun-solaris2.7-strip --strip-unneeded "$dest/baseline/$cppu"
cmp "$base/$cppu" "$dest/baseline/$cppu"
xml=libxmlreaderlo.so
if (( types_only )); then
    names=("$cppu")
else
    names=()
    while read -r name; do names+=("$name"); done <"$recipes/service-unwind251.list"
    python3 -IB "$recipes/xml-reader251.py" "$dest/xml"
    link_uno251 "$xml" "workdir/LinkTarget/Library/$xml.objectlist" "$dest/baseline/$xml" "${deps[0]}"
    sparc-sun-solaris2.7-strip --strip-unneeded "$dest/baseline/$xml"
fi
for mode in control unwind shared;do
    runtime=${deps[0]}
    flags=()
    if [[ $mode != control ]];then
        runtime=$provider
        flags+=(-Wl,--wrap=_Unwind_Resume)
    fi
    if [[ $mode == shared ]];then
        flags+=(-Wl,-T,"$recipes/readonly-frames251.ld")
    fi
    for name in "${names[@]}"; do
        if [[ $name == libucpfile1.so || $name == libicu*.so.78 ]];then continue;fi
        list=workdir/LinkTarget/Library/$name.objectlist
        if [[ $name == "$cppu" ]]; then list=$dest/types/objects; fi
        if [[ $name == "$xml" ]]; then list=$dest/xml/objects; fi
        link_uno251 "$name" "$list" \
            "$dest/$mode/$name" "$runtime" ${flags[@]+"${flags[@]}"}
    done
done
if (( ! types_only )); then
    python3 -B - "$recipes" "$dest" "$provider" <<'PY'
import os
from pathlib import Path
import sys
recipes, dest, provider = map(Path, sys.argv[1:])
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
sys.path.insert(0, str(recipes))
import desktop251 as desk
desk.logs = dest
desk.start = [*desk.start, desk.module_hint(dest, recipes)]
name = 'libucpfile1.so'
for mode in ('control', 'unwind', 'shared'):
    if mode == 'control':
        os.environ.pop('SST251_SHARED_UNWIND', None)
    else:
        os.environ['SST251_SHARED_UNWIND'] = str(provider)
    if mode == 'shared':
        desk.flags = [*desk.flags, '-Wl,-T,'+str(recipes/'readonly-frames251.ld')]
    if desk.link(name, dest/mode):
        raise RuntimeError((desk.logs/name).read_text()[-1500:])
PY
    (cd "$dest" && bash "$recipes/service-icu251.sh" "$(dirname "$provider")" "$base")
fi
for name in "${names[@]}"; do
    if [[ $name == libicu*.so.78 ]];then continue;fi
    for mode in control unwind shared;do
        sparc-sun-solaris2.7-strip --strip-unneeded "$dest/$mode/$name"
    done
done
