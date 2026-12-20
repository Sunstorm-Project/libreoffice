"""Order private UI functions by common SS2 workload phases."""
from collections import Counter
from pathlib import Path
import argparse
import re
import runpy

lib = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))


def prepare(base, scores):
    out = Path.cwd()
    items = (base/'inputs').read_text().split()
    order = (base/'order.ld').read_text()
    if not order.startswith('.text : {\n') or order.count('}') != 1:
        raise ValueError('review section order')
    rows = []
    matched = {}
    inputs = sorted(out.glob('*251.input'))
    if len(inputs) != 13:
        raise ValueError('incomplete UI object set')
    for record in inputs:
        old = record.read_text().strip()
        obj = record.with_suffix('.o')
        if (items.count(old) != 1 or Path(old).name != obj.name
                or not re.fullmatch(r'[/A-Za-z0-9_.+-]+', str(obj))
                or Path(old).read_bytes() != record.with_suffix('.control.o').read_bytes()):
            raise ValueError(record)
        items[items.index(old)] = str(obj)
        order = order.replace(old+'(', str(obj)+'(')
        whole = str(obj)+'(.text)'
        if order.count(whole) != 1:
            raise ValueError(whole)
        _, headers, names = lib['sections'](obj)
        counts = Counter(names)
        for h, section in zip(headers, names):
            if not h[2] & 4 or not h[5] or not section.startswith('.text.'):
                continue
            name = section[6:]
            key = str(obj)+'('+section+')'
            if (name not in scores or counts[section] != 1
                    or not re.fullmatch(r'[A-Za-z0-9_.$]+', name)):
                continue
            mask, pos = scores[name]
            if key not in order:
                rows.append((-mask.bit_count(), mask, pos, key))
                matched[name] = mask
        # Keep all other split sections available to normal ld selection.
    if not rows:
        raise ValueError('no additional matched UI functions')
    prefix = ''.join('  '+key+'\n' for _, _, _, key in sorted(rows))
    (out/'order.ld').write_text(order.replace('.text : {\n', '.text : {\n'+prefix))
    (out/'inputs').write_text('\n'.join(items)+'\n')
    (out/'all-phases.tsv').write_text(''.join(f'{name}\t{mask}\n' for name, (mask, _) in scores.items()))
    (out/'placement.tsv').write_text(''.join(f'{name}\t{mask}\n' for name, mask in matched.items()))
    for ext in ('list', 'order'):
        f = 'libsclo.so.'+ext
        (out/f).write_bytes((base/f).read_bytes())
    print(len(inputs), 'objects', len(rows), 'selectors', len(matched), 'names')


def compare(before, after, table):
    matched = dict(line.split() for line in Path(table).read_text().splitlines())
    def entries(path):
        offsets = {}
        seen = Counter()
        for name, offset, size in lib['functions'](path):
            if name in matched:
                seen[name] += 1
                offsets[name] = (offset, size)
        return {n: offsets[n] for n, count in seen.items() if count == 1}
    a, b = entries(before), entries(after)
    common = a.keys() & b.keys()
    if not common:
        raise ValueError('no common function entry points')
    print(len(common), 'unique in both links of', len(matched), 'matched names')
    # Same function names on both sides. This projects entry pages only.
    total = [0, 0]
    for bit in range(1, 32):
        names = [n for n in common if int(matched[n]) & (1 << bit)]
        if names:
            pages = [len({m[n][0]//4096 for n in names}) for m in (a, b)]
            print(bit, len(names), *pages)
            total = [a0+b0 for a0,b0 in zip(total, pages)]
    print('sum of phase page counts', *total)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare', nargs=2, type=Path)
    parser.add_argument('--prepare', nargs=3, type=Path)
    args = parser.parse_args()
    if bool(args.prepare) == bool(args.compare):
        parser.error('choose one action')
    if args.prepare:
        base, elf, trace = args.prepare
        prepare(base, lib['weights'](elf, trace))
    else:
        for table in ('placement.tsv', 'all-phases.tsv'):
            print(table)
            compare(*args.compare, table)
