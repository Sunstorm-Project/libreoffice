"""Group relocation lookup strings after final SPARC definition indexing."""
from pathlib import Path
import runpy

ops = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
core, apps = ops['core'], ops['apps']


def stage(program):
    streams = {n: ops['requests'](ops['Elf']((program/n).read_bytes())) for n in (core,*apps)}
    for name in (core,*apps):
        path = program/name
        before = ops['Elf'](path.read_bytes())
        runs = [streams[name]]
        if name == core:
            runs = [streams[core]+streams[app] for app in apps]
        # Include failed probes and chain collisions. Keep the earlier
        # locality ordering within both groups and leave suffixes shared.
        hot = {i for run in runs for i in ops['walk'](before,run)}
        weights = {i: (len(before.t) if i in hot else 0)-s[0]
                   for i,s in enumerate(before.sy)}
        # pack checks exact names, symbol attributes, pinned strings and
        # every byte outside st_name offsets and the existing string table.
        after = before.pack(weights)
        for run in runs:
            for pages in (8,32,64,128,256):
                old,new = (ops['model'](elf,run,pages) for elf in (before,after))
                ops['check'](new <= old, (name,pages,old,new))
                print(name,pages,old,new)
        path.write_bytes(after.b)
        yield name


def mixed(elf, include_plt):
    """Visit relocation source symbols as well as their local lookup chains."""
    chains = dict(elf.chains())
    count = elf.word(elf.sec['.hash'][4])
    for i in dict.fromkeys(info >> 8 for _, info, _ in ops['relocations'](elf)
                           if info >> 8 and (include_plt or info >> 8 in elf.now)):
        yield i
        name = elf.names[i]
        for j in chains.get(ops['bucket'](name, count), ()):
            yield j
            if name == elf.names[j] and elf.sy[j][-1]:
                break


def modules(program):
    common = ops['requests'](ops['Elf']((program/core).read_bytes()))
    for name in apps:
        path = program/name
        before = ops['Elf'](path.read_bytes())
        own = ops['requests'](before)
        # The definition index leaves imports outside the bucket chains.
        # Retain all of them after the definitions visited in lookup order.
        order = list(dict.fromkeys([*range(before.ds[7]), *ops['walk'](before, own),
                                   *range(len(before.sy))]))
        after = ops['place'](before, order)
        lazy = list(dict.fromkeys(before.names[info >> 8]
                                  for _, info, _ in ops['relocations'](before) if info >> 8))
        changes = []
        for tag, stream in [('own', own), ('common', common+own), ('all', lazy),
                            ('source', None), ('source-all', None)]:
            for pages in (8, 32, 64, 128, 256):
                pair = [ops['page_misses'](e, mixed(e, tag == 'source-all')
                                           if stream is None else ops['walk'](e, stream), pages)
                        for e in (before, after)]
                print(name, tag, pages, *pair)
                changes.append(pair[1]-pair[0])
        ops['check'](max(changes) <= 0 and min(changes) < 0, (name, 'module lookup regression'))
        path.write_bytes(after.b)
        yield name


def source_names(program):
    """Keep common probe names together, then group remaining relocation sources."""
    streams = {n: ops['requests'](ops['Elf']((program/n).read_bytes())) for n in (core,*apps)}
    for name in (core, 'libicui18n.so.78', 'libvclplug_genlo.so', 'libcairo-lo.so.2'):
        path = program/name
        before = ops['Elf'](path.read_bytes())
        prefix = streams[core] + ([] if name == core else ops['requests'](before))
        runs = [prefix + streams[app] for app in apps]
        hot = {i for run in runs for i in ops['walk'](before, run)}
        original = sorted(range(len(before.sy)), key=lambda i: before.sy[i][0])
        order = dict.fromkeys([*(i for i in original if i in hot),
                               *(info >> 8 for _, info, _ in ops['relocations'](before) if info >> 8),
                               *original])
        after = before.pack({i: -j for j, i in enumerate(order)})

        def costs(e):
            groups = [list(ops['walk'](e, run)) for run in runs]
            groups.extend(list(mixed(e, all_calls)) for all_calls in (False, True))
            return [ops['page_misses'](e, group, pages)
                      for group in groups for pages in (8, 32, 64, 128, 256)]

        changes = [b-a for a, b in zip(costs(before), costs(after), strict=True)]
        print(name, 'source deltas', changes)
        ops['check'](max(changes) <= 0 and min(changes) < 0, (name, 'source lookup regression'))
        path.write_bytes(after.b)
        yield name
