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
