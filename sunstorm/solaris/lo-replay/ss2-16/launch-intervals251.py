# SPDX-License-Identifier: MPL-2.0
"""Divide SS2 launch reads at first disk fetches of known installation files.

These landmarks describe disk order including read-ahead. They do not
indicate when a service initialized or which code requested the bytes.
"""
from collections import Counter
from pathlib import Path
import runpy
import sys

shared = runpy.run_path(str(Path(__file__).with_name('shared-reads251.py')))
reuse, prefix, sector = (shared[k] for k in ('reuse', 'prefix', 'sector'))
intervals = ('initial', 'package', 'editor', 'menu')
columns = ('guest', 'swap', 'installed', 'first', 'within', 'return',
           'core_repeat', 'editor_repeat', 'other_repeat')


def markers(app):
    lib = {'calc': 'sc', 'writer': 'sw', 'draw': 'sd'}[app]
    return (prefix+'program/libpackage2.so', prefix+'program/lib'+lib+'lo.so',
            prefix+'share/config/soffice.cfg/modules/s'+app+'/menubar/menubar.xml')


class Launch:
    def __init__(self, app):
        self.files = markers(app)
        self.index = 0
        self.last = {}
        self.rows = [Counter() for _ in intervals]

    def record(self, kind, start, size):
        installed = isinstance(kind, tuple) and kind[0].startswith(prefix)
        if installed:
            name, offset = kind
            if min(start, offset) < 0 or start % sector or offset % sector or size != sector:
                raise ValueError(('partial sector', kind, start, size))
            if name in self.files:
                target = self.files.index(name)+1
                if target > self.index+1:
                    raise ValueError(('unexpected landmark order', name))
                self.index = max(self.index, target)
        row = self.rows[self.index]
        row['guest'] += size
        if kind == 'swap':
            row['swap'] += size
        if not installed:
            return
        row['installed'] += size
        previous = self.last.get(kind)
        self.last[kind] = self.index
        if previous is None:
            row['first'] += size
            return
        reason = 'within' if previous == self.index else 'return'
        row[reason] += size
        if name in (prefix+'program/soffice.bin', prefix+'program/libsofficeapp.so'):
            row['core_repeat'] += size
        elif name == self.files[1]:
            row['editor_repeat'] += size
        else:
            row['other_repeat'] += size
        return reason

    def finish(self):
        if self.index != len(self.files):
            raise ValueError(('missing landmark', self.files[self.index]))
        return self.rows


def measure(blockmap, vm, *, on_repeat=None):
    launches = {a+'-'+p: Launch(a) for a, p in shared['launches']}

    def record(tag, kind, start, size):
        if tag in launches:
            launch = launches[tag]
            reason = launch.record(kind, start, size)
            if reason and on_repeat is not None:
                on_repeat(tag, launch.index, reason, kind, size)

    reuse['traffic']['report'](vm, reuse['sector_ranges'](blockmap), shared['apps'],
                               False, emit=False, on_span=record)
    return {tag: launch.finish() for tag, launch in launches.items()}


def report(data):
    print('launch interval', *(name+'_B' for name in columns))
    combined = [Counter() for _ in intervals]
    for tag, rows in data.items():
        for label, row, total in zip(intervals, rows, combined):
            print(tag, label, *(row[k] for k in columns))
            total.update(row)
    for label, row in zip(intervals, combined):
        print('total', label, *(row[k] for k in columns))


if __name__ == '__main__':
    blockmap, vm = map(Path, sys.argv[1:])
    report(measure(blockmap, vm))
