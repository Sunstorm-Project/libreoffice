# SPDX-License-Identifier: MPL-2.0
"""Check offsets, cross-editor separation and optional six-launch evidence."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'shared-reads251.py'))
summarize, predict = ops['summarize'], ops['predict']
prefix = ops['prefix']
calc, writer, draw = ops['apps']
sector = ops['sector']
launches = ops['launches']


def check(value):
    if not value:
        raise ValueError('shared read comparison failed')


def fixtures():
    # Identical offsets in different files never overlap. A sector read
    # only once on each launch is never counted as a reread.
    files = {prefix+'one':{(app, phase, 0):sector*2 for app, phase in launches},
             prefix+'two':{(app, phase, 0):sector for app, phase in launches},
             prefix+'three':{(calc, 'open', 0):sector*3},
             '/usr/lib/example':{(writer, 'reopen', 0):sector*12}}
    total, first, by_app, hist, common, hits = summarize(files)
    check((total, first) == (21*sector, 13*sector))
    check(hist == {6:6*sector, 1:2*sector} and common == {'one':6*sector})
    check(hits == {('one', 0):6, ('three', 0):1})
    check(all(row[-1] == [('one', 0)] for row in predict(by_app, 1)))
    # Changing the held-out editor cannot influence its own selection.
    by_app[draw]['three', 0] += 123*sector
    for app, read, count, selected in predict(by_app, 1):
        if app == draw:
            check(selected == [('one', 0)] and (read, count) == (2*sector, 125*sector))
    for bad in ({}, {prefix+'bad':{(calc, 'open', 1):sector}},
                {prefix+'bad':{(draw, 'reopen', 0):1}}):
        try:
            summarize(bad)
        except ValueError as e:
            check(str(e) != 'missing launch' or not bad)
        else:
            raise ValueError('invalid input accepted')


def verify(blockmap, vm, tree, log):
    files = ops['reuse']['measure'](blockmap, vm, launch_only=True)
    total, first, _, hist, _, hits = summarize(files)
    totals, shared = ops['categories'](files, hits, tree)
    # pressure-curve reports exact MiB values. It segments ELF directly
    # and computes the byte union independently of our sector counters.
    rows = {row[0]:row[1:] for row in map(str.split, log.read_text().splitlines()) if row}
    check([total, total-first] == [float(v)*ops['mib'] for v in rows['launch']])
    check(set(totals) == {'code', 'lookup', 'rodata', 'other'})
    for key in totals:
        check(totals[key] == float(rows[key][1])*ops['mib'])
    check(sum(shared.values()) == hist[6])
    print('Launch, repeated and four section totals matched', vm.name)


if __name__ == '__main__':
    fixtures()
    print('Sector identity, input checks and held-out selection passed')
    if len(sys.argv) > 1:
        verify(*map(Path, sys.argv[1:]))
