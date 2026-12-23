"""Attribute UFS reads to installed ELF sections and identity-checked text objects.
Counts include read-ahead. Object overlap does not prove execution.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from bisect import bisect_right
import argparse
import runpy
import struct

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))


def sections(data, *, text_bias=None):
    if data[:6] != b'\x7fELF\x01\x02':
        raise ValueError('expected big-endian ELF32')
    base, = struct.unpack_from('>I', data, 32)
    stride, count, index = struct.unpack_from('>HHH', data, 46)
    rows = [struct.unpack_from('>10I', data, base+i*stride) for i in range(count)]
    start = rows[index][4]
    for n, kind, flags, addr, pos, size, *_ in rows:
        if size and kind != 8:
            name = data[start+n:data.index(0, start+n)].decode()
            if name == '.text':
                image, machine = struct.unpack_from('>HH',data,16)
                if machine != 2 or image not in (2,3) or (image == 3 and pos != addr):
                    raise ValueError('unexpected desktop text address')
                ph, = struct.unpack_from('>I',data,28)
                width, count = struct.unpack_from('>HH',data,42)
                loads = [struct.unpack_from('>8I',data,ph+width*i) for i in range(count)]
                if width != 32 or not any(t == 1 and flags == 5 and va-off == addr-pos
                                          and off <= pos and pos+size <= off+length
                                          for t,off,va,_,length,_,flags,_ in loads):
                    raise ValueError('unmapped desktop text')
                if text_bias is not None:
                    text_bias.append(addr-pos)
            yield pos, pos+size, name


def layout(data, link):
    bias = []
    spans = sorted(sections(data, text_bias=bias))
    adjustment, = bias
    text, = [(a, b) for a, b, name in spans if name == '.text']
    lo, hi = text
    with link.open() as lines:
        if next(lines).split()[0] != sha256(data[lo:hi]).hexdigest():
            raise ValueError('wrong text digest')
        objects = []
        for line in lines:
            addr, size, obj = line.split()[-3:]
            a, n = int(addr, 16)-adjustment, int(size, 16)
            if n:
                if not lo <= a < a+n <= hi:
                    raise ValueError(line)
                objects.append((a, a+n, obj))
    for rows in (spans, objects):
        if not rows or any(x[1] > y[0] for x, y in zip(rows, rows[1:])):
            raise ValueError('missing or overlapping ranges')
    if (objects[0][0] != lo or objects[-1][1] != hi or
            any(x[1] != y[0] for x, y in zip(objects, objects[1:]))):
        raise ValueError('incomplete text coverage')
    return spans, objects


def attribute(rows, counts):
    starts = [a for a, _, _ in rows]
    result = Counter()
    for (pos, length), size in counts.items():
        times, rem = divmod(size, length)
        if rem:
            raise ValueError('partial sector')
        end = pos+length
        while pos < end:
            i = bisect_right(starts, pos)-1
            if i >= 0 and pos < rows[i][1]:
                stop, name = rows[i][1:]
            else:
                stop = starts[i+1] if i+1 < len(rows) else end
                name = '[outside]'
            stop = min(end, stop)
            result[name] += times*(stop-pos)
            pos = stop
    return result


def concentration(spans, counts):
    """Rank file-aligned 8 KiB ranges, splitting shared boundaries exactly."""
    sections_by_range = [(max(start, pos), min(pos+8192, end), (name, pos//8192))
                         for start, end, name in spans
                         for pos in range(start//8192*8192, end, 8192)]
    costs = attribute(sections_by_range, counts)
    expected = attribute(spans, counts)
    if costs['[outside]'] != expected.pop('[outside]', 0):
        raise ValueError('unassigned traffic mismatch')
    groups = {}
    for key, size in costs.items():
        if key != '[outside]':
            name, block = key
            groups.setdefault(name, Counter())[block] += size
    if {name: sum(c.values()) for name, c in groups.items()} != dict(expected):
        raise ValueError('section totals mismatch')
    print('section', 'ranges', 'bytes', 'top16', 'top32', 'top64', 'top128', sep='\t')
    for name, size in expected.most_common():
        c = groups[name]
        print(name, len(c), size, *(sum(v for _, v in c.most_common(n))
                                    for n in (16, 32, 64, 128)), sep='\t')


def measure(path, vm, data, link, *, repeat=False, heat=False, repeat_objects=False, launch_only=False):
    spans, objects = layout(data, link)
    name_in_map = 'soffice.bin' if struct.unpack_from('>H', data, 16)[0] == 2 else 'libsofficeapp.so'
    offsets = {}
    for line in path.read_text().splitlines():
        start, size, offset, name = line.split('\t', 3)
        if name == traffic['prefix']+'libreoffice/program/'+name_in_map:
            offsets[int(start)] = int(offset)
    if not offsets:
        raise ValueError('missing core extents')
    # A linker map covers one file. Exclude the other half of the desktop
    # from both the measured sectors and the independent reference sum.
    ranges = [(a, b, 'package' if kind == 'core' and a not in offsets else kind)
              for a,b,kind in traffic['extents'](path, False)]
    blocks = []
    for start, end, kind in ranges:
        if kind != 'core':
            blocks.append((start, end, kind))
            continue
        if start % 512 or end % 512 or offsets[start] % 512:
            raise ValueError('unaligned extent')
        for p in range(start, end, 512):
            blocks.append((p, p+512, (offsets[start]+p-start, 512)))
    apps = ('calc', 'writer', 'draw')
    def report(extents):
        launches = {}
        def checkpoint(tag, values):
            app, phase = tag.split('-', 1)
            if phase in ('open', 'reopen'):
                if (app, phase) in launches:
                    raise ValueError(('duplicate launch', tag))
                launches[app, phase] = values
        totals = traffic['report'](vm, extents, apps, False, emit=False,
                                   on_checkpoint=checkpoint if launch_only else None)
        if not launch_only:
            return totals
        if set(launches) != {(a, p) for a in apps for p in ('open', 'reopen')}:
            raise ValueError('incomplete launch windows')
        return launches

    ref = report(ranges)
    totals = report(blocks)
    if heat:
        combined = Counter()
    else:
        print('app', 'phase', 'type', 'name', 'bytes', sep='\t')
    for (app, phase), values in totals.items():
        counts = {k: v for k, v in values.items() if isinstance(k, tuple)}
        expected = ref[app, phase]['core']
        if sum(counts.values()) != expected:
            raise ValueError((app, phase))
        if heat:
            combined.update(counts)
            continue
        if repeat or repeat_objects:
            # Count each sector once within the application/phase pair.
            # A split request for two halves of a page is not a reread.
            first = {key: key[1] for key in counts}
            rows = objects if repeat_objects else spans
            once = attribute(rows, first)
            total = attribute(rows, counts)
            if repeat_objects:
                for sectors, costs in ((first, once), (counts, total)):
                    if sum(costs.values()) - costs['[outside]'] != attribute(spans, sectors)['.text']:
                        raise ValueError('object reads differ from text bytes')
            if sum(total.values()) != expected or sum(once.values()) != sum(first.values()):
                raise ValueError('sector accounting mismatch')
            for name, size in total.most_common():
                if not 0 < once[name] <= size:
                    raise ValueError((app, phase, name, size))
                print(app, phase, 'first', name, once[name], sep='\t')
                print(app, phase, 'repeat', name, size-once[name], sep='\t')
            continue
        for kind, rows in [('section', spans), ('object', objects)]:
            costs = attribute(rows, counts)
            if sum(costs.values()) != expected:
                raise ValueError(kind)
            classified = expected-costs['[outside]']
            if kind == 'section':
                text_bytes = costs['.text']
            elif classified != text_bytes:
                raise ValueError('object total differs from text bytes')
            for name, size in costs.most_common():
                print(app, phase, kind, name, size, sep='\t')
    if heat:
        concentration(spans, combined)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('ufs', 'vm', 'core', 'link'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--launch-only', action='store_true',
                        help='only open and reopen through the ready markers, excluding End navigation')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--repeat-objects', action='store_true',
                      help='split text object traffic into first and repeated reads per app and phase')
    mode.add_argument('--heat', action='store_true', help='rank reads per section across file-aligned 8 KiB ranges')
    mode.add_argument('--repeat', action='store_true',
                        help='split section traffic into first and repeated sector reads per app and phase')
    args = parser.parse_args()
    measure(args.ufs, args.vm, args.core.read_bytes(), args.link, repeat=args.repeat, heat=args.heat,
            repeat_objects=args.repeat_objects, launch_only=args.launch_only)
