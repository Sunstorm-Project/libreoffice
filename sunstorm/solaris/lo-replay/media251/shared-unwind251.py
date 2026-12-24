"""Relink standard desktop clients without replacing specialized object lists."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys

here = Path(__file__).resolve().parent
clients = (here/'unwind-clients251.list').read_text().splitlines()
services = (here/'service-unwind251.list').read_text().splitlines()
registry = ('libunoidllo.so', 'libuno_cppuhelpergcc3.so.3', 'libbootstraplo.so',
            'libsstlegacy.so', 'libsstidl.so')
# Historical media reserved the size of the untrimmed ICU files.
padding = {'libicuuc.so.78': 202000, 'libicui18n.so.78': 1083184}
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


def contract(obj):
    # Retain data sizes, binding, type, visibility, SONAME and the
    # dependency search order, including the versioned UNO libraries.
    exports = sorted((name, info, other, size if info & 15 == 1 else 0)
                     for name, (_, _, size, info, other, idx) in zip(obj.names, obj.sy)
                     if idx and info >> 4)
    libs = [(tag, obj.t[i:obj.t.index(0, i)]) for tag, i in
            struct.iter_unpack('>II', obj.bytes('.dynamic')) if tag in (1, 14)]
    return exports, libs


def verify_services(folder, image, require, names):
    frames = runpy.run_path(str(here/'check-readonly-frames251.py'))
    totals = [0, 0, 0]
    for name in names:
        base, unwind, shared = (folder/mode/name for mode in ('control', 'unwind', 'shared'))
        a, b = map(image, (unwind, shared))
        require(all(getattr(a, k) == getattr(b, k) for k in ('needed', 'defs', 'refs', 'weak_refs')),
                ('frame link interface', name))
        old, middle, new = (frames['Elf'](f.read_bytes()) for f in (base, unwind, shared))
        require(contract(old) == contract(middle) == contract(new), ('service interface', name))
        left, count, writable = frames['normalized'](middle, False)
        right, other, remaining = frames['normalized'](new, True)
        require(left == right and count == other and remaining < writable,
                ('service frame change', name))
        saved = old.sec['.text'][5] - new.sec['.text'][5]
        require(saved == 26028, ('review unwinder code change', name, saved))
        totals[0] += saved
        totals[1] += count
        totals[2] += writable - remaining
    print('shared service text removed, frame records checked, writable bytes removed', *totals)


def stage_order(folder, program, ordered, image, elf, require):
    # Pin each pair of input and ordered links whose code, call and frame mappings
    # were checked against the corresponding unplaced links.
    digests = {
        'libconfigmgrlo.so': '811aaa12142ca2cd325700ee1e59ad20c8ee8bee570b12d30c392857db5a80a5',
        'libfilterconfiglo.so': 'a74151c93b0644756de9390ec39d40fe8199832f3195808f2335feb2b22aa019',
        'libpackage2.so': 'c9a6fd612f594c7e2ef1c7f0a4535e55704174002733d3bfd0f65ab2bea321ef',
        'libstocserviceslo.so': 'c11ebc55f2679409f79db7aa55dd5bb33cdfb8f1959417a6ea36c91c93608834',
        'libucb1.so': '0d4882ac0f3ddd7c15f5a0d795fcf5f5c9a365ea8ded04528b7325b77cd6d13d',
        'libucpfile1.so': 'b4e0a57513a36be7f503ac1687e44dd1c1dfe4cc63f850405af0110ca2031911',
        'libxstor.so': '2a3a083fc03ab1cbdd72a6917a348ba57c224d9103eb71ffbfc0dd3223532674',
    }
    require(set(ordered) == digests.keys(), 'document coverage')
    for name in ordered:
        path = program/name
        candidate = folder/'ordered'/name
        data = candidate.read_bytes()
        prior = path.read_bytes()
        require(sha256(prior + data).hexdigest() == digests[name], ('review document pair', name))
        old, new = image(path), image(candidate)
        require(all(getattr(old, k) == getattr(new, k) for k in ('needed', 'defs', 'refs', 'weak_refs'))
                and contract(elf(prior)) == contract(elf(data)), ('document interface', name))
        path.write_bytes(data)


def overlay_baseline(source, name, image, elf, require):
    # Reproduce the unmodified link before checking the three private links.
    reviewed = {
        'libuno_cppuhelpergcc3.so.3': '102aa9cb3022f4c19c4f5fb1720d32e218dcf265cba22b03ef4967e5d320d6db',
        'libxmlreaderlo.so': '0d26428161cad1c5ddb716819ae9e5b8c28a3b9a9608835a9e57c23cdf86e425',
    }
    base, control, unwind, shared = (source/mode/name for mode in
                                    ('baseline', 'control', 'unwind', 'shared'))
    data = base.read_bytes()
    expected = control.read_bytes()
    digest = sha256(data + expected + unwind.read_bytes() + shared.read_bytes()).hexdigest()
    require(digest == reviewed[name], ('review private registry links', name))
    original, current = image(base), image(control)
    require(all(getattr(original, k) == getattr(current, k)
                for k in ('needed', 'defs', 'refs', 'weak_refs'))
            and contract(elf(data)) == contract(elf(expected)), ('private registry interface', name))
    return data


def stage(root, program, image, require, fonts=None, service_links=None,
          documents=None, registry_links=None):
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
    if documents:
        recipe = runpy.run_path(str(here/'document-link251.py'))
    groups = ((service_links, services, 11), (registry_links, registry, 5),
              (documents, recipe['docs'] if documents else (), 5))
    for folder, names, count in groups:
        if folder:
            require(len(names) == len(set(names)) == count and not set(names).intersection(sources),
                    ('overlapping or missing runtime clients', folder))
            verify_services(folder, image, require, names)
            sources.update(dict.fromkeys(names, folder))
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
            expected = control.read_bytes()
            if name == 'libuno_cppu.so.3':
                # Check the unmodified gbuild link against the base tree
                # before accepting the compact directory in all three links.
                baseline = source/'baseline'/name
                original = image(baseline)
                require(original.needed == old.needed and original.defs == old.defs and
                        original.weak_refs == old.weak_refs and
                        original.refs - old.refs == {'_ZNSt8__detail15_List_node_base9_M_unhookEv'} and
                        not old.refs - original.refs and
                        contract(elf(baseline.read_bytes())) == contract(elf(expected)),
                        'type directory interface changed')
                expected = baseline.read_bytes()
            elif name in ('libuno_cppuhelpergcc3.so.3', 'libxmlreaderlo.so'):
                expected = overlay_baseline(source, name, image, elf, require)
            elif name in services:
                expected += bytes(padding.get(name, 0))
            require(target.read_bytes() == expected, ('custom client', name))
            require(runtime in new.needed and old.defs == new.defs and
                    new.refs - old.refs == {alias} and new.weak_refs <= old.weak_refs and
                    'dl_iterate_phdr' in old.refs - new.refs and
                    len(data) < control.stat().st_size, name)
        target.write_bytes(data)
    if documents:
        stage_order(documents, program, recipe['ordered'], image, elf, require)
    return tuple(sources)


if __name__ == '__main__':
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
