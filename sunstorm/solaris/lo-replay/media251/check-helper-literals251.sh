#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
media=$(cd "$(dirname "$0")" && pwd)
overlay=$(realpath "$1")
mkdir "$2"
cd "$2"
w=/tmp/check/workdir
lib=/tmp/check/instdir_for_build/program
api=$w/UnoApiHeadersTarget/udkapi/comprehensive
export LD_LIBRARY_PATH=$lib
export UBSAN_OPTIONS=halt_on_error=1
python3 -IB - "$api" "$overlay" <<'PY'
from pathlib import Path
import sys
src, trial = map(Path, sys.argv[1:])
headers = [f.relative_to(src) for f in sorted(src.rglob('*.hpp'))
           if 'return new ::css::uno::Type(' in f.read_text()]
assert len(headers) == 337
assert set(headers) == {f.relative_to(trial) for f in trial.rglob('*.hpp')}
with open('interfaces.hxx', 'w') as includes, open('visit.inc', 'w') as calls:
    for f in headers:
        assert (trial/f).is_file()
        print(f'#include <{f}>', file=includes)
        name = '::' + '::'.join(f.with_suffix('').parts)
        if f.stem in ('Defaulted', 'Ambiguous', 'Optional', 'Pair'):
            name += '<sal_Int32, rtl::OUString>' if f.stem == 'Pair' else '<sal_Int32>'
        print(f'        show(cppu::UnoType<{name}>::get());', file=calls)
PY
for mode in original trial; do
    includes=()
    if [[ $mode == trial ]]; then includes+=(-I"$overlay"); fi
    c++ -std=c++20 -O0 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie \
        -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY \
        -I. -I/src/include -I/tmp/check/config_build "${includes[@]}" -I"$api" \
        -I"$w/UnpackedTarball/boost" "$media/check-helper-literals251.cxx" \
        -L"$lib" -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -o "$mode"
    "./$mode" >"$mode.txt" 2>"$mode.stats" || { cat "$mode.stats"; exit 1; }
    cat "$mode.stats"
    split -n l/2 "$mode.txt" "$mode."
    cmp "$mode.aa" "$mode.ab"
done
cmp original.txt trial.txt
test "$(grep -c '^interface ' trial.aa)" = 222
test "$(grep -c '^member ' trial.aa)" = 592
test "$(grep -c '^value ' trial.aa)" = 115
test "$(head -1 trial.stats | cut -d' ' -f1)" -gt "$(head -1 original.stats | cut -d' ' -f1)"
echo "337 types and 592 direct members matched on first and repeated access"
