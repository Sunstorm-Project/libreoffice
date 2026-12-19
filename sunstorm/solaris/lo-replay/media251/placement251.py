"""Estimate page spread using complete function bodies shared by two linked ELFs."""
import argparse
from collections import Counter
from pathlib import Path
import runpy

order = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))


def unique(elf):
    funcs = list(order['functions'](elf))
    counts = Counter(name for name, _, _ in funcs)
    return {name: (pos, size) for name, pos, size in funcs if counts[name] == 1}


def footprint(table, names):
    pages = set()
    for name in names:
        offset, size = table[name]
        pages.update(range(offset // 4096, (offset + size + 4095) // 4096))
    return len(pages)


def main():
    parser = argparse.ArgumentParser()
    for arg in ('control', 'candidate', 'matched', 'fragment', 'tags'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--previous', type=Path,
                        help='compare against an intermediate link, retaining the traced control for matching')
    parser.add_argument('--app', choices=('writer', 'calc', 'draw'))
    args = parser.parse_args()
    scores = order['weights'](args.control, args.matched)
    old, new = unique(args.previous or args.control), unique(args.candidate)
    names = scores.keys() & old.keys() & new.keys()
    requested = [row.split('(.text.')[1].removesuffix(')')
                 for row in args.fragment.read_text().splitlines()]
    if not requested or not set(requested).issubset(scores):
        raise ValueError('order fragment does not match profile')
    targeted = set(requested) & names
    positions = [new[name][0] for name in dict.fromkeys(requested) if name in targeted]
    print('requested', len(requested), 'distinct', len(set(requested)),
          'unique in both', len(targeted), 'adjacent order reversals',
          sum(a > b for a, b in zip(positions, positions[1:])))
    tags = {int(i): tag for i, tag in (row.split() for row in args.tags.read_text().splitlines())}
    if sorted(tags) != list(range(1, 32)):
        raise ValueError('expected full 31-interval suite profile')
    prior = 'previous_pages' if args.previous else 'control_pages'
    print('after_marker functions', prior, 'candidate_pages targeted', prior, 'candidate_pages')
    for bit, tag in [(0, 'all'), *tags.items()]:
        if bit and args.app and not tag.startswith(args.app+'-'):
            continue
        active = {n for n in names if bit == 0 or scores[n][0] & (1 << bit)}
        if not active:
            raise ValueError(tag)
        subset = active & targeted
        print(tag, len(active), footprint(old, active), footprint(new, active),
              len(subset), footprint(old, subset), footprint(new, subset))


if __name__ == '__main__':
    main()
