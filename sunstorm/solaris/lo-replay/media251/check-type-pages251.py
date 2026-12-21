# SPDX-License-Identifier: MPL-2.0
"""Confirm interface and general lookup coverage, and compare 4 KiB ranges."""
from pathlib import Path
import sys


def read(path):
    queries = {}
    for row in path.read_text().splitlines():
        kind, key, *pages = row.split()
        if kind not in ('B','F') or not pages or (kind,key) in queries:
            raise ValueError(row)
        queries[kind,key] = set(map(int,pages))
    return queries


def metrics(rows, kind):
    parts = [v for (k,_),v in rows.items() if k == kind]
    return len(parts), len(set.union(*parts)), sum(map(len,parts)), max(map(len,parts))


def compare(root):
    for file in ('types.rdb','offapi.rdb'):
        before, after = [read(root/(file+'.'+side)) for side in ('before','after')]
        if before.keys() != after.keys():
            raise ValueError(file)
        if {key for k,key in before if k == 'B'} - {key for k,key in before if k == 'F'}:
            raise ValueError('missing full lookup')
        for k in ('B','F'):
            a,b = metrics(before,k),metrics(after,k)
            print(file,k,'count, distinct, sum, max',a,b,flush=True)
            if b[1] > a[1] or b[2] >= a[2] or b[3] > a[3]:
                raise ValueError('regression in '+file+' '+k)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
