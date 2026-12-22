# SPDX-License-Identifier: MPL-2.0
"""Compare block entries with repeated executable reads in paired SS2 launches.

These are two *different runs* of the identical installation. Evidence of
an entry on a file page is not an execution count. Absence is not proof
of waste. No process IDs, page residency or prefetched ranges are inferred.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
shared = runpy.run_path(str(here/'shared-reads251.py'))
trace = runpy.run_path(str(here/'executed251.py'))
groups, tags = runpy.run_path(str(here/'heap-report251.py'))['phases']()
bits = {(app, mode): 1 << index for app, mode, index, _ in groups}
page = 4096
sector = shared['sector']


def require(ok, why):
    if not ok:
        raise ValueError(why)


def identity(vm, manifest, ram, blockmap=None):
    settings = (vm/'test-mode.txt').read_text().splitlines()
    require('ram_MiB='+str(ram) in settings and 'disk_bytes_per_second=4194304' in settings,
            'unexpected guest conditions')
    proof, = vm.glob('provenance*.txt')
    entries = {}
    for line in proof.read_text().splitlines():
        digest, path = line.split('  ', 1)
        key = Path(path).name
        require(key not in entries, 'duplicate evidence')
        entries[key] = digest
    for item in (manifest, blockmap):
        if item is not None:
            require(entries.get(item.name) == sha256(item.read_bytes()).hexdigest(),
                    'mismatched '+item.name)


def events(vm):
    require((vm/'tags52').read_text().splitlines() ==
            [f'{i} {tag}' for i, tag in enumerate(tags, 1)], 'unexpected labels')
    # Keep compact records by 1 MiB PC region. Avoid rescanning the entire
    # trace for every shared library. Retain short blocks separately in
    # the output. Never use them to infer the location of a library.
    rows = defaultdict(bytearray)
    probes = defaultdict(list)
    selected = sum(bits.values())
    for pc, size, prefix, digest, count, mask in trace['records'](vm/'blocks52'):
        if not mask & selected:
            continue
        require(count > 0 and not pc % 4 and size > 0 and not size % 4
                and pc+size <= 1 << 32, 'bad entry')
        rows[pc >> 20].extend(struct.pack('>IIQI', pc, size, digest, mask & selected))
        if size >= 16 and not pc % 64:
            probes[pc % page, prefix].append(pc)
    require(rows and probes, 'missing launch events')
    return rows, probes


def bases(addr, text, probes):
    # Same independence threshold as executed251.py. Use only offsets
    # unique in this image, not repeated copies of an instruction prefix.
    unique = {}
    for pos in range(-addr % 64, len(text)-15, 64):
        key = ((addr+pos) % page, trace['fingerprint'](text[pos:pos+16]))
        if key in probes:
            unique[key] = None if key in unique else pos
    support = defaultdict(set)
    for key, pos in unique.items():
        if pos is not None:
            for pc in probes[key]:
                base = pc-addr-pos
                if base >= 0 and base+addr+len(text) <= 1 << 32:
                    support[base].add((pos+addr)//page)
    return sorted(b for b, pages in support.items() if len(pages) >= 8)


def matches(rows, positions, addr, offset, text):
    require(addr % page == offset % page, 'unaligned image')
    strong, short, entries = Counter(), Counter(), Counter()
    areas = set()
    for base in positions:
        start = base+addr
        areas.update(range(start >> 20, ((start+len(text)-1) >> 20)+1))
    for area in areas:
        for pc, size, digest, mask in struct.iter_unpack('>IIQI', rows.get(area, b'')):
            hits = []
            for base in positions:
                pos = pc-base-addr
                if (0 <= pos <= len(text)-size and
                        trace['fingerprint'](text[pos:pos+size]) == digest):
                    hits.append(pos)
            if len(hits) == 1:
                pos = offset+hits[0]
                if size < 16:
                    short[pos//page] |= mask
                    continue
                strong[pos//page] |= mask
                # Multiple translated blocks can begin at the same PC.
                # Count a start only once on each launch, never weight
                # by the number of entries in the system-wide trace.
                while mask:
                    bit = mask & -mask
                    entries[bit, pos//page] |= 1 << ((pos % page)//4)
                    mask ^= bit
    return strong, short, entries


def overlap(counts, offset, size):
    # Exclude the first read separately per launch and per 512-byte sector.
    totals = Counter()
    for (app, mode, pos), amount in counts.items():
        require(pos >= 0 and not pos % sector and amount >= sector
                and not amount % sector, 'bad sector')
        n = min(pos+sector, offset+size)-max(pos, offset)
        if amount > sector and n > 0:
            totals[bits[app, mode], pos//page] += n*(amount//sector-1)
    return totals


def classify(pages, strong, short, entries):
    available = 0
    for mask in strong.values():
        available |= mask
    buckets = Counter()
    for (bit, p), count in pages.items():
        if not available & bit:
            key = 'unlocated'
        elif strong[p] & bit:
            key = 'few' if entries[bit, p].bit_count() <= 4 else 'more'
        elif short[p] & bit:
            key = 'short'
        elif strong[p ^ 1] & bit:
            key = 'partner'
        elif strong[p]:
            key = 'elsewhere'
        else:
            key = 'other'
        buckets[key] += count
    require(sum(buckets.values()) == sum(pages.values()), 'incomplete coverage')
    return buckets


def report(package, blockmap, vm, diagnostic):
    manifest = package/'SHA256SUMS'
    identity(vm, manifest, 16, blockmap)
    identity(diagnostic, manifest, 64)
    wanted = {path: digest for digest, path in
              (line.split('  ', 1) for line in manifest.read_text().splitlines())}
    files = shared['reuse']['measure'](blockmap, vm, launch_only=True)
    total, first, *_ = shared['summarize'](files)
    print('installation read and repeat bytes', total, total-first)
    rows, probes = events(diagnostic)
    sections = runpy.run_path(str(here/'core-traffic251.py'))
    labels = 'more few short partner elsewhere other unlocated'.split()
    print('image bases total', *labels)
    result = Counter()
    for name, counts in sorted(files.items()):
        if not name.startswith(shared['prefix']+'program/'):
            continue
        rel = name[len(shared['reuse']['traffic']['prefix']):]
        require(rel in wanted and '..' not in Path(rel).parts, 'unknown file '+rel)
        path = package/'tree'/rel
        data = path.read_bytes()
        require(sha256(data).hexdigest() == wanted[rel], 'wrong file '+rel)
        if not data.startswith(b'\x7fELF'):
            continue
        kind, = struct.unpack_from('>H', data, 16)
        repeated = Counter()
        for (_, _, pos), n in counts.items():
            repeated[pos, sector] += n-sector
        expected = sections['attribute'](sorted(sections['sections'](data)), repeated)['.text']
        del data
        if not expected:
            continue
        address, offset, text = trace['code'](path)
        pages = overlap(counts, offset, len(text))
        require(sum(pages.values()) == expected, 'section mismatch '+rel)
        require(kind in (2, 3), 'unexpected image')
        starts = [0] if kind == 2 else bases(address, text, probes)
        item = classify(pages, *matches(rows, starts, address, offset, text))
        result.update(item)
        print(path.name, len(starts), sum(item.values()), *(item[k] for k in labels), flush=True)
    require(result['more'] > 0, 'missing matching entries')
    print('total -', sum(result.values()), *(result[k] for k in labels))


if __name__ == '__main__':
    report(*map(Path, sys.argv[1:]))
