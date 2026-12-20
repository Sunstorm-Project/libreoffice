"""Relink standard desktop clients without replacing specialized object lists."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
clients = (here/'unwind-clients251.list').read_text().splitlines()
runtime = 'libstdc++.so.6'
alias = '__wrap__Unwind_Resume'


def build(root, provider):
    root.mkdir()
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as desk
    for mode in ('control', 'shared'):
        out = root/mode
        desk.logs = out/'logs'
        desk.logs.mkdir(parents=True)
        os.environ.pop('SST251_SHARED_UNWIND', None)
        source = desk.o/runtime
        if mode == 'shared':
            source = provider/runtime
            os.environ['SST251_SHARED_UNWIND'] = str(source)

        def strip(src, dst):
            subprocess.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded',
                            '-o', dst, src], check=True)

        def link(name):
            if desk.link(name, out):
                raise RuntimeError(desk.logs/name)
            image = out/name
            strip(image, out/(name+'.stripped'))
            (out/(name+'.stripped')).replace(image)

        strip(source, out/runtime)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(link, clients))


def stage(root, program, image, require):
    layout = runpy.run_path(str(here/'lookup-layout251.py'))
    elf = layout['Elf']
    streams = []
    for name in (layout['core'], *layout['apps']):
        streams.extend(layout['requests'](elf((program/name).read_bytes())))
    for name in (runtime, *clients):
        target = program/name
        control, candidate = (root/mode/name for mode in ('control', 'shared'))
        old, new = image(control), image(candidate)
        require(old.needed == new.needed, name)
        data = candidate.read_bytes()
        if name == runtime:
            # Earlier packing reordered symbols and their relocation indices.
            original, linked = elf(target.read_bytes()), elf(control.read_bytes())
            changed = {k for k in original.sec if original.bytes(k) != linked.bytes(k)}
            require(changed <= {'.hash', '.dynstr', '.dynsym', '.rela.dyn', '.rela.plt'}, changed)
            installed = image(target)
            require(installed.needed == old.needed and installed.defs == old.defs and
                    installed.refs == old.refs == new.refs and
                    installed.weak_refs == old.weak_refs == new.weak_refs and
                    alias not in old.defs and new.defs == old.defs | {alias}, name)
            provider = elf(data)
            data = layout['arrange'](provider, streams + layout['requests'](provider)).b
        else:
            require(target.read_bytes() == control.read_bytes(), ('custom client', name))
            require(runtime in new.needed and old.defs == new.defs and
                    new.refs - old.refs == {alias} and new.weak_refs <= old.weak_refs and
                    'dl_iterate_phdr' in old.refs - new.refs and
                    len(data) < control.stat().st_size, name)
        target.write_bytes(data)
    return (runtime, *clients)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
