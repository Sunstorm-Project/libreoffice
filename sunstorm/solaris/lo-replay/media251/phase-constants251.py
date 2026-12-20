"""Place profiled SPARC constants without reordering executable or writable inputs."""
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
edges = runpy.run_path(str(here/'data-order251.py'))
pages = runpy.run_path(str(here/'data-pages251.py'))


def prepare(link_map, trace, original, output, suffix=False):
    scores = {name: (int(mask),) for name, mask in
              (line.split() for line in trace.read_text().splitlines())}
    if not scores or any(mask <= 0 or mask & ~0xfffffffe for mask, in scores.values()):
        raise ValueError('expected 31-phase profile')
    with link_map.open(errors='replace') as f:
        paths = [row.split()[1] for row in f if row.startswith('LOAD /') and row.endswith('.o\n')]
    if not paths or any(not re.fullmatch(r'[/a-zA-Z0-9_.+-]+', p) for p in paths):
        raise ValueError('unexpected object list')
    masks = edges['references'](((p, Path(p)) for p in paths), scores, include_plain=True)
    # Leave merged strings and alignment-sensitive pools to the original
    # linker rules. Use the same section identity for both page counts.
    rows = [(mask, obj, part) for (obj, part), mask in masks.items()
            if mask and re.fullmatch(r'\.rodata\.[A-Za-z0-9_.$]+', part)
            and not re.search(r'\.(?:str[0-9]+\.[0-9]+|cst[0-9]+)$', part)]
    if not rows or '.rodata :' in original.read_text():
        raise ValueError('unexpected ordering input')
    def rank(row):
        mask, obj, part = row
        selector = f'  {obj}({part})'
        # Calc uses a suffix tie-break to keep the prior writable table alignment.
        return -mask.bit_count(), mask, selector[::-1] if suffix else obj, selector
    rows.sort(key=rank)
    output.write_text(original.read_text().rstrip()+'\n.rodata : {\n'+
                      ''.join(f'  {obj}({part})\n' for _, obj, part in rows)+'}\n')
    output.with_suffix('.masks').write_text(''.join(f'{mask} {part[8:]}\n'
                                                   for mask, _, part in rows))
    print(output.name, len(paths), 'objects', len(rows), 'selectors', flush=True)


def compare(before, after, masks, *, strict=False):
    a, b = (pages['objects'](path) for path in (before, after))
    left, right = before.read_bytes(), after.read_bytes()
    def constants(raw, table):
        return {k: raw[pos:pos+size] for k, (pos, size) in table.items() if k[0] == '.rodata'}
    if constants(left, a) != constants(right, b):
        raise ValueError('named constants changed')
    seen = {}
    for line in masks.read_text().splitlines():
        mask, name = line.split()
        key = '.rodata', name
        if key in a:
            seen[key] = seen.get(key, 0) | int(mask)
    if not seen or any(key not in b or a[key][1] != b[key][1] for key in seen):
        raise ValueError('constant inventory changed')
    def measure(table):
        per_phase = [pages['pages'](table, [k for k, v in seen.items() if v & (1 << bit)])
                     for bit in range(1, 32)]
        return pages['pages'](table, seen), sum(per_phase), per_phase
    old, new = measure(a), measure(b)
    print(before.name, len(seen), 'matched', old[:2], new[:2], 'regressions',
          [(i, x, y) for i, (x, y) in enumerate(zip(old[2], new[2]), 1) if y > x])
    if new[0] >= old[0] or new[1] >= old[1]:
        raise ValueError('no modeled improvement')
    if strict and any(y > x for x, y in zip(old[2], new[2])):
        raise ValueError('phase regression')


if __name__ == '__main__':
    if sys.argv[1] == 'prepare-suffix':
        prepare(*map(Path, sys.argv[2:]), suffix=True)
    else:
        {'prepare': prepare, 'compare': compare}[sys.argv[1]](*map(Path, sys.argv[2:]))
