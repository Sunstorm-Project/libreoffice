#!/bin/bash
# Build native copies of the same generated reader and manager. No SPARC emulation.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
trial=$(cd "$1/trial" && pwd)
program=$(cd "$2" && pwd)
mkdir "$3"
cd "$3"
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
python3 - "$trial" "$program" "$m" >queries <<'PY'
from pathlib import Path
import runpy,struct,sys
trial,p,m=map(Path,sys.argv[1:])
ops=runpy.run_path(str(m/'registry-layout251.py'))
for n,path in enumerate(['types.rdb','types/offapi.rdb','types/oovbaapi.rdb']):
    tables=ops['directories']((p/path).read_bytes())
    for key,(_,entries) in tables.items():
        for name,_,_ in entries:
            print(n,b'.'.join((*key,name)).decode('ascii'))
def u(n):
    return struct.pack('<I',n)
def s(text):
    return u(len(text))+text
def emit(tag,payload,name=b'Probe'):
    body=b'UNOIDL\xff\0'+u(16)+u(1)+u(24)+u(25+len(name))+name+b'\0'+payload
    Path(tag).write_bytes(body)
emit('first',b'\x45'+u(2)+s(b'alpha.One')+u(1)+s(b'first')+s(b'beta.Two')+u(0)*5)
emit('second',b'\5'+u(0)*4)
emit('miss',b'\5'+u(0)*4,b'Other')
emit('other',b'\6'+s(b'alpha.One'))
emit('name',b'\5'+u(1)+s(b'bad name'))
emit('truncated',b'\5'+u(2)+u(3))
emit('annotations',b'\x45'+u(1)+s(b'alpha.One')+u(1))
emit('offset',b'\5'+u(1)+u(0xffffffff))
emit('count',b'\5'+u(0xffffffff))
emit('kind',b'\x1f')
emit('tail',b'\5'+u(0))
source=(trial/'reader.cxx').read_text()
for marker,word in [('    assert(offset != nullptr);\n    sal_uInt32 len = read32(*offset);','strings'),
                    ('    assert(file.is());\n    int v = file->read8(offset);\n    int type = v & 0x3F;', 'entities')]:
    if source.count(marker)!=1:raise ValueError(marker)
    source=source.replace(marker,'    ++::'+word+'251;\n'+marker)
Path('measure.cxx').write_text('unsigned long strings251, entities251;\n'+source)
PY
c++ -std=c++20 -O1 -g -Wall -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 \
    -DLIBO_INTERNAL_ONLY -DLO_DLLIMPLEMENTATION_UNOIDL -fsanitize=address,undefined \
    -fno-omit-frame-pointer -no-pie -I"$trial" -I/src/include -I/tmp/check/config_build \
    -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" -I"$w/UnpackedTarball/boost" \
    -I/src/unoidl/source "$trial/manager.cxx" measure.cxx "$m/check-interface-bases251.cxx" \
    -L"$lib" -l:libuno_salhelpergcc3.so.3 -l:libuno_sal.so.3 -o compare
UBSAN_OPTIONS=halt_on_error=1 ./compare "$program" "$PWD" <queries >results
c++ -std=c++20 -O2 -Wall -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 \
    -DLIBO_INTERNAL_ONLY -DFULL_READER251 -I/src/include -I/tmp/check/config_build \
    -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" -I"$w/UnpackedTarball/boost" \
    "$m/check-interface-bases251.cxx" -L"$lib" -l:libunoidllo.so -l:libuno_salhelpergcc3.so.3 \
    -l:libuno_sal.so.3 -o reference
./reference "$program" "$PWD" <queries >expected
cmp expected results
test "$(wc -l <results)" -eq $(( $(wc -l <queries) + 12 ))
wc -l queries results
