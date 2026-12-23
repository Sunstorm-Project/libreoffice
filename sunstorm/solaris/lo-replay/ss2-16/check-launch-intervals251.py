# SPDX-License-Identifier: MPL-2.0
"""Exercise launch boundaries and reconcile each launch with existing reports."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
tool = runpy.run_path(str(here/'launch-intervals251.py'))
Launch, prefix, sector = (tool[k] for k in ('Launch', 'prefix', 'sector'))


def synthetic():
    launch = Launch('writer')
    package, editor, menu = launch.files
    core = prefix+'program/soffice.bin'
    for f, offset in ((core, 0), (core, sector), (package, 0), (core, 0),
                      (core, 0), (editor, 0), (package, 0), (menu, 0),
                      (editor, 0), (menu, 0)):
        launch.record((f, offset), 0, sector)
    launch.record('swap', 0, 4096)
    launch.record(('/usr/lib/foo', 0), 0, 1024)
    rows = launch.finish()
    assert [r['first']//sector for r in rows] == [2, 1, 1, 1]
    assert [r['return']//sector for r in rows] == [0, 1, 1, 1]
    assert [r['within']//sector for r in rows] == [0, 1, 0, 1]
    assert rows[1]['core_repeat'] == 2*sector
    assert rows[3]['editor_repeat'] == rows[3]['other_repeat'] == sector
    assert rows[3]['guest'] == 3*sector+5120 and rows[3]['swap'] == 4096
    for action in (lambda obj: obj.finish(), lambda obj: obj.record((editor, 0), 0, sector),
                   lambda obj: obj.record((package, 0), 0, 1),
                   lambda obj: obj.record((core, 1), 0, sector)):
        try:
            action(Launch('writer'))
        except ValueError:
            continue
        raise AssertionError('accepted invalid launch')


def check(blockmap, vm):
    data = tool['measure'](blockmap, vm)
    costs = runpy.run_path(str(here/'compare-cost251.py'))['measure'](vm, blockmap)
    sizes = tool['reuse']['measure'](blockmap, vm, launch_only=True)
    first = Counter()
    for name, counts in sizes.items():
        if name.startswith(prefix):
            for a, p, _ in counts:
                first[a+'-'+p] += sector
    for tag, rows in data.items():
        reads = costs[tag][0]
        total = sum(rows, Counter())
        assert total['guest'] == sum(reads.values()), tag
        assert total['swap'] == reads['[swap]'], tag
        assert total['installed'] == sum(v for k, v in reads.items() if k.startswith(prefix)), tag
        assert total['first'] == first[tag], tag
        for row in rows:
            repeat = row['installed']-row['first']
            assert repeat == row['return']+row['within'], tag
            assert repeat == row['editor_repeat']+row['core_repeat']+row['other_repeat'], tag
    print('Verified', len(data), 'launches in', vm)


if __name__ == '__main__':
    synthetic()
    check(*map(Path, sys.argv[1:]))
