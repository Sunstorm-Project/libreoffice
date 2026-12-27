#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Use the active private IDL reader objects and ordered helper without
# adding either optional provider to the standard dependency graph.
set -euo pipefail
if [[ $# != 8 ]]; then
    echo "Usage: $0 SHARED_RUNTIME_DIR READER_DIR HELPER_DIR NEW_DIR COMMANDS SERVICE_DIR QUERY_DIR PROGRAM" >&2
    exit 2
fi
m=$(cd "$(dirname "$0")" && pwd)
provider=$(realpath "$1/libstdc++.so.6")
reader=$(realpath "$2")
helper=$(realpath "$3")
dest=$(realpath "$4")
python3 -IB "$m/helper-build251.py" "$5" "$helper" "$6" "$7" "$reader" "$dest" "$8"
mkdir "$dest/baseline"
original=$helper
cd /tmp/check
source "$m/registry-link251.inc"
out=$dest
python3 "$m/registry-providers251.py" /src "$out"
registry_flags251
registry_plugins251
cmp "$dest/api.o" "$helper/api.o"
out=$dest/prefix
mkdir "$out"
python3 -IB "$m/registry-prefix251.py" "$reader/reader.cxx" "$out/reader.cxx"
registry_flags251
flags=(-I"$reader" "${flags[@]}")
compile reader "$out/reader.cxx"
for mode in control unwind shared; do
    out=$dest/$mode
    mkdir "$out"
    cp "$reader"/{manager,reader}.o "$dest"/*.o "$out/"
    registry_flags251
    if [[ $mode != control ]]; then
        deps[0]=$provider
        link+=(-Wl,--wrap=_Unwind_Resume)
    fi
    if [[ $mode == shared ]]; then
        link+=(-Wl,-T,"$m/readonly-frames251.ld")
    fi
    if [[ $mode == control ]]; then
        # Reproduce the ordered pre-overlay helper before changing the
        # input objects used for all three exception runtime links.
        build libunoidllo.so "$out"/{manager,reader}.o
        cmp "$reader/libunoidllo.so" "$out/libunoidllo.so"
        registry_helper251
        cmp "$original/libuno_cppuhelpergcc3.so.3" "$out/libuno_cppuhelpergcc3.so.3"
        mv "$out"/{libunoidllo.so,libuno_cppuhelpergcc3.so.3} "$dest/baseline/"
        helper=$dest
    fi
    cp "$dest/prefix/reader.o" "$out/"
    registry_link251
done
