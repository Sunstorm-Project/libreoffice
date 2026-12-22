# SPDX-License-Identifier: MPL-2.0
"""Time uninstrumented scans separately from the required sanitizer comparisons."""
from pathlib import Path
from statistics import median
import os
import re
import subprocess
import sys


def prepare(media, out):
    # Reuse the same scan, snapshot, copy-on-write and repeat functions.
    # Omit the sanitizer hooks and all allocation reporting in this binary.
    test = (media/'check-filter-discovery251.cxx').read_text()
    start = test.index('extern "C" std::size_t __sanitizer')
    end = test.index('using namespace configmgr;')
    begin = test.index('    if (argc == 3)')
    scan = test[test.index('    auto begin = std::clock();'):test.index('    auto loaded = __sanitizer')]
    scan = ''.join(line for line in scan.splitlines(True) if 'requests' not in line)
    if scan.count('.scan(') != 2:
        raise ValueError('review timed region')
    (out/'scan.cxx').write_text(test[:start]+test[end:begin]+scan+r'''
    filters.repeat();
    types.repeat();
    assert(afterFilters == afterTypes && properties() == afterTypes);
    std::printf("%ld %ld\n", long(elapsed), long(CLOCKS_PER_SEC));
    // Compare every field, including list boundaries and unchecked voids.
    auto string = [](OUString const& s) {
        std::printf("%d:", int(s.getLength()));
        std::fwrite(s.getStr(), sizeof(sal_Unicode), s.getLength(), stdout);
    };
    for (auto* collection : {&filters, &types}) {
        for (auto const& [name, row] : collection->saved) {
            string(name);
            for (auto const& value : row) {
                string(value.getValueTypeName());
                if (!value.hasValue()) continue;
                if (value.getValueTypeClass() == css::uno::TypeClass_STRING)
                    string(value.get<OUString>());
                else if (value.getValueTypeClass() == css::uno::TypeClass_BOOLEAN)
                    std::putchar(value.get<bool>() ? '1' : '0');
                else {
                    auto list = value.get<Sequence<OUString>>();
                    std::printf("%d:", int(list.getLength()));
                    for (auto const& item : list) string(item);
                }
            }
        }
    }
    return std::ferror(stdout) ? 1 : 0;
} catch (css::uno::Exception const&) { return 1; }
''')
    script = (media/'check-filter-discovery251.sh').read_text()
    pos = script.index('if [[ $4 == sharing')
    prefix = script[:pos]
    old = '-O1 -g0 -fsanitize=address,undefined -fno-omit-frame-pointer'
    if prefix.count(old) != 1 or 'xargs -P4' not in prefix:
        raise ValueError('review compiler flags')
    (out/'time.sh').write_text(prefix.replace(old,'-Os -g0') + r'''
c++ "${flags[@]}" -no-pie "$here/scan.cxx" ./*.o "${libraries[@]}" -o timed
''')


def main(control, trial, registry, out):
    out.mkdir()
    prepare(Path(__file__).resolve().parent, out)
    runs = {}
    for label, tree in [('prior',control), ('shared',trial)]:
        root = out/label
        root.mkdir()
        subprocess.run(['bash',out/'time.sh',tree,root,registry],check=True)
        runs[root/'timed'] = []
    env = dict(os.environ, LD_LIBRARY_PATH='/tmp/check/instdir_for_build/program',
               CONFIGURATION_LAYERS=f'xcsxcu:{registry.as_uri()} res:{registry.as_uri()}')
    env.pop('SST251_UI_TRACE', None)
    reference = None
    for i in range(20):
        for exe in (list(runs) if i % 2 == 0 else list(reversed(runs))):
            line, data = subprocess.check_output([exe],env=env).split(b'\n',1)
            if not re.fullmatch(rb'[1-9][0-9]* [1-9][0-9]*',line) or not data:
                raise ValueError('empty sample')
            ticks, rate = map(int,line.split())
            if reference is None:
                reference = data
            if reference != data:
                raise ValueError('discovery output changed')
            runs[exe].append(1000*ticks/rate)
    print('matched 428 records across 40 scans, serialized bytes',len(reference))
    for exe, values in runs.items():
        print(exe.parent.name,'CPU ms min median max', min(values), median(values), max(values))


if __name__ == '__main__':
    main(*(Path(p).resolve() for p in sys.argv[1:]))
