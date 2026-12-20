"""Place split text by executed SPARC blocks in a matching GNU ld map.

Use only for a replay of the same inputs. File offsets come from the
installed binary, addresses and selector identities from the link map.
Do not infer that all bytes of a mapped section were executed.
"""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import hashlib
import re
import runpy
import sys

sections = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))['sections']


def layout(path, address, size, prefix=".text"):
    # GNU ld wraps long input section names onto their own line.
    row = re.compile(r' +(?:(' + re.escape(prefix) + r'\S*)\s+)?0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S+\.o\)?)\s*$')
    active = False
    cursor = address
    pending = None
    with path.open(errors='replace') as stream:
        for line in stream:
            if not active:
                if line.startswith(prefix+' '):
                    if [int(v, 16) for v in line.split()[1:3]] != [address, size]:
                        raise ValueError('link map span differs from ELF for '+prefix)
                    active = True
                continue
            if line.startswith('.'):
                break
            if prefix == '.data.rel.ro' and line.startswith(' *fill* '):
                _, pos, pad = line.split()
                if int(pos, 16) != cursor or int(pad, 16) != 4:
                    raise ValueError(('unexpected table padding', line))
                cursor += 4
                continue
            match = row.fullmatch(line)
            if not match:
                pending = line.strip() if line.startswith(' '+prefix) else None
                continue
            section, start, length, obj = match.groups()
            section = section or pending
            pending = None
            start, length = int(start, 16), int(length, 16)
            if not length:
                continue
            if start != cursor or not section or not section.startswith(prefix):
                raise ValueError((cursor, start, section, obj))
            cursor += length
            obj = re.sub(r'^(.+\.a)\(([^()]+)\)$', r'\1:\2', obj)
            if not re.fullmatch(r'[/A-Za-z0-9_.+:\-]+', obj):
                raise ValueError(obj)
            yield start, length, obj, section
    if not active or cursor != address + size:
        raise ValueError('incomplete coverage for '+prefix)


def main():
    parser = ArgumentParser()
    for name in ('elf', 'trace', 'map', 'tags'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--app', choices=('calc','draw','writer'),
                        help='ignore reused virtual addresses outside one application')
    parser.add_argument('--compare', type=Path,
                        help='candidate directory containing libsofficeapp.so and layout.map')
    args = parser.parse_args()
    image, headers, names = sections(args.elf)
    addr, off, size = headers[names.index('.text')][3:6]
    digest = hashlib.sha256(image[off:off+size]).hexdigest()
    rows = list(layout(args.map, addr, size))
    positions = [a-addr+off for a, _, _, _ in rows]
    masks = [0]*len(rows)
    if args.compare:
        _, candidate, strings = sections(args.compare/args.elf.name)
        a, o, length = candidate[strings.index('.text')][3:6]
        after = list(layout(args.compare/'layout.map', a, length))
        offsets = {(obj, s, n): start-a+o for start,n,obj,s in after}
        if (len(offsets) != len(rows) or len(after) != len(rows)
                or set(offsets) != {(obj,s,n) for _,n,obj,s in rows}):
            raise ValueError('ambiguous or different section identities')
        entries = []
    with args.trace.open() as f:
        if f.readline().split() != ['text_sha256', digest, str(off), str(size)]:
            raise ValueError('executed text differs from supplied ELF')
        if f.readline().split() != ['file_offset','block_bytes','entries','phase_mask']:
            raise ValueError('bad block trace header')
        for line in f:
            pos, n, hits, bits = line.split()
            pos, n, bits = int(pos), int(n), int(bits,16)
            if not off <= pos < pos+n <= off+size or int(hits)<1 or bits >> 32:
                raise ValueError(line)
            i = bisect_right(positions, pos)-1
            masks[i] |= bits & ~1
            if args.compare:
                _, length, obj, s = rows[i]
                dest = offsets[obj,s,length]+pos-positions[i]
                entries.append((pos//4096, dest//4096, bits, 'libharfbuzz' in obj))

    tags = [line.split() for line in args.tags.read_text().splitlines()]
    expected = ['calc-'+s for s in 'open-start open first formula home down back save reopen-start reopen'.split()]
    expected += ['writer-'+s for s in 'open-start open edit break second home down back save reopen-start reopen end'.split()]
    expected += ['draw-'+s for s in 'open-start open select home down back save reopen-start reopen'.split()]
    if tags != [[str(i),tag] for i,tag in enumerate(expected,1)]:
        raise ValueError('expected complete paired suite markers')
    # Bits refer to the interval AFTER a marker. Home to Down and Down
    # to Back are the two directions of the same navigation workload.
    nav = sum(1 << int(i) for i,t in tags if t.endswith(('-home','-down')))
    edit = sum(1 << int(i) for i,t in tags if t.endswith(('-open','-first','-edit','-break','-second','-select','-formula')))
    if args.app:
        active = sum(1 << int(i) for i,t in tags if t.startswith(args.app+'-'))
        masks = [m & active for m in masks]
        if args.compare:
            entries = [(p,q,m & active,h) for p,q,m,h in entries if m & active]
    if args.compare:
        print('after_marker prior_pages candidate_pages prior_hb_pages candidate_hb_pages')
        for tag, mask in [('all', 0xfffffffe), ('navigation', nav)] + [
                (t, 1 << int(i)) for i,t in tags]:
            pages = [(a,b,hb) for a,b,bits,hb in entries if bits & mask]
            print(tag, *(len({row[i] for row in pages if not fonts or row[2]})
                         for fonts in (False,True) for i in (0,1)))
        return
    counts = Counter((obj,s) for _,_,obj,s in rows)
    ranked = []
    totals = Counter()
    for (start,length,obj,s),mask in zip(rows,masks):
        if not mask:
            continue
        split = s.startswith('.text.') and counts[obj,s] == 1
        group = 'split' if split else 'other'
        totals[group] += length
        if mask & nav:
            totals[group+'-navigation'] += length
        if not split:
            continue
        if not re.fullmatch(r'[A-Za-z0-9_.$]+', s):
            raise ValueError(s)
        ranked.append((-(mask & nav).bit_count(), -(mask & edit).bit_count(),
                       -mask.bit_count(), mask & nav, mask, start, obj, s))
    if not ranked or not totals['split-navigation']:
        raise ValueError('missing navigation coverage')
    print('observed section bytes', dict(totals), file=sys.stderr)
    for *_,obj,s in sorted(ranked):
        print('  '+obj+'('+s+')')


if __name__ == '__main__':
    main()
