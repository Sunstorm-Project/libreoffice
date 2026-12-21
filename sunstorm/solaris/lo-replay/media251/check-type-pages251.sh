#!/bin/bash
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "$1/trial" && pwd)
before=$(cd "$2" && pwd)
after=$(cd "$3" && pwd)
mkdir "$4"
cd "$4"
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
python3 "$m/type-pages251.py" "$trial/reader.cxx" >meter.cxx
c++ -std=c++20 -O1 -g -Wall -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 \
    -DLIBO_INTERNAL_ONLY -DLO_DLLIMPLEMENTATION_UNOIDL -fsanitize=address,undefined \
    -fno-omit-frame-pointer -no-pie -I"$trial" -I/src/include -I/tmp/check/config_build \
    -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" -I"$w/UnpackedTarball/boost" \
    -I/src/unoidl/source "$trial/manager.cxx" meter.cxx \
    -L"$lib" -l:libuno_salhelpergcc3.so.3 -l:libuno_sal.so.3 -o meter
export UBSAN_OPTIONS=halt_on_error=1
for file in types.rdb types/offapi.rdb;do
    python3 - "$m" "$before/$file" "$after/$file" >queries <<'PY'
from pathlib import Path
import sys,runpy
m,old,new=map(Path,sys.argv[1:])
read=runpy.run_path(str(m/'registry-layout251.py'))['directories']
def names(path):
    return [b'.'.join((*key,n)) for key,(_,entries) in read(path.read_bytes()).items()
            for n,_,_ in entries]
rows=names(old)
if not rows or rows!=names(new):raise ValueError('different directory entries')
for name in rows:print(name.decode('ascii'))
PY
    ./meter "$before/$file" <queries >"${file##*/}.before"
    ./meter "$after/$file" <queries >"${file##*/}.after"
done
python3 "$m/check-type-pages251.py" .
