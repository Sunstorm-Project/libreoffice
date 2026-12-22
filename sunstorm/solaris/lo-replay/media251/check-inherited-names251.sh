#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
media=$(cd "$(dirname "$0")" && pwd)
types=$(realpath "$1")
mkdir "$2"
cd "$2"
w=/tmp/check/workdir
lib=/tmp/check/instdir_for_build/program
api=$w/UnoApiHeadersTarget/udkapi/comprehensive
src=/src/cppu/source/typelib
export LD_LIBRARY_PATH=$lib
export UBSAN_OPTIONS=halt_on_error=1
python3 -IB - "$api" <<'PY'
from pathlib import Path
import sys
src = Path(sys.argv[1])
headers = [f.relative_to(src) for f in sorted(src.rglob('*.hpp'))
           if 'return new ::css::uno::Type(' in f.read_text()]
assert len(headers) == 337
with open('interfaces.hxx', 'w') as includes, open('visit.inc', 'w') as calls:
    for f in headers:
        print(f'#include <{f}>', file=includes)
        name = '::' + '::'.join(f.with_suffix('').parts)
        if f.stem in ('Defaulted', 'Ambiguous', 'Optional', 'Pair'):
            name += '<sal_Int32, rtl::OUString>' if f.stem == 'Pair' else '<sal_Int32>'
        print(f'        show(cppu::UnoType<{name}>::get());', file=calls)
PY
cat >>visit.inc <<'CPP'
        // Inherit the flattened array of a diamond. Then reuse a known
        // owner with an alternate parent of equal size and a different one.
        auto derived = [](rtl::OUString const& owner, css::uno::Type const& type, int count) {
            auto* parent = type.getTypeLibType();
            typelib_InterfaceTypeDescription* td = nullptr;
            typelib_typedescription_newMIInterface(&td, owner.pData, 0, 0, 0, 0, 0,
                                                   1, &parent, 0, nullptr);
            assert(td && td->nAllMembers == count && td->nMembers == 0);
            std::cout << "derived";
            list(td->nAllMembers, td->ppAllMembers);
            std::cout << '\n';
            typelib_typedescription_release(&td->aBase);
        };
        derived(rtl::OUString("test.Child"), cppu::UnoType<css::io::XPipe>::get(), 11);
        rtl::OUString owner("com.sun.star.container.XNameContainer");
        derived(owner, cppu::UnoType<css::container::XSet>::get(), 9);
        derived(owner, cppu::UnoType<css::lang::XComponent>::get(), 6);
CPP
flags=(-std=c++20 -O0 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie
       -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY
       -I. -I/src/include -I/tmp/check/config_build -I"$api" -I"$w/UnpackedTarball/boost"
       -iquote "$media" -iquote "$types" -iquote "$src")
c++ "${flags[@]}" -c "$media/check-helper-literals251.cxx" -o check.o
# GCC sanitizer instrumentation rejects the constant OUString array in
# this unmodified file. Keep both sanitizers on the code under test.
c++ "${flags[@]}" -fno-sanitize=all -DCPPU_DLLIMPLEMENTATION -c "$src/static_types.cxx" -o static.o
for mode in original trial; do
    path=$src
    if [[ $mode == trial ]]; then path=$types; fi
    c++ "${flags[@]}" -DCPPU_DLLIMPLEMENTATION "$path/typelib.cxx" static.o \
        check.o -L"$lib" -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -o "$mode"
    "./$mode" >"$mode.txt" 2>"$mode.stats" || { head -30 "$mode.stats"; exit 1; }
    cat "$mode.stats"
    split -n l/2 "$mode.txt" "$mode."
    cmp "$mode.aa" "$mode.ab"
done
cmp original.txt trial.txt
test "$(grep -c '^interface ' trial.aa)" = 222
test "$(grep -c '^member ' trial.aa)" = 592
test "$(grep -c '^value ' trial.aa)" = 115
test "$(head -1 trial.stats | cut -d' ' -f1)" -gt "$(head -1 original.stats | cut -d' ' -f1)"
python3 -IB - "$types/inherited-names251.hxx" <<'PY'
from pathlib import Path
import re, sys
generated = re.findall(r'w\d+\{u"([^"]+:@[^"]+)"\}', Path(sys.argv[1]).read_text())
original = Path('original.aa').read_text().split()
assert len(generated) == len(set(generated)) == 144
assert set(generated) <= set(original)
def stats(name):
    return [int(n) for n in re.findall(r'\d+', Path(name+'.stats').read_text().splitlines()[0])]
a, b = stats('original'), stats('trial')
assert b[0]-a[0] == len(generated) and b[1]-a[1] == sum(10+2*len(s) for s in generated)
print(len(generated), 'inherited names matched,', b[1]-a[1], 'bytes of string data')
PY
