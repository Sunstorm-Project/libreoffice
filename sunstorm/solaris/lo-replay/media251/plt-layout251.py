"""Group private SPARC symbol tables by observed direct calls to PLT slots.

Use the exact images that supplied executed251.py's matched blocks to
decode call displacements. Transfer only names to the current build.
No PLT call is resolved ahead of time.
"""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory

lookup = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, check, core, apps = (lookup[k] for k in ('Elf', 'check', 'core', 'apps'))


def calls(elf, report):
    address, offset, length = elf.sec['.text'][3:6]
    slots = {}
    for dest, info, _ in struct.iter_unpack('>III', elf.bytes('.rela.plt')):
        check(info & 255 == 21 and dest not in slots and 0 < info >> 8 < len(elf.sy),
              'unexpected PLT relocation')
        slots[dest] = elf.names[info >> 8]
    masks = Counter()
    digest = hashlib.sha256(elf.bytes('.text')).hexdigest()
    with report.open() as stream:
        check(next(stream).split() == ['text_sha256', digest, str(offset), str(length)],
              'training text mismatch')
        check(next(stream).split() == ['file_offset', 'block_bytes', 'entries', 'phase_mask'],
              'unexpected trace format')
        for line in stream:
            pos, size, count, bits = line.split()
            start, size, mask = int(pos), int(size), int(bits, 16)
            check(offset <= start and start+size <= offset+length and start%4 == size%4 == 0
                  and size > 0 and int(count) > 0 and mask > 1, 'invalid matched block')
            for location in range(start, start+size, 4):
                op = elf.word(location)
                if op >> 30 == 1:  # SPARC CALL, signed word displacement from PC
                    target = (address + location - offset + 4*op) & 0xffffffff
                    if target in slots:
                        masks[slots[target]] |= mask & ~1
    check(masks, 'no matched PLT calls')
    return masks


def pages(elf, ids):
    touched = set()
    for i in ids:
        touched.add((elf.ds[4]+16*i)//4096)
        start = elf.ss[4]+elf.sy[i][0]
        touched.update(range(start//4096, (start+len(elf.names[i]))//4096+1))
    return len(touched)


def footprint(elf, streams):
    # Count distinct pages separately in each phase. Neither execution
    # ordering within a phase nor actual runtime binding is known.
    result = []
    for names, requester in streams:
        if requester:
            ids = (i for i in elf.plt if elf.names[i] in names)
        else:
            ids = lookup['walk'](elf, names)
        result.append(pages(elf, ids))
    return result


def eager_layout(elf, requests):
    # Include misses, which still probe the provider's collision chain.
    chains = dict(elf.chains())
    buckets = elf.word(elf.sec['.hash'][4])
    used = {lookup['bucket'](name, buckets) for name in requests}
    return {k: [(i, elf.names[i], elf.sy[i]) for i in chains.get(k, ())]
            for k in used}


def build(original, current, reports, output):
    check(not output.exists() and not output.is_symlink(), 'output exists')
    files = {n: Elf((current/n).read_bytes()) for n in (core,*apps)}
    observed = {}
    eager = {}
    for name, elf in files.items():
        masks = calls(Elf((original/name).read_bytes()), reports[name])
        available = {elf.names[i] for i in elf.plt}
        observed[name] = {n:m for n,m in masks.items() if n in available}
        check(observed[name], 'no common PLT requests')
        eager[name] = lookup['requests'](elf)
        print(name, 'matched', len(masks), 'retained', len(observed[name]), flush=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'program'
        stage.mkdir()
        for name, elf in files.items():
            weights = Counter(observed[name])
            prefix = eager[name].copy()
            if name == core:
                for app in apps:
                    prefix.extend(eager[app])
                    for symbol, mask in observed[app].items():
                        weights[symbol] |= mask
            streams = []
            for caller in (files if name == core else [name]):
                active = observed[caller]
                for phase in range(1, max(active.values()).bit_length()):
                    names = {n for n,m in active.items() if m & (1 << phase)}
                    if names:
                        streams.append((names, caller == name))
            hot = sorted(weights, key=lambda n: (weights[n] & -weights[n], weights[n], n))
            before = footprint(elf, streams)
            out = lookup['arrange'](elf, prefix + hot)
            check(eager_layout(elf, prefix) == eager_layout(out, prefix),
                  'requires the eager lookup layout as input')
            after = footprint(out, streams)
            print(name, 'phase pages', sum(before), sum(after),
                  'worse', sum(x>y for x,y in zip(after,before)), flush=True)
            target = stage/name
            use = sum(after) < sum(before) and all(x <= y for x, y in zip(after, before))
            target.write_bytes(out.b if use else elf.b)
            target.chmod(0o755)
        stage.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('training', type=Path)
    parser.add_argument('current', type=Path)
    parser.add_argument('reports', type=Path, help='matched reports named SONAME.tsv')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.training, args.current, {n:args.reports/(n+'.tsv') for n in (core,*apps)}, args.output)
