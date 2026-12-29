#!/bin/bash
# Run in the native build environment. Only produce standard UNOIDL files.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
input=$(cd "$1" && pwd)
case $# in
    2) writer=( "$m/type-layout251.py" /src/unoidl/source/unoidl-write.cxx ) ;;
    3) writer=( "$m/type-consumers251.py" /src/unoidl/source/unoidl-write.cxx "$(realpath "$3")" ) ;;
    *) exit 2 ;;
esac
mkdir "$2"
cd "$2"
export LD_LIBRARY_PATH=/tmp/check/instdir_for_build/program
plain=/tmp/check/instdir_for_build/sdk/bin/unoidl-write
w=/tmp/check/workdir_for_build
python3 "${writer[@]}" >ordered.cxx
c++ -std=c++20 -O2 -Wall -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 \
    -DLIBO_INTERNAL_ONLY -I/src/include -I/tmp/check/config_build \
    -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" -I"$w/UnpackedTarball/boost" \
    ordered.cxx -L"$LD_LIBRARY_PATH" -l:libunoidllo.so -l:libuno_salhelpergcc3.so.3 \
    -l:libuno_sal.so.3 -o ordered
mkdir -p out/types
for file in types.rdb types/offapi.rdb; do
    "$plain" "$input/$file" "$PWD/control.rdb"
    cmp "$input/$file" control.rdb
    ./ordered "$input/$file" "$PWD/out/$file"
    "$plain" "$PWD/out/$file" "$PWD/roundtrip.rdb"
    cmp "$input/$file" roundtrip.rdb
    ./ordered "$PWD/out/$file" "$PWD/repeated.rdb"
    cmp "out/$file" repeated.rdb
    wc -c "$input/$file" "out/$file"
done
(cd "$input" && sha256sum types.rdb types/offapi.rdb) >out/input.sha256
(cd out && sha256sum types.rdb types/offapi.rdb) >out/output.sha256
cat out/input.sha256 out/output.sha256
