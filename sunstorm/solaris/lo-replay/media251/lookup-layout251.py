"""Private SPARC ELF32 layout for the four suite DSOs, based on relocation order."""
import argparse
from collections import Counter, OrderedDict
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import struct

layout = runpy.run_path(str(Path(__file__).with_name('symbol-layout251.py')))
Elf, check = layout['Elf'], layout['check']
core = layout['CORE']
apps = layout['APPS']


def bucket(name, count):
    value = 0
    for char in name:
        value = (value << 4) + char
        high = value & 0xf0000000
        value = (value ^ (high >> 24)) & ~high
    return value % count


def relocations(elf):
    for section in ('.rela.dyn', '.rela.plt'):
        yield from struct.iter_unpack('>III', elf.bytes(section))


def requests(elf):
    # A run of relocations referring to the same symbol needs only one lookup.
    return list(dict.fromkeys(elf.names[info >> 8] for _, info, _ in
                              struct.iter_unpack('>III', elf.bytes('.rela.dyn')) if info >> 8))


def probe_table(elf):
    # One immutable image may supply many independent query streams.
    chains = dict(elf.chains())
    count = elf.word(elf.sec['.hash'][4])
    def probe(names):
        for name in names:
            for index in chains.get(bucket(name, count), []):
                yield index
                if elf.names[index] == name and elf.sy[index][-1]:
                    break
    return probe


def walk(elf, names):
    yield from probe_table(elf)(names)


def permute(elf, order):
    # Preserve locals, bucket membership, lookup order, PLT slot order and addends.
    count = len(elf.sy)
    first = elf.ds[7]
    check(sorted(order) == list(range(count)) and order[:first] == list(range(first)),
          'not a global symbol permutation')
    sections = list(elf.sec)
    deps = {k for k, h in elf.sec.items() if h[6] == sections.index('.dynsym')}
    expected = {'.hash', '.rela.dyn', '.rela.plt'}
    if '.gnu.version' in elf.sec:
        expected.add('.gnu.version')
    else:
        check(not {'.gnu.version_r', '.gnu.version_d'}.intersection(elf.sec),
              'missing symbol versions')
    check(deps == expected, deps)
    inverse = [0] * count
    for new, old in enumerate(order):
        inverse[old] = new
    data = bytearray(elf.b)
    for name, width in (('.dynsym', 16), ('.gnu.version', 2)):
        if name == '.gnu.version' and name not in deps:
            continue
        pos, length = elf.sec[name][4:6]
        check(length == count*width, name)
        table = elf.bytes(name)
        data[pos:pos+length] = b''.join(table[i*width:(i+1)*width] for i in order)
    pos = elf.sec['.hash'][4]
    nb, ns = elf.unpack('II', pos)
    check(ns == count and elf.sec['.hash'][5] == (nb+ns+2)*4, 'hash bounds')
    for i in range(nb+ns):
        j = i if i < nb else nb+inverse[i-nb]
        struct.pack_into('>I', data, pos+8+4*j, inverse[elf.word(pos+8+4*i)])
    for name in ('.rela.dyn', '.rela.plt'):
        pos, length = elf.sec[name][4:6]
        check(length % 12 == 0, name)
        for off in range(pos+4, pos+length, 12):
            info = elf.word(off)
            if info >> 8:
                struct.pack_into('>I', data, off, (inverse[info >> 8] << 8) | (info & 255))
    return type(elf)(bytes(data)), inverse


def arrange(elf, stream):
    chains = dict(elf.chains())
    nb = elf.word(elf.sec['.hash'][4])
    check(all(bucket(elf.names[i], nb) == k for k, seq in chains.items() for i in seq),
          'unexpected hash function')
    # Include the complete chain even when a definition terminates lookup early.
    keys = dict.fromkeys([bucket(name, nb) for name in stream] + list(chains))
    order = list(range(elf.ds[7])) + [i for k in keys for i in chains.get(k, [])]
    return place(elf, order)


def place(elf, order):
    chains = dict(elf.chains())
    strings = elf.pack({i: -j for j, i in enumerate(order)})
    out, inverse = permute(strings, order)
    check(permute(out, inverse)[0].b == strings.b, 'permutation did not round trip')
    check(dict(out.chains()) == {k: [inverse[i] for i in seq] for k, seq in chains.items()},
          'lookup order changed')
    for i, j in enumerate(inverse):
        check(elf.names[i] == out.names[j] and elf.sy[i][1:] == out.sy[j][1:],
              'symbol changed')
        if '.gnu.version' not in elf.sec:
            continue
        check(elf.unpack('H', elf.sec['.gnu.version'][4]+2*i) ==
              out.unpack('H', out.sec['.gnu.version'][4]+2*j), 'version changed')
    for (p, a, x), (q, b, y) in zip(relocations(elf), relocations(out), strict=True):
        check((p, a & 255, inverse[a >> 8], x) == (q, b & 255, b >> 8, y), 'relocation changed')
    return out


def model(elf, stream, capacity):
    # Limited model of reads of the symbol and name tables only, in file pages.
    return page_misses(elf, walk(elf, stream), capacity)


def page_misses(elf, indices, capacity):
    recent = OrderedDict()
    misses = 0
    for i in indices:
        start = elf.ss[4]+elf.sy[i][0]
        for page in [(elf.ds[4]+16*i)//4096, *range(start//4096, (start+len(elf.names[i]))//4096+1)]:
            if page in recent:
                recent.move_to_end(page)
            else:
                misses += 1
                recent[page] = True
                if len(recent) > capacity:
                    recent.popitem(last=False)
    return misses


# Exactly the private copies from the fixed media. Never rewrite system DSOs.
shared = ('libstdc++.so.6', 'libicuuc.so.78', 'libicui18n.so.78',
          'libxml2.so.16', 'libcairo-lo.so.2', 'libvclplug_genlo.so')


def arrange_shared(program, dest, streams):
    # The runtime linker probes dependencies for unresolved names, including
    # misses. Keep each hash chain intact and use the common startup prefix.
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    common = streams[core] + [s for app in apps for s in streams[app]]
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'program'
        stage.mkdir()
        for name in shared:
            elf = Elf((program/name).read_bytes())
            own = requests(elf)
            out = arrange(elf, common + own)
            runs = [streams[core] + own + streams[app] for app in apps]
            changes = []
            for pages in (32, 128, 256):
                pairs = [(model(elf, run, pages), model(out, run, pages)) for run in runs]
                print(name, pages, *(sum(column) for column in zip(*pairs)))
                changes.extend(after - before for before, after in pairs)
            # Stage a sparse overlay only when a workload improves and no
            # other modeled app or cache size regresses.
            if max(changes) > 0 or min(changes) >= 0:
                continue
            target = stage/name
            target.write_bytes(out.b)
            target.chmod(0o755)
        stage.rename(dest)


def cluster_collisions(elf, streams):
    # Distinct requested names can probe the same SysV chain. Pack these
    # chains together, keeping first-visit order within both groups.
    common = streams[core] + [symbol for app in apps for symbol in streams[app]]
    count = elf.word(elf.sec['.hash'][4])
    keys = {name: bucket(name, count) for name in common}
    frequency = Counter(keys.values())
    ordered = sorted(common, key=lambda name: frequency[keys[name]] < 2)
    candidate = arrange(elf, ordered)
    gains = []
    for name in (core, *apps):
        probe = streams[core] + (streams[name] if name != core else [])
        for capacity in (32, 128, 256):
            before = model(elf, probe, capacity)
            after = model(candidate, probe, capacity)
            print(name, capacity, before, after)
            gains.append(before - after)
    check(min(gains) >= 0 and max(gains) > 0, 'no consistent lookup improvement')
    return candidate


def refresh_shared(program):
    """Recompute private provider placement after the final suite link."""
    streams = [requests(Elf((program/name).read_bytes())) for name in (core, *apps)]
    for name in shared:
        target = program/name
        check(not target.is_symlink() and target.stat().st_nlink == 1, name)
        before = Elf(target.read_bytes())
        own = requests(before)
        prefix = streams[0] + own
        after = arrange(before, prefix + sum(streams[1:], []))
        # Preserve the independent provider's own access pattern as well
        # as the combined workloads. No substitution on a validation error.
        runs = [prefix + app for app in streams[1:]] + [own]
        changes = []
        for pages in (8, 32, 64, 128, 256):
            pairs = [(model(before, run, pages), model(after, run, pages)) for run in runs]
            changes.extend(new - old for old, new in pairs)
            print(name, pages, pairs, flush=True)
        if max(changes) <= 0 and min(changes) < 0:
            target.write_bytes(after.b)
            yield name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('program', type=Path)
    parser.add_argument('out', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--cluster-collisions', action='store_true',
                      help='stage only the core with repeated lookup chains grouped')
    mode.add_argument('--shared', action='store_true',
                        help='stage private dependencies against the existing suite layout')
    args = parser.parse_args()
    files = {name: Elf((args.program/name).read_bytes()) for name in (core, *apps)}
    streams = {name: requests(e) for name, e in files.items()}
    if args.cluster_collisions:
        image = cluster_collisions(files[core], streams)
        args.out.mkdir()
        target = args.out/core
        target.write_bytes(image.b)
        target.chmod(0o755)
        return
    if args.shared:
        return arrange_shared(args.program, args.out, streams)
    args.out.mkdir()
    for name, elf in files.items():
        stream = streams[name]
        if name == core:
            stream = stream + [s for app in apps for s in streams[app]]
        out = arrange(elf, stream)
        for app in apps if name == core else (name,):
            lookups = streams[core] + streams[app] if name == core else streams[app]
            for pages in (32, 128, 256):
                print(name, app, pages, model(elf, lookups, pages), model(out, lookups, pages))
        target = args.out/name
        target.write_bytes(out.b)
        target.chmod(0o755)


if __name__ == '__main__':
    main()
