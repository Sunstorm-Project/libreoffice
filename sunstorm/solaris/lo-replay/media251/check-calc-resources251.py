# SPDX-License-Identifier: MPL-2.0
"""Compare the packed Calc message directory with the compiler's original arrays."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

header, trial = map(Path, sys.argv[1:])
original = header.read_text()
recipe = runpy.run_path(str(Path(__file__).with_name('calc-resources251.py')))
packed = recipe['generate'](recipe['read'](original))
if trial.read_text().count(packed) != 1:
    raise ValueError('wrong generated catalogue')
for action in (lambda: recipe['read'](original.replace('NC_("','UNKNOWN_("',1)),
               lambda: recipe['pool']([], 'bad', ['"'+'x'*65536+'"'], True)):
    try:
        action()
    except ValueError:
        continue
    raise AssertionError('invalid resource accepted')
keys = re.findall(r'^const TranslateId (\w+)\[', original, re.M)
if not keys:
    raise ValueError('missing arrays')
cpp = '''
#include <cstdint>
#include <cassert>
#include <cstring>
#include <iterator>
#include <cstdio>
using sal_uInt16 = uint16_t;
struct TranslateId {
    const char* context;
    const char8_t* message;
    constexpr TranslateId(const char* c, const char8_t* m): context(c), message(m) {}
};
namespace original {
''' + original.replace('#pragma once','') + '\n}\n' + packed + '''
size_t total;
template<size_t N> void check(const TranslateId (&a)[N], Resources251 b) {
    assert(N == b.count && b.first == total);
    for(size_t i=0; i<N; ++i) {
        assert(!strcmp(a[i].context,b[i].context));
        assert(!strcmp((const char*)a[i].message,(const char*)b[i].message));
        ++total;
    }
}
int main() {
''' + ''.join(f'check(original::{k},{k});\n' for k in keys) + '''
    assert(total == std::size(ids251));
    printf("%zu exact translation pairs\\n",total);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'compare'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',binary],
                   input=cpp.replace('#include <unotools/resmgr.hxx>',''),text=True,check=True)
    subprocess.run([binary],check=True)
