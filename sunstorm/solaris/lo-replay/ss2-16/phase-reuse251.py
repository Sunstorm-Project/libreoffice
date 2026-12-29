# SPDX-License-Identifier: MPL-2.0
"""Classify guest reads by the first and last operation to fetch each installed sector.

Includes read-ahead. A sector can be fetched by any guest process. No
claim about execution, RAM residency or the contents of a swap slot.
"""
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
cost = runpy.run_path(str(here/'compare-cost251.py'))
traffic = cost['traffic']
prefix = traffic['prefix']+'libreoffice/'
sector = 512
columns = ('new_file', 'new_range', 'from_launch', 'from_action', 'within')
launches = ('open', 'reopen')


class Access:
    """One process window. Group reads only after checking sector identity."""
    def __init__(self):
        self.files = {}
        self.entered = {}

    def add(self, tag, file, offset, size, counts, *, observe=None):
        if offset < 0 or size <= 0 or offset % sector or size % sector:
            raise ValueError('invalid file range')
        # A file first read in this operation can also have rereads in it.
        fresh = self.entered.setdefault(file, tag) == tag
        sectors = self.files.setdefault(file, {})
        use = group(tag)
        if use in ('edit', 'scroll'):
            use = 'interaction'
        for pos in range(offset, offset + size, sector):
            prior, opening, later = sectors.get(pos, (None, 0, None))
            if prior is None:
                kind = 'new_file' if fresh else 'new_range'
            elif prior == tag:
                kind = 'within'
            elif prior in launches:
                kind = 'from_launch'
            else:
                kind = 'from_action'
            if observe is not None:
                observe(file, pos, kind, bool(opening))
            if use == 'launch':
                opening += 1
            elif opening:
                # Include rereads even after an intervening action. Keep
                # the first such action for the launch breakdown.
                counts['also_at_launch'] += sector
                if later is None:
                    later = use
            sectors[pos] = (tag, opening, later)
            counts[kind] += sector

    def finish(self, launch):
        # Charge launch bytes to the first later activity that reads the
        # same sector. Count distinct sectors separately from launch traffic.
        for file, sectors in self.files.items():
            for _, opening, later in sectors.values():
                if not opening:
                    continue
                key = later or 'no_later_read'
                launch[file][key+'_unique'] += sector
                launch[file][key+'_total'] += opening * sector


def group(step):
    if step in launches:
        return 'launch'
    if step == 'end':
        return 'scroll'
    if step == 'reopen-start':
        return 'between'
    name, = (k for k, v in traffic['stages'].items() if step in v)
    return name


def measure(vm, blockmap, *, on_sector=None):
    expected = cost['measure'](vm, blockmap)
    file_ranges = {}
    for row in blockmap.read_text().splitlines():
        start, _, offset, path = row.split('\t', 3)
        if path.startswith(prefix):
            file_ranges[int(start)] = (int(start), int(offset), path)
    ranges = [(start, end, file_ranges.get(start, kind))
              for start, end, kind in traffic['extents'](blockmap, False)]
    output = {tag: defaultdict(Counter) for tag in expected}
    active, opening = None, None

    def record(tag, kind, pos, length):
        if tag not in output or not isinstance(kind, tuple):
            return
        if active is None:
            if tag.endswith('-reopen-start'):
                # Do not assign the inter-process interval to either process.
                output[tag][kind[2]]['between'] += length
                return
            raise ValueError('no process window')
        base, offset, name = kind
        def observe(file, offset, reason, opened):
            on_sector(tag, file, offset, reason, opened)
        active.add(tag.split('-', 1)[1], name, offset + pos - base, length, output[tag][name],
                   observe=observe if on_sector is not None else None)

    def checkpoint(tag, values):
        nonlocal active, opening
        if tag in output:
            recorded = Counter({name: sum(counts[k] for k in columns) + counts['between']
                                for name, counts in output[tag].items()})
            wanted = Counter({name: count for name, count in expected[tag][0].items()
                              if name.startswith(prefix)})
            if recorded != wanted:
                raise ValueError(('file totals differ', tag))
        if tag.endswith('-open-start') or tag.endswith('-reopen-start'):
            active = Access()
        elif tag.split('-', 1)[1] in launches:
            opening = tag
        elif tag.endswith('-exit'):
            active.finish(output[opening])
            active, opening = None, None

    traffic['report'](vm, ranges, cost['apps'], False, emit=False,
                      on_span=record, on_checkpoint=checkpoint)
    if active is not None or opening is not None:
        raise ValueError('unterminated window')
    for tag, files in output.items():
        if tag.split('-', 1)[1] in launches:
            for name, counts in files.items():
                total = sum(n for k, n in counts.items() if k.endswith('_total'))
                unique = sum(n for k, n in counts.items() if k.endswith('_unique'))
                if total != counts['new_file'] + counts['within'] or unique != counts['new_file']:
                    raise ValueError(('unbalanced launch', tag, name))
    return expected, output


def report(expected, output):
    labels = (*columns, 'between', 'also_at_launch',
              *(key+'_'+suffix for key in ('interaction', 'save', 'exit', 'no_later_read')
                for suffix in ('unique', 'total')))
    print('step guest_B swap_B installed_B', *[s+'_B' for s in labels])
    phases = defaultdict(Counter)
    top = defaultdict(lambda: defaultdict(Counter))

    def show(key, values, file=False):
        print(key, '-' if file else values['guest'], '-' if file else values['swap'],
              sum(values[k] for k in columns) + values['between'],
              *[values[k] for k in labels])

    for tag, files in output.items():
        phase = group(tag.split('-', 1)[1])
        reads = expected[tag][0]
        row = Counter(guest=sum(reads.values()), swap=reads['[swap]'])
        for name, counts in files.items():
            row.update(counts)
            top[phase][name].update(counts)
        show(tag, row)
        phases[phase].update(row)
    for phase, values in phases.items():
        show(phase, values)
    for phase, files in top.items():
        for name, counts in sorted(files.items(),
                                   key=lambda item: (-sum(item[1][k] for k in columns), item[0])):
            show(phase+'/'+name[len(prefix):], counts, file=True)


if __name__ == '__main__':
    report(*measure(*map(Path, sys.argv[1:])))
