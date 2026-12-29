# SPDX-License-Identifier: MPL-2.0
"""Link file, configuration and locale services from their active object lists."""
import os
from pathlib import Path
import runpy
import subprocess
import sys

media = Path(__file__).resolve().parent
layout = runpy.run_path(str(media/'code-layout251.py'))
objects = runpy.run_path(str(media/'document-objects251.py'))
docs = ('libconfigmgrlo.so', 'libfilterconfiglo.so', 'libpackage2.so', 'libxstor.so', 'libi18npoollo.so')
hints = ('libfilterconfiglo.so', 'libpackage2.so', 'libucpfile1.so')
ordered = (*objects['targets'], 'libconfigmgrlo.so')


def train(reference, traces):
    # Validate the archived text before transferring phase membership by
    # unique function name. Never apply old addresses to an updated binary.
    for name in ordered:
        weights = layout['blocks']['weights'](reference/name, traces/name)
        if not weights:
            raise ValueError(name)
        print(name, len(weights))
        for key, (mask, _) in sorted(weights.items()):
            print(hex(mask), key)


def profiles():
    lines = iter((media/'document-phases251.list').read_text().splitlines())
    result = {}
    for name in ordered:
        lib, count = next(lines).split()
        if lib != name or int(count) <= 0:
            raise ValueError((name, lib, count))
        weights = {}
        for _ in range(int(count)):
            bits, key = next(lines).split()
            mask = int(bits, 16)
            if key in weights or not mask or mask & ~0xfffffffe:
                raise ValueError((lib, key))
            weights[key] = mask
        result[name] = weights
    if list(lines):
        raise ValueError('extra document profile')
    return result


def verify(folder, program):
    # The shared UCP link is still the runtime baseline. Its file source
    # changes enter through the ordered link only. Check after all symbol,
    # service and desktop passes so a late replacement cannot undo them.
    elf = runpy.run_path(str(media/'symbol-layout251.py'))['Elf']
    for name in sorted(set(ordered) | set(docs)):
        source = folder/('ordered' if name in ordered else 'shared')/name
        linked = elf(source.read_bytes())
        installed = elf((program/name).read_bytes())
        if (not linked.bytes('.text') or
                linked.bytes('.text') != installed.bytes('.text')):
            raise ValueError(('wrong document code', name))


def build(dest, provider, config, filters, package, locale, *, overlays_only=False):
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as desk
    dest.mkdir()
    desk.logs = dest/'logs'
    desk.logs.mkdir()
    # Check membership against gbuild before installing any replacement lists.
    objects['split'](dest/'objects', config, filters, package, overlays_only=overlays_only)
    lists = {'libconfigmgrlo.so':config/'objects.list',
             'libxstor.so':dest/'objects/xstor-plain.list'}
    if overlays_only:
        lists['libfilterconfiglo.so'] = dest/'objects/filter-plain.list'
        place = ('libucpfile1.so', 'libxstor.so', 'libconfigmgrlo.so', 'libfilterconfiglo.so')
        if locale is not None:
            demand = runpy.run_path(str(media/'locale-demand251.py'))
            lists[demand['pool']] = demand['prepare'](locale,dest/'locales',desk)
    else:
        lists.update({'libfilterconfiglo.so':filters/'objects.list',
                      'libpackage2.so':package/'package.list',
                      'libi18npoollo.so':locale/'main.list'})
        if set(lists) != set(docs):
            raise ValueError('review document service lists')
        place = ordered
    desk.liblists.update(lists)
    start = desk.start
    hint = desk.module_hint(dest, media)
    original = desk.flags

    def link(mode, name, extra=()):
        out = dest/mode
        out.mkdir(exist_ok=True)
        desk.start = [*start, hint] if name in hints else start
        desk.flags = [*original, *extra]
        if mode == 'control':
            os.environ.pop('SST251_SHARED_UNWIND', None)
        else:
            os.environ['SST251_SHARED_UNWIND'] = str(provider/'libstdc++.so.6')
        if mode not in ('control', 'unwind'):
            desk.flags.append('-Wl,-T,'+str(media/'readonly-frames251.ld'))
        omit = {'libicui18n.so.78'} if name == 'libi18npoollo.so' else ()
        if desk.link(name, out, omit=omit):
            raise RuntimeError((desk.logs/name).read_text()[-1500:])
        full = out/(name+'.full')
        (out/name).replace(full)
        subprocess.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', '-o',
                        out/name, full], check=True)
        return full

    for name in docs:
        if name not in lists:
            continue
        for mode in ('control', 'unwind', 'shared'):
            link(mode, name)
    if overlays_only and locale is not None:
        desk.flags = [*original, '-Wl,-T,'+str(media/'readonly-frames251.ld')]
        desk.start = start
        demand['link'](desk,dest/'locales',dest/'shared')
    weights = profiles()
    for name in place:
        if name == 'libucpfile1.so':
            # Compare ordered code against the same active source overlay.
            desk.liblists[name] = dest/'objects/plain.list'
        current = dest/'shared'/(name+'.full') if name in docs else link('baseline', name)
        desk.liblists[name] = dest/'objects'/(name+'.list')
        sectioned = link('sectioned', name)
        symbols = layout['functions'](sectioned)
        selected = {k:v for k,v in weights[name].items() if k in symbols}
        script = dest/(name+'.ld')
        layout['order'](script, symbols, selected)
        final = link('ordered', name, ['-Wl,--section-ordering-file='+str(script)])
        counts = layout['compare'](current, sectioned, final, selected, frames=True)
        print(name, len(selected), 'functions', counts[-1], 'pages',
              list(map(sum, zip(*counts[:-1]))), 'sum over phases', flush=True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['verify']:
        verify(*map(Path, sys.argv[2:]))
    elif sys.argv[1:2] == ['train']:
        train(*map(Path, sys.argv[2:]))
    else:
        sys.path.insert(0,str(media))
        build(*(Path(p).resolve() for p in sys.argv[1:]))
