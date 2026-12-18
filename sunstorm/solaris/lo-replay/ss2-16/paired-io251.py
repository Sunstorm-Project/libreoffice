"""Summarize UFS checkpoints in a paired-ufs251.sh run, including live samples.
Host sampling intervals include automation waits. Never use them as application
latencies. Counters include all guest processes, UFS metadata, and swap.
"""
import sys
from itertools import groupby
from pathlib import Path

def read_samples(path):
    previous = None
    for line in path.read_text().splitlines(keepends=True):
        if not line.endswith('\n'):
            break
        label, stamp, *fields = line.split()
        values = tuple(map(int, fields))
        if len(values) != 8 or any(values[4:]):
            raise ValueError('Expected one system disk and no CD: ' + label)
        row = (float(stamp), *values[:4])
        if previous and any(new < old for old, new in zip(previous, row)):
            raise ValueError('Counters moved backwards: ' + label)
        previous = row
        yield label, row

def summarize(path):
    last = None
    print(path, 'interval_s read_MiB write_MiB reads writes')
    for label, samples in groupby(read_samples(path), key=lambda s: s[0]):
        rows = [r for _, r in samples]
        first = last or rows[0]
        last = rows[-1]
        delta = [b-a for a, b in zip(first, last)]
        print(label, f'{delta[0]:.1f}', f'{delta[1]/1048576:.2f}',
              f'{delta[2]/1048576:.2f}', *delta[3:])

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        summarize(Path(arg))
