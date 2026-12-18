#!/bin/bash
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
trial=$(mktemp -d /tmp/pdf-profile251.XXXXXXXX)
export trial
echo "$trial"
cd "$trial"
cp "$m/pdf-profile251.hxx" .
python3 "$m/pdf-profile251.py" "$trial/pdfwriter_impl.cxx"
args=(-W /src/vcl/source/pdf/pdfwriter_impl.cxx)
for lib in $(cat /tmp/desktop251-local/stock251/members); do args+=(-o "/tmp/check/workdir/Headers/Library/$lib"); done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build"); done
bash /out/make.sh -n verbose=t "${args[@]}" Library_vcl >commands 2>make.err
python3 - <<'PY'
from pathlib import Path
import subprocess as sp, shlex
unit='vcl/source/pdf/pdfwriter_impl'
source=unit+'.cxx'
line,=[l for l in Path('commands').read_text().splitlines() if ' -c $S/'+source+' ' in l]
args=shlex.split(line[line.index('sparc-sun-solaris2.7-g++ '):].replace('$S/','/src/').replace('$W/','/tmp/check/workdir/').replace('$B/','/tmp/check/').replace('$I/','/tmp/check/instdir/'))
assert '-fPIC' in args and not any(i in args for i in ('&&','-MF','-MMD','-MD'))
old='/tmp/check/workdir/CxxObject/'+unit+'.o'
assert args[args.index('-o')+1]==old
args[args.index('-o')+1]=str(Path.cwd()/'profile.o')
args[args.index('/src/'+source)]=str(Path.cwd()/'pdfwriter_impl.cxx')
args.insert(1,'-I/src/vcl/source/pdf')
sp.run(args,cwd='/src',check=True)
Path('changes.tsv').write_text(old+'\t'+str(Path.cwd()/'profile.o')+'\n')
PY
