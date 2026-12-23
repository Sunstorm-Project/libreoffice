"""Cross-check 31 SS2 driver markers and attribution for all six launches.

Amounts are live requested bytes from malloc or the separate SAL string probe, excluding
allocator overhead and unobserved allocation paths. A frame is evidence
of a caller, not necessarily an owner. Never compare instrumented timings.
"""
import argparse
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from pathlib import Path
import runpy
import struct

here = Path(__file__).parent
core = runpy.run_path(str(here/'core-traffic251.py'))
cost = runpy.run_path(str(here/'phase-cost251.py'))
helpers = ('libc.so', 'libstdc++.so', 'libuno_sal.so', 'libgcc_s.so',
           'libsolcompat.so', 'libthread.so', 'heap251.so')


def phases():
    groups = []
    tags = []
    for app in ('calc', 'writer', 'draw'):
        for mode in ('open', 'reopen'):
            names = [mode]
            if mode == 'open':
                names += cost['edits'][app] + ['home', 'down', 'back', 'save']
            elif app == 'writer':
                names.append('end')
            group = [app + '-' + s for s in [mode+'-start', *names]]
            groups.append((app, mode, len(tags)+1, group[1:]))
            tags += group
    return groups, tags


def mappings(folder, app, mode):
    base = folder/(app+'-'+mode)
    lines = base.with_suffix('.log').read_text(errors='replace').splitlines()
    rows = [line.split()[1:] for line in lines if line.startswith('heapmap251 ')]
    if not rows or rows.pop() != ['end']:
        raise ValueError(f'{base}: incomplete guest map')
    images = []
    for addr, length, offset, name in rows:
        start = int(addr, 16)
        images.append((start, start+int(length, 16), int(offset, 16), name))
    images.sort()
    if any(b[0] < a[1] for a,b in zip(images, images[1:])):
        raise ValueError('overlapping executable ranges')
    if not {'soffice.bin','libc.so.1'} <= {r[-1] for r in images}:
        raise ValueError(f'{base}: missing executable or libc')
    return images


def functions(program, binary):
    """Use sized symbols only when the installed text matches byte for byte."""
    data = binary.read_bytes()
    # The exercise launcher exports PIPE251=1 before the office process.
    path = (program.parent.parent/'pipewake' if binary.name == 'libuno_sal.so.3'
            else program)
    staged = (path/binary.name).read_bytes()

    def text(image):
        a, b = next((a,b) for a,b,k in core['sections'](image) if k == '.text')
        return a, image[a:b]
    lo, code = text(data)
    if text(staged) != (lo, code):
        raise ValueError(f'wrong text for {binary.name}')
    if data[16:20] != b'\x00\x03\x00\x02':
        raise ValueError('expected SPARC dynamic library')
    start, = struct.unpack_from('>I', data, 32)
    width, count = struct.unpack_from('>HH', data, 46)
    sections = [struct.unpack_from('>10I', data, start+i*width) for i in range(count)]
    sym, = [row for row in sections if row[1] == 2]
    names = sections[sym[6]][4]
    symbols = {}
    for pos in range(sym[4],sym[4]+sym[5],sym[9]):
        name, addr, length, info, _, section = struct.unpack_from('>IIIBBH', data, pos)
        if not section or info & 15 != 2 or not length or not lo <= addr < lo+len(code):
            continue
        spelling = data[names+name:data.index(0,names+name)].decode()
        symbols.setdefault((addr, length), set()).add(spelling)
    ordered = sorted(symbols)
    if not ordered or any(a+n > b for (a,n),(b,_) in zip(ordered, ordered[1:])):
        raise ValueError(f'ambiguous ranges in {binary.name}')
    starts = [a for a,_ in ordered]

    def find(address):
        i = bisect_right(starts,address)-1
        a,n = ordered[i]
        if i < 0 or address >= a+n:
            return ''
        return '|'.join(sorted(symbols[(a,n)]))
    return find


def resolver(images, objects, symbols=None):
    addresses = [row[0] for row in images]
    positions = [row[0] for row in objects]

    @lru_cache(None)
    def resolve(pc):
        i = bisect_right(addresses, pc)-1
        if i < 0 or pc >= images[i][1]:
            return '[unmapped]', f'unknown+{pc:x}'
        start, _, offset, module = images[i]
        pos = pc - start + offset
        origin = module
        if module == 'soffice.bin':
            j = bisect_right(positions, pos)-1
            if j >= 0 and pos < objects[j][1]:
                obj = objects[j][2]
                f = Path(obj)
                if 'source' in f.parts:
                    k = f.parts.index('source')
                    origin = '/'.join(f.parts[k-1:])
                else:
                    origin = f.name
        site = f'{module}+{pos:x}'
        if symbols and module in symbols:
            symbol = symbols[module](pos)
            if symbol:
                site += ' ' + symbol
        return origin, site
    return resolve


def owner(stack):
    for label, offset in stack:
        if label != '[unmapped]' and not label.startswith(helpers):
            return label
    return stack[0][0] if stack else '[empty]'


def subsystem(caller, direct, size):
    # These are backing allocations. The first caller to fill a new page
    # does not own its subsequent contents.
    if direct.startswith('libuno_sal.so') and size in (2032, 4080):
        return f'SAL {size}-byte chunks'
    if caller.startswith('lib'):
        return caller.split('.so')[0]
    if '/source/' in caller:
        return caller.split('/')[0]
    return caller


def frame_filters(queries, symbols):
    result = {}
    for query in queries:
        module, sep, needle = query.partition('=')
        if (not module or query in result or any(c.isspace() for c in query)
                or (sep and (not needle or module not in symbols))):
            raise ValueError(f'invalid, duplicate or unsymbolized frame: {query}')
        result.setdefault(module, []).append((query, needle))
    return result


def write_cohorts(stream, checkpoints, index, previous, current):
    """The snapshot at each marker closes the preceding allocation interval."""
    for (born, bucket), (size, blocks) in sorted(current.items()):
        # A resize starts a new lifetime, even at the same address. No closed
        # interval can gain bytes or blocks, including after it reached zero.
        if born < index:
            old_size, old_blocks = previous.get((born, bucket), (0, 0))
            if size > old_size or blocks > old_blocks:
                raise ValueError(f'{checkpoints[index]}: growing cohort {checkpoints[born]} {bucket}')
        print(checkpoints[index], checkpoints[born], bucket, size, blocks, sep='\t', file=stream)


def occupied(rows, width):
    """Count the union of requested ranges, including overlapping probe records."""
    previous, limit = -1, 0
    pages = {}
    for base, size, startup, group in rows:
        end = base + max(1, size)
        if (base <= previous or base // 8192 > limit or end > 1 << 32
                or size < 0 or width not in (4096, 8192)):
            raise ValueError('invalid compact allocation range')
        previous = base
        limit = max(limit, (end + 8191) // 8192)
        if not size:
            continue
        for number in range(base // width, (end-1) // width + 1):
            lo = max(base, number * width)
            hi = min(end, (number + 1) * width)
            used, right, origin, owner, small = pages.get(number, (0, 0, startup, group, True))
            pages[number] = (used + max(0, hi - max(lo, right)), max(right, hi),
                             origin if origin == startup else None,
                             owner if owner == group else None, small and size <= 64)
    return pages


def page_report(tag, rows, stream):
    # An exclusive page has just one observed subsystem, even if several
    # distinct allocation sites contribute. Shared pages appear only once.
    live = sum(size for _, size, _, _ in rows)
    for width in (4096, 8192):
        pages = occupied(rows, width)
        stats = {}
        for used, _, startup, owner, small in pages.values():
            for label in ('[all]', owner if owner is not None else '[shared]'):
                a = stats.setdefault(label, [0]*8)
                a[0] += 1
                a[1] += used
                a[2] += width - used
                a[3] += 4 * used <= width
                a[4] += small
                a[5] += startup is True
                a[6] += startup is False
                a[7] += startup is None
        total = stats.setdefault('[all]', [0]*8)
        if total[1] > live or sum(total[5:]) != len(pages):
            raise ValueError('inconsistent page union')
        for label, values in sorted(stats.items()):
            print(tag, width, label, *values, live-total[1] if label == '[all]' else '-',
                  sep='\t', file=stream)


def coordinates(row):
    if len(row) < 3 or not row[2].startswith('@'):
        raise ValueError('missing compact allocation position')
    base = int(row.pop(2)[1:], 16)
    if base < 0:
        raise ValueError('negative compact allocation position')
    return base


def summarize(trace, start, phase, resolve, tag, details, totals=None, frames=None, pages=None, strings=False, checkpoints=None):
    tokens = next(trace).split()
    positions = []
    if pages is not None and tokens[-1:] == ['dense8192']:
        tokens.pop()
    elif pages is not None:
        raise ValueError('need page-enabled heap trace')
    if len(tokens) != 10 or tokens[0] != 'phase':
        raise ValueError(f'{tag}: {tokens}')
    launch, actual, live, blocks, high, calls, churn, missed, replaced = map(int, tokens[1:])
    if (actual != phase or min(live, blocks, high, calls, churn, missed, replaced) < 0
            or high < live or blocks > 1000000):
        raise ValueError(f'{tag}: inconsistent header')
    if strings and (not blocks or missed or replaced):
        raise ValueError(f'{tag}: incomplete string lifetime accounting')
    sites = Counter()
    sizes = Counter()
    owners = Counter()
    cohorts = {}
    small = Counter()
    count = Counter()
    groups = {}
    hits = Counter()
    sizes_by_frame = Counter()
    if frames:
        filters, stream = frames
    for _ in range(blocks):
        row = next(trace).split()
        if pages is not None:
            base = coordinates(row)
        if not 2 <= len(row) <= 12:
            raise ValueError('bad stack')
        born, size = map(int, row[:2])
        if not start <= born <= phase or size < 0:
            raise ValueError('invalid allocation cohort')
        stack = [resolve(int(p, 16)) for p in row[2:]]
        if frames:
            # Recursive frames count once per allocation per filter.
            # Different filters can overlap. Do not add their totals.
            selected = {query for module, site in stack
                        for query, needle in filters.get(module, ())
                        if not needle or needle in site.partition(' ')[2]}
            for query in selected:
                hits[query] += 1
                sizes_by_frame[query] += size
        caller = owner(stack)
        direct, site = stack[0] if stack else ('[empty]', 'none')
        group = 'startup' if born == start else 'later'
        if strings and checkpoints is not None:
            group = checkpoints[born-start]
        caller_site = next((pos for name,pos in stack if name == caller), 'none')
        key = group, caller, direct, site, caller_site
        if strings and (not size or not any(name.startswith('libuno_sal.so') for name, _ in stack)):
            raise ValueError(f'{tag}: missing SAL allocation frame or size')
        bucket = subsystem(caller, '' if strings else direct, size)
        if pages is not None:
            positions.append((base, size, born == start, bucket))
        retained = cohorts.setdefault((born - start, bucket), [0, 0])
        retained[0] += size
        retained[1] += 1
        row = groups.setdefault(bucket, [0]*7)
        row[0] += size
        row[1] += 1
        row[2] += size if born == start else 0
        row[3] += size <= 64
        row[4] += size if size <= 64 else 0
        row[5] += size if size >= 16384 else 0
        row[6] += (-size) % 8
        sizes[key] += size
        count[key] += 1
        owners[caller] += size
        if size <= 64:
            small[caller] += 1
        sites[' > '.join(dict.fromkeys(k for k, _ in stack))] += size
    startup = sum(pair[0] for (interval, _), pair in cohorts.items() if interval == 0)
    if (sum(owners.values()) != live or sum(count.values()) != blocks
            or sum(pair[0] for pair in cohorts.values()) != live
            or sum(pair[1] for pair in cohorts.values()) != blocks):
        raise ValueError(f'{tag}: live totals differ')
    if frames:
        for queries in filters.values():
            for query, _ in queries:
                print(tag, query, sizes_by_frame[query], hits[query], sep='\t', file=stream)
    if pages is not None:
        page_report(tag, positions, pages)
    if totals is not None:
        for label,stats in sorted(groups.items(), key=lambda r: (-r[1][0],r[0])):
            print(tag, label, *stats, sep='\t', file=totals)
    for key,size in sizes.most_common():
        print(tag, *key, size, count[key], sep='\t', file=details)
    print(tag, live, blocks, startup, high, calls, churn, sum(small.values()),
          missed, replaced, sep='\t')
    return launch, owners, sites, small, cohorts


def analyze(vm, program, link, details, paths, totals, tracefile, symbols, lifetimes, frames=None, pages=None, strings=False):
    _, objects = core['layout']((program/'soffice.bin').read_bytes(), link)
    groups, tags = phases()
    if (vm/'tags52').read_text().splitlines() != [f'{i} {tag}' for i,tag in enumerate(tags, 1)]:
        raise ValueError('unexpected phase sequence')
    print('tag', 'live_B', 'blocks', 'startup_B', 'peak_B', 'calls',
          'requested_B', 'small_blocks', 'unmatched', 'replaced', sep='\t')
    print('tag', 'birth_interval' if strings else 'cohort', 'caller', 'direct', 'site', 'caller_site', 'live_B', 'blocks', sep='\t', file=details)
    print('tag','group','live_B','blocks','startup_B','small_blocks','small_B','large_B',
          'roundup8_B',sep='\t',file=totals)
    if frames:
        print('tag', 'frame', 'live_B', 'blocks', sep='\t', file=frames[1])
    print('tag', 'birth_interval', 'group', 'live_B', 'blocks', sep='\t', file=lifetimes)
    if pages is not None:
        print('tag', 'width', 'group', 'pages', 'covered_B', 'uncovered_B',
              'quarter_or_less', 'small_only', 'startup_only', 'later_only',
              'mixed_age', 'overlap_B', sep='\t', file=pages)
    with tracefile.open() as trace:
        for seq,(app, mode, first, checkpoints) in enumerate(groups, 1):
            folder = vm / ('results' if app == 'calc' else 'warm-'+app)
            resolve = resolver(mappings(folder, app, mode), objects, symbols)
            begin = next(trace).split()
            if begin != ['begin', str(seq), str(first), '0'] + (['strings'] if strings else []):
                raise ValueError(f'failed allocator check {begin}')
            previous = {}
            for phase,tag in enumerate(checkpoints,first):
                number, owners, sites, small, current = summarize(
                    trace, first, phase, resolve, tag, details, totals, frames, pages, strings, checkpoints)
                if number != seq:
                    raise ValueError(f'unexpected process {number}')
                write_cohorts(lifetimes, checkpoints, phase - first, previous, current)
                previous = current
                for label,table in [('caller_bytes',owners),('stack_bytes',sites),('small_count',small)]:
                    for name,n in table.most_common(50):
                        print(tag, label, n, name, sep='\t', file=paths)
        # After Draw's final reopen, the plugin also snapshots process teardown.
        last = next(trace).split()
        if pages is not None:
            if last[-1:] != ['dense8192']:
                raise ValueError('missing final page marker')
            last.pop()
        if len(last) != 10 or last[:3] != ['phase','6','31']:
            raise ValueError('missing final phase')
        final = [next(trace).split() for _ in range(int(last[4]))]
        if pages is not None:
            occupied([(coordinates(row), int(row[1]), False, '') for row in final], 8192)
        if (sum(int(row[1]) for row in final) != int(last[3]) or
                next(trace).split() != ['end','6','1','0'] or trace.read()):
            raise ValueError('invalid end of trace')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('vm', 'program', 'link', 'trace', 'report'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--symbols', type=Path, nargs='+', default=[])
    parser.add_argument('--frame', action='append', default=[], metavar='OBJECT[=SYMBOL_FRAGMENT]',
                        help='Match an exact reported object at any stack depth. Optional symbol '
                             'substring needs --symbols for that library. Totals may overlap.')
    parser.add_argument('--strings', action='store_true',
                        help='Require logical RTL string requests, excluding backing mallocs')
    parser.add_argument('--pages', action='store_true',
                        help='Require dense8192 records and write live allocation coverage')
    args = parser.parse_args()
    symbols = {p.name: functions(args.program, p) for p in args.symbols}
    filters = frame_filters(args.frame, symbols)
    # Always report coverage for new diagnostics. --pages also rejects
    # legacy traces when a caller explicitly needs the coverage columns.
    with args.trace.open() as probe:
        if (next(probe).split()[-1:] == ['strings']) != args.strings:
            raise ValueError('wrong trace scope for --strings')
        dense = next(probe).split()[-1:] == ['dense8192']
    if args.pages and not dense:
        raise ValueError('need page-enabled heap trace')
    args.report.mkdir()
    if args.strings:
        (args.report/'scope.txt').write_text('Logical SAL string requests only. Excludes allocator backing.\n')
    from contextlib import nullcontext
    with ((args.report/'sites.tsv').open('x') as details,
          (args.report/'paths.tsv').open('x') as paths,
          (args.report/'groups.tsv').open('x') as totals,
          (args.report/'lifetimes.tsv').open('x') as lifetimes,
          ((args.report/'pages.tsv').open('x') if dense else nullcontext()) as pages):
        def report(frames=None):
            analyze(args.vm, args.program, args.link, details, paths, totals, args.trace, symbols, lifetimes, frames, pages, args.strings)

        if filters:
            with (args.report/'frames.tsv').open('x') as stream:
                report((filters, stream))
        else:
            report()
