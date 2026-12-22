"""Check paired SS2 small-string traces. All high-water samples are lower bounds."""
import argparse
from pathlib import Path
import re

apps = {'calc': 'results', 'writer': 'warm-writer', 'draw': 'warm-draw'}
pattern = re.compile(rb'strings251 step=(\d+) allocations=(\d+) peakSlots=(\d+) '
                     rb'chunksAtPeak=(\d+) peakChunks=(\d+) chunkBytes=(\d+) peakRounded=(\d+)')


def read(path, step, chunk=4080):
    rows = []
    for line in path.read_bytes().splitlines():
        if not line.startswith(b'strings251 '):
            continue
        match = pattern.fullmatch(line)
        if not match:
            raise ValueError((path, line))
        spacing, count, slots, chunks, peak, size, rounded = map(int, match.groups())
        if not (spacing == step and size == chunk and 0 < chunks <= peak <= count
                and 0 < slots <= chunks*size and slots <= rounded and slots % step == 0
                and rounded % 8 == 0 and (step == 4 or slots == rounded)):
            raise ValueError((path, line))
        rows.append((count, slots, peak, rounded))
    # Threads may emit snapshots out of order after releasing the lock.
    rows.sort()
    if not rows or rows[0][0] != 1:
        raise ValueError(('missing initial sample', path))
    if any(any(x > y for x, y in zip(a, b)) for a, b in zip(rows, rows[1:])):
        raise ValueError(('high-water counter moved backwards', path))
    count, slots, peak, rounded = rows[-1]
    if not set(range(1, peak+1, 8)).issubset({r[2] for r in rows}):
        raise ValueError(('missing growth sample', path))
    if not set(range(32768, count+1, 32768)).issubset({r[0] for r in rows}):
        raise ValueError(('missing periodic sample', path))
    return slots, peak, rounded


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('control', type=Path)
    parser.add_argument('compact', type=Path)
    parser.add_argument('--control-chunk',type=int,choices=(2032,4080),default=4080)
    parser.add_argument('--compact-chunk',type=int,choices=(2032,4080),default=4080)
    args = parser.parse_args()
    print('app phase slots8_B slots4_B rounded4_B chunks8 chunks4 sampled_chunk_delta_B')
    for app, folder in apps.items():
        for phase in ('open', 'reopen'):
            log = Path(folder)/f'{app}-{phase}.log'
            slots8, chunks8, _ = read(args.control/log, 8, args.control_chunk)
            slots4, chunks4, rounded = read(args.compact/log, 4, args.compact_chunk)
            print(app, phase, slots8, slots4, rounded, chunks8, chunks4, chunks8*args.control_chunk-chunks4*args.compact_chunk)
