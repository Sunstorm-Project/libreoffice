"""Count repeated 512-byte package sectors within each launch, including read-ahead."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import runpy

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))
apps = ('calc', 'writer', 'draw')
sector = 512


def sector_ranges(path):
    ranges = traffic['extents'](path, False)
    files = {}
    for row in path.read_text().splitlines():
        start, size, offset, name = row.split('\t', 3)
        if name.startswith(traffic['prefix']):
            files[int(start)] = (name, int(offset))
    blocks = []
    for start, end, kind in ranges:
        if start not in files:
            blocks.append((start, end, kind))
            continue
        name, offset = files[start]
        if min(start, offset) < 0 or start % sector or end % sector or offset % sector:
            raise ValueError(('unaligned extent', name))
        blocks.extend((i, i+sector, (name, offset+i-start)) for i in range(start, end, sector))
    return blocks


def measure(path, vm, *, launch_only=False):
    blocks = sector_ranges(path)
    starts = {}

    def checkpoint(tag, values):
        app, phase = tag.split('-', 1)
        if phase in ('open', 'reopen'):
            starts[app, phase] = values

    totals = traffic['report'](vm, blocks, apps, False, emit=False,
                               on_checkpoint=checkpoint if launch_only else None)
    if launch_only:
        # The standard reopen group also includes End navigation.
        totals = starts
    result = defaultdict(Counter)
    for app in apps:
        for phase in ('open', 'reopen'):
            for key, size in totals[app, phase].items():
                if isinstance(key, tuple):
                    if size % sector:
                        raise ValueError(('partial sector', key))
                    name, offset = key
                    result[name][app, phase, offset] += size
    return result


def summarize(counts):
    # Compare the same file offsets across launches, never across different files.
    hits = Counter()
    for (_, _, offset), size in counts.items():
        hits[offset] += 1
    total = sum(counts.values())
    first = len(counts)*sector
    common = sum(n == 6 for n in hits.values())*sector
    return total, first, total-first, len(hits)*sector, common, max(counts.values())//sector


def distribution(files):
    """Count distinct sector bytes by fetch frequency, per launch and file.

    Use launch_only=True. Read-ahead is included. The first observation
    in a launch need not be the first access to a resident page.
    """
    prefix = traffic['prefix'] + 'libreoffice/'
    result = defaultdict(Counter)
    for path, records in files.items():
        if not path.startswith(prefix):
            continue
        for (app, phase, offset), size in records.items():
            if (app not in apps or phase not in ('open', 'reopen') or
                    offset < 0 or offset % sector or size <= 0 or size % sector):
                raise ValueError(('invalid launch sector', path, app, phase, offset, size))
            result[app, phase, path[len(prefix):]][size // sector] += sector
    if {(a, p) for a, p, _ in result} != {(a, p) for a in apps for p in ('open', 'reopen')}:
        raise ValueError('expected installed sectors in all six launches')
    return result


def print_distribution(files):
    print('app', 'phase', 'path', 'fetches', 'distinct_B', 'repeat_B', sep='\t')
    for key, counts in sorted(distribution(files).items()):
        for fetches, size in sorted(counts.items()):
            print(*key, fetches, size, (fetches-1)*size, sep='\t')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map', type=Path)
    parser.add_argument('vm', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--distribution', action='store_true',
                      help='report exact per-file sector fetch frequencies before navigation')
    mode.add_argument('--per-launch', action='store_true',
                        help='separate each open and reopen (including End navigation)')
    args = parser.parse_args()
    files = measure(args.map, args.vm, launch_only=args.distribution)
    if args.distribution:
        print_distribution(files)
        raise SystemExit
    if not files:
        raise ValueError('no package reads')
    if args.per_launch:
        print('app', 'phase', 'read_B', 'first_B', 'repeat_B', sep='\t')
        for app in apps:
            for phase in ('open', 'reopen'):
                sizes = [size for counts in files.values()
                         for (a, p, _), size in counts.items() if (a, p) == (app, phase)]
                total = sum(sizes)
                first = len(sizes)*sector
                print(app, phase, total, first, total-first, sep='\t')
        raise SystemExit
    rows = [(summarize(counts), name) for name, counts in files.items()]
    print('read_B', 'first_per_launch_B', 'repeat_B', 'union_B', 'all_six_B',
          'max_reads_in_one_launch', 'path', sep='\t')
    for values, name in sorted(rows, key=lambda row: (-row[0][2], row[1])):
        print(*values, name, sep='\t')
