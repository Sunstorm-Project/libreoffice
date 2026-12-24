# SPDX-License-Identifier: MPL-2.0
"""Reconcile launch-source rows with independent core-traffic reports."""
from collections import Counter
import csv
from pathlib import Path
import sys


def rows(path, header):
    with path.open() as stream:
        data = csv.reader(stream, delimiter='\t')
        if next(data) != header.split():
            raise ValueError(path)
        yield from data


def check(source, sections, objects):
    observed = Counter()
    for interval, repeat, shared, app, kind, name, size in rows(
            source, 'interval repeat shared app kind source bytes'):
        if kind != 'file':
            observed[kind, app, name] += int(size)
    for kind, path, omit in (('section', sections, '.text'), ('text', objects, '[outside]')):
        reference = Counter()
        for app, phase, event, name, size in rows(path, 'app phase type name bytes'):
            if event == 'repeat' and name != omit:
                reference[kind, app, name.split('/objects/')[-1]] += int(size)
        actual = Counter({k: v for k, v in observed.items() if k[0] == kind})
        if not actual or actual != +reference:
            raise ValueError(('repeat mismatch', kind, actual-reference, reference-actual))
        print('Verified', len(actual), kind, 'totals')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
