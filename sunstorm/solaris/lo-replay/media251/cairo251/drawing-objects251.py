# SPDX-License-Identifier: MPL-2.0
"""Replay the configured SPARC graphics objects with separate text sections."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import shlex
import subprocess
import sys


def rebuild(tree, out, name, target, count, changed):
    build = tree/name/'builddir'
    line, = [x for x in (build/'build.ninja').read_text().splitlines()
             if x.startswith('build '+target+': c_LINKER ')]
    objects = line.split('|')[0].split()[3:]
    recipes = json.loads((build/'compile_commands.json').read_text())
    names = [Path(x).name for x in objects]
    if len(objects) != count or len(set(names)) != count or not set(changed) <= set(names):
        raise ValueError(('review '+name, names))
    folders = [out/name/m for m in ('control', 'trial', 'sectioned')]
    for folder in folders:
        folder.mkdir(parents=True)

    def compile_unit(path):
        row, = [r for r in recipes if r['output'] == path]
        args = shlex.split(row['command'])
        if (Path(row['directory']) != build or args[0] != 'sparc-sun-solaris2.7-gcc'
                or not {'-mcpu=v7', '-Os', '-fPIC'} <= set(args)
                or args[-2:] != ['-c', row['file']] or args[args.index('-o')+1] != path):
            raise ValueError(path)
        base = args[:args.index('-MD')]
        obj = Path(path).name
        for folder in folders:
            mode = folder.name
            dest = folder/obj
            source = row['file']
            flags = []
            if obj in changed and (name == 'cairo' or mode != 'control'):
                source = changed[obj]
                # Only the historical control contains this temporary
                # __FILE__ spelling. The shipped link uses the source path.
                original = '/tmp/read302.dqv07ZlV' if mode == 'control' else '../src'
                flags.append('-ffile-prefix-map='+str(source.parent)+'='+original)
            if mode == 'sectioned':
                flags.append('-ffunction-sections')
            if mode == 'trial' and obj not in changed:
                dest.hardlink_to(folders[0]/obj)
                continue
            subprocess.run([*base, *flags, '-c', source, '-o', dest], cwd=build, check=True)
            if (mode == 'control' and source == row['file']
                    and dest.read_bytes() != (build/path).read_bytes()):
                raise ValueError(('changed graphics control', path))

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(compile_unit, objects))
    for folder in folders:
        (folder/'objects').write_text(''.join(str(folder/n)+'\n' for n in names))
    print(name, count, 'objects')


if __name__ == '__main__':
    tree, dest = map(Path, sys.argv[1:])
    rebuild(tree, dest, 'pixman', 'pixman/libpixman-1.so.0.46.4', 32,
            {'pixman-glyph.c.o': dest/'glyph.c'})
    rebuild(tree, dest, 'cairo', 'src/libcairo-lo.so.2.11804.4', 137, {
        'cairo-xlib-visual.c.o': dest/'cairo-xlib-visual.c',
        'cairo-xlib-surface.c.o': dest/'cairo-xlib-surface.c',
        'cairo-scaled-font.c.o': dest/'glyphs/bounded.c',
        'cairo-fallback-compositor.c.o': dest/'bands251.c'})
