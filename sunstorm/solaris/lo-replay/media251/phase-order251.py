"""Group core text input sections by observed SS2 execution phases."""
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys
import re

lib = runpy.run_path(str(Path(__file__).with_name('mapped-order251.py')))


def prepare(elf, link_map, original, trace, target):
    block = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))
    _, headers, names = block['sections'](elf)
    addr, off, length = headers[names.index('.text')][3:6]
    rows = list(lib['layout'](link_map, addr, length))
    starts = [start-addr+off for start, *_ in rows]
    scores = {name: int(mask) for name, mask in
              (line.split() for line in trace.read_text().splitlines())}
    entries = [(name, pos) for name, pos, _ in block['functions'](elf) if name in scores]
    counts = Counter(name for name, _ in entries)
    masks = defaultdict(int)
    for name, pos in entries:
        if counts[name] == 1:
            masks[bisect_right(starts, pos)-1] |= scores[name]
    selectors = [f'{obj}({section})' for _, _, obj, section in rows]
    seen = Counter(selectors)
    lines = original.read_text().splitlines()
    if lines[0] != '.text : {' or lines[-1] != '}' or lines.count('}') != 1:
        raise ValueError('review ordering script')
    active = [i for i in masks if masks[i] and seen[selectors[i]] == 1
              and re.fullmatch(r'[/A-Za-z0-9_.+:\-]+\(\.text[.a-zA-Z0-9_$]*\)', selectors[i])]
    if not active:
        raise ValueError('missing execution profile')
    # Start with the broadest phase coverage. Walk to the group that
    # changes participation in the fewest phases, keeping original
    # address order within a group. Only rearrange executable inputs.
    groups = {masks[i] for i in active}
    if any(mask & ~0xfffffffe for mask in groups):
        raise ValueError('expected phase bits 1 through 31')
    rank = {}
    last = 0xfffffffe
    while groups:
        best = min(groups, key=lambda v: ((v ^ last).bit_count(), -v.bit_count(), v))
        rank[best] = len(rank)
        groups.remove(best)
        last = best
    active.sort(key=lambda i: (rank[masks[i]], i))
    moved = {selectors[i] for i in active}
    rest = [line for line in lines[1:] if line.strip() not in moved]
    target.write_text('\n'.join([lines[0], *('  '+selectors[i] for i in active), *rest])+'\n')
    print(len(active), 'selectors', len(rank), 'phase masks')


if __name__ == '__main__':
    prepare(*map(Path, sys.argv[1:]))
