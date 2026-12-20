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


def font_recipe():
    return runpy.run_path(str(here/'cairo251/one-font.py'))


def build(root, provider, *font_inputs):
    root.mkdir()
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as desk
    names = clients
    plugin = None
    if font_inputs:
        fonts, ui, filters = font_inputs
        recipe = font_recipe()
        plugin = recipe['plugin']
        names = [name for name in recipe['clients'] if name != plugin]
        desk.liblists[recipe['plugin']] = ui/'native-gen.list'
        desk.liblists[recipe['writer']] = filters/'writerfilter.list'
        index, = [i for i, a in enumerate(desk.archives) if a.name == 'libfreetype.a']
        desk.archives[index:index+1] = ['-Wl,--push-state,--as-needed',
                                       fonts/'shared'/recipe['fc'], '-Wl,--pop-state']
    for mode in ('control', 'shared'):
        out = root/mode
        desk.logs = out/'logs'
        desk.logs.mkdir(parents=True)
        os.environ.pop('SST251_SHARED_UNWIND', None)
        source = desk.o/runtime
        if mode == 'shared':
            if os.getenv('SST251_READONLY_FRAMES') == '1':
                desk.flags = [*desk.flags, '-Wl,-T,'+str(here/'readonly-frames251.ld')]
            source = provider/runtime
            os.environ['SST251_SHARED_UNWIND'] = str(source)

        def strip(src, dst):
            subprocess.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded',
                            '-o', dst, src], check=True)

        def link(name):
            native = name == plugin
            if desk.link(name, out, omit={'libepoxy.so'} if native else ()):
                raise RuntimeError(desk.logs/name)
            image = out/name
            strip(image, out/(name+'.stripped'))
            (out/(name+'.stripped')).replace(image)

        strip(source, out/runtime)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(link, names))
        if font_inputs:
            # Native Motif dependencies precede the usual C++ runtime.
            original = desk.deps
            desk.deps = ['/opt/sysroot-build/usr/dt/lib/libXm.so.3', '-lXt', '-lX11', *original]
            try:
                link(plugin)
            finally:
                desk.deps = original


def stage(root, program, image, require, fonts=None):
    layout = runpy.run_path(str(here/'lookup-layout251.py'))
    elf = layout['Elf']
    streams = []
    for name in (layout['core'], *layout['apps']):
        streams.extend(layout['requests'](elf((program/name).read_bytes())))
    sources = dict.fromkeys((runtime, *clients), root)
    if fonts:
        for mode in ('control', 'shared'):
            require((fonts/mode/runtime).read_bytes() == (root/mode/runtime).read_bytes(),
                    'Mismatched font client runtime')
        sources.update(dict.fromkeys(font_recipe()['clients'], fonts))
    for name, source in sources.items():
        target = program/name
        control, candidate = (source/mode/name for mode in ('control', 'shared'))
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
    return tuple(sources)


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
