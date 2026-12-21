"""Repack contiguous SPARC text selectors across adjacent 4 KiB pages."""
from collections import defaultdict
from pathlib import Path
import runpy
import sys

tools = runpy.run_path(str(Path(__file__).with_name('phase-groups251.py')))


def repack(rows, active, script, parity):
    # Alternating pairs make each page independent within a pass.
    pairs = defaultdict(set)
    for key in rows:
        for p in tools['spans'](*key):
            pairs[(p-parity)//2*2+parity].add(key)
    gain = 0
    for page, keys in sorted(pairs.items()):
        mid = (page+1)*4096
        movable = sorted(k for k in keys if k in active and k[0] >= mid-4096
                         and sum(k) <= mid+4096)
        # Find the continuous run touching both pages. Never shift padding,
        # unselected functions, script directives or partially covered rows.
        pivot = next((i for i,k in enumerate(movable) if sum(k) > mid), None)
        if pivot is None:
            continue
        lo = hi = pivot
        def adjacent(i):
            a,b = movable[i:i+2]
            return sum(a) == b[0] and active[a]+1 == active[b]
        while lo > 0 and pivot-lo < 14 and adjacent(lo-1):
            lo -= 1
        while hi+1 < len(movable) and hi-pivot < 14 and adjacent(hi):
            hi += 1
        group = movable[lo:hi+1]
        if group[0][0] >= mid or len(group) < 2:
            continue
        start, stop = group[0][0], sum(group[-1])
        left = right = 0
        fixed = keys.difference(group)
        if any(k[0] < stop and sum(k) > start for k in fixed):
            continue
        for k in fixed:
            if k[0] < mid:
                left |= rows[k]
            if sum(k) > mid:
                right |= rows[k]

        def shared(order):
            pos, a, b = start, left, right
            for k in order:
                if pos < mid:
                    a |= rows[k]
                pos += k[1]
                if pos > mid:
                    b |= rows[k]
            return a & b

        before = shared(group)
        if not before or before == left & right:
            continue
        best, score = None, 0
        for i in range(pivot-lo+1):
            for j in range(max(i+1,pivot-lo),len(group)):
                # Exchange endpoints or rotate either one through the run.
                for sub in ([group[j]]+group[i+1:j]+[group[i]],
                            group[i+1:j+1]+[group[i]], [group[j]]+group[i:j]):
                    order = group[:i]+sub+group[j+1:]
                    after = shared(order)
                    if after & ~before:
                        continue
                    saved = (before ^ after).bit_count()
                    if saved > score:
                        best, score = order, saved
        if best is None:
            continue
        gain += score
        first = active[group[0]]
        moved = [(k[1], rows.pop(k), script[active.pop(k)]) for k in best]
        pos = start
        for i,(size,mask,line) in enumerate(moved, first):
            rows[pos,size] = mask
            active[pos,size] = i
            script[i] = line
            pos += size
        if pos != stop:
            raise ValueError('changed interval extent')
    return gain


def combined(rows, active, script, cycle):
    gain = 0
    for parity in (0,1)*3:
        gain += repack(rows, active, script, parity)
    for width in (8,12,16,20,24,24,24,24):
        delta = tools['exchange'](rows, active, script, width)
        gain += delta
        if not delta and width == 24:
            break
    return gain


if __name__ == '__main__':
    tools['run'](*map(Path, sys.argv[1:]), planner=combined, passes=range(1,4))
