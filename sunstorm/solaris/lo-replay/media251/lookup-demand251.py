"""Offline SPARC SysV lookup placement for the private suite images."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import runpy
import struct
from tempfile import TemporaryDirectory

lib = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, check, core, apps = (lib[k] for k in ('Elf', 'check', 'core', 'apps'))


def by_name(elf):
    # Distinct names can trade places in a bucket. Keep all alternatives
    # for an identical spelling in original order, including symbol versions.
    result = defaultdict(list)
    count = elf.word(elf.sec['.hash'][4])
    for key, chain in elf.chains():
        for i in chain:
            check(lib['bucket'](elf.names[i], count) == key, 'wrong bucket')
            result[elf.names[i]].append(i)
    return result


def promote(elf, streams, later):
    check('.gnu.hash' not in elf.sec, 'expected only SysV hash')
    freq = Counter(n for run in streams for n in set(run))
    data = bytearray(elf.b)
    off = elf.sec['.hash'][4]
    nb, ns = elf.unpack('II', off)
    check(elf.sec['.hash'][5] == (nb+ns+2)*4, 'hash bounds')
    for key, chain in elf.chains():
        seq = sorted(chain, key=lambda i: -freq[elf.names[i]])
        struct.pack_into('>I', data, off+8+4*key, seq[0])
        for i, nxt in zip(seq, seq[1:]+[0]):
            struct.pack_into('>I', data, off+8+4*(nb+i), nxt)
    out = Elf(bytes(data))
    check(by_name(elf) == by_name(out), 'lookup alternatives changed')
    probes = [list(lib['walk'](out, stream)) for stream in streams]
    seen = Counter(i for probe in probes for i in set(probe))
    first = dict.fromkeys(i for probe in probes for i in probe)
    order = list(range(elf.ds[7])) + sorted(first, key=lambda i: -seen[i])
    # Keep cold probes together in first-call order after the startup set.
    cold = [list(lib['walk'](out, stream)) for stream in later]
    extra = dict.fromkeys(i for probe in cold for i in probe if i not in first)
    order.extend(extra)
    first.update(extra)
    order.extend(i for i in range(elf.ds[7], ns) if i not in first)
    return lib['place'](out, order)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('program', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    images = {n: Elf((args.program/n).read_bytes()) for n in (core, *apps)}
    startup = {n: lib['requests'](e) for n,e in images.items()}
    lazy = {n: list(dict.fromkeys(e.names[i >> 8] for _,i,_ in
                   struct.iter_unpack('>III', e.bytes('.rela.plt')) if i >> 8))
            for n,e in images.items()}
    with TemporaryDirectory(dir=args.out.parent) as temp:
        stage = Path(temp)/'program'
        stage.mkdir()
        generate(images, startup, lazy, stage)
        if args.out.exists() or args.out.is_symlink():
            raise FileExistsError(args.out)
        stage.rename(args.out)


def generate(images, startup, lazy, stage):
    for n, elf in images.items():
        runs = {app: startup[core]+startup[app] for app in (apps if n == core else (n,))}
        out = promote(elf, list(runs.values()), [lazy[core]+lazy[app] for app in runs])
        for app, run in runs.items():
            for kind, names in [('startup', run), ('with-plt', run+lazy[core]+lazy[app])]:
                row = []
                for image in (elf, out):
                    row.append([sum(1 for _ in lib['walk'](image, names))] +
                               [lib['model'](image, names, cap) for cap in (32,128,256)])
                print(n, app, kind, *row[0], '->', *row[1])
                check(all(a >= b for a,b in zip(*row)), (n, app, kind, row))
        target = stage/n
        target.write_bytes(out.b)
        target.chmod(0o755)


if __name__ == '__main__':
    main()
