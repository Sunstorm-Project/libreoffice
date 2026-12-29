# SPDX-License-Identifier: MPL-2.0
"""Attribute desktop name pages by observed word coverage, without rewriting the ELF."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import runpy

names = runpy.run_path(str(Path(__file__).with_name('desktop-names251.py')))
check = names['check']


def classify(size, spans):
    # reads329 records aligned words, not strcmp calls. Adjacent strings
    # share a word. Keep fragmentary evidence separate from prefix reads.
    check(size > 0, "empty name slot")
    masks = [0] * size
    for lo, hi, bits in spans:
        check(0 <= lo <= hi < size and bits > 0, 'bad name span')
        for n in range(lo, hi+1):
            masks[n] |= bits
    complete = prefix = masks[0]
    seen = 0
    for mask in masks:
        # A later read after a gap rules out a contiguous prefix.
        prefix &= ~(mask & ~complete)
        complete &= mask
        seen |= mask
    # An aligned word shared with a preceding string can look like a
    # three-byte prefix. Count those short probes separately.
    substantial = prefix & ~complete & masks[min(3, size-1)]
    return complete, substantial, seen & ~(complete | substantial)


def demand(program, elf):
    # Use the same call-slot validation as the desktop staging pass.
    # A definition with prebound callers can still have other consumers.
    probes = names['probes']
    calls = probes['calls']
    clients, targets = calls['inventory'](program)
    bound = set()
    for name in clients:
        image = probes['stage']['Elf']((program/name).read_bytes())
        calls['restore'](image, targets)
        bound.update(image.names[i] for i in image.plt if image.names[i] in targets
                     and image.sy[i][1:] == (0,0,18,0,0) and probes['stage']['version'](image,i) == 1)
    runs = probes['streams'](program, elf)
    remaining = {symbol for stream in runs.values() for symbol in stream}
    # Include references to definitions within a DSO. A default-visible
    # definition need not be local to that DSO at runtime.
    defined = defaultdict(set)
    for path in sorted(program.glob('*.so*')):
        if path.is_file() and not path.is_symlink():
            image = probes['stage']['Elf'](path.read_bytes())
            for section, indices in (('eager', image.now), ('plt', image.plt)):
                for i in indices:
                    if image.sy[i][-1]:
                        defined[image.names[i]].add((path.name, section))
    return bound, remaining, defined


def report(program, trace):
    elf = names['probes']['stage']['Executable']((program/'soffice.bin').read_bytes())
    bound, remaining, defined = demand(program, elf)
    by_request = Counter()
    by_root = Counter()
    owners = Counter()
    kinds = Counter()
    matched, phases, ranges, active = names['service_reads'](elf, trace)
    pages = defaultdict(lambda: [0, 0, 0])
    counts = Counter()
    for root, (i, delta) in matched.items():
        check(not delta, 'suffix mapping')
        start = elf.ss[3] + elf.sy[i][0]
        classes = classify(len(elf.names[i])+1, ranges[root])
        check(active[i] == (classes[0] | classes[1] | classes[2]), 'coverage mismatch')
        if classes[0]:
            key = tuple(elf.names[i] in group for group in (bound, remaining, defined))
            by_request[key] += classes[0].bit_count()
            by_root[key] += 1
            if key == (False, False, True):
                symbol = elf.names[i]
                for owner in sorted(defined[symbol]):
                    owners[owner] += classes[0].bit_count()
                kind = next((tag for tag in (b'_ZTI', b'_ZTS', b'_ZTV', b'_ZN', b'_Z')
                             if symbol.startswith(tag)), b'other')
                kinds[kind] += classes[0].bit_count()
        for j, mask in enumerate(classes):
            counts[j] += mask.bit_count()
        for lo, hi, bits in ranges[root]:
            for page in range((start+lo)//4096, (start+hi)//4096 + 1):
                for j, mask in enumerate(classes):
                    pages[page][j] |= bits & mask

    print('matched roots', len(matched), 'name-intervals complete, prefix>=4, ambiguous',
          *(counts[i] for i in range(3)))
    check(sum(by_request.values()) == counts[0], 'missing request classification')
    print('fixed_call modeled_request dso_definition_ref distinct_complete_names complete_name_intervals')
    for key in sorted(by_request):
        print(*key, by_root[key], by_request[key])
    print('definition-only intervals by symbol prefix', sorted(kinds.items()))
    print('definition-only referring libraries (overlap)', owners.most_common(12))
    baseline = names['visits'](elf, matched, phases, ranges)
    print('editor phase page_intervals complete_present prefix_only mixed_or_ambiguous')
    for app, first, last in [('calc',1,10), ('writer',11,22), ('draw',23,31)]:
        total = 0
        for phase in range(first, last+1):
            scope = phases[phase]
            full = partial = other = 0
            for a, b, c in pages.values():
                full += (scope & a).bit_count()
                partial += (scope & b & ~(a | c)).bit_count()
                other += (scope & c & ~a).bit_count()
            n = full + partial + other
            total += n
            print(app, phase, n, full, partial, other)
        check(total == baseline[app,4][0], ('unreconciled visits', app, total))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('program', type=Path)
    parser.add_argument('trace', type=Path)
    args = parser.parse_args()
    report(args.program, args.trace)
