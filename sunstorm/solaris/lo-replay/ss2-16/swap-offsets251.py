"""Measure repeated swap offsets, never assume unchanged slot contents."""
import argparse
from collections import Counter
from pathlib import Path
import runpy

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))


def report(vm, ranges, through):
    (first, limit), = [(a,b) for a,b,name in ranges if name == 'swap']
    markers = dict(traffic['read_samples'](vm/'symbol-io.tsv'))
    if through not in markers:
        raise ValueError('missing marker '+through)
    print('phase read_KiB swap_KiB unique_swap_KiB repeat_within_KiB also_previous_KiB also_earlier_KiB')
    with (vm/'reads.trace').open() as stream:
        if traffic['read'](stream) != (0,512):
            raise ValueError('disk label')
        count = size = 0
        history, previous = set(), set()
        for label, (_, expected, _, ops, _) in markers.items():
            before = size
            sectors = Counter()
            while count < ops:
                offset, length = traffic['read'](stream)
                size += length
                count += 1
                start, end = max(first, offset), min(limit, offset+length)
                if start < end:
                    if start%512 or end%512:
                        raise ValueError('partial sector')
                    sectors.update(range(start//512,end//512))
            if size != expected:
                raise ValueError('counter mismatch '+label)
            if label.endswith('-start'):
                history, previous = set(), set()
            else:
                unique = set(sectors)
                total = sum(sectors.values())
                print(label, (size-before)/1024, total/2, len(unique)/2, (total-len(unique))/2,
                      len(unique & previous)/2, len(unique & history)/2)
                history.update(unique)
                previous = unique
            if label == through:
                return


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('map', type=Path)
    parser.add_argument('vm', type=Path)
    parser.add_argument('--through', default='draw-reopen-exit')
    args = parser.parse_args()
    report(args.vm, traffic['extents'](args.map,False), args.through)
