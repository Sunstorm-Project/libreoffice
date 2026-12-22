# SPDX-License-Identifier: MPL-2.0
"""Rebuild stock editor contributors to the duplicated SPARC UNO type bodies."""
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
types = runpy.run_path(str(here/'type-desktop251.py'))
editors = ('sc', 'sd', 'sw')


def contributes(obj, groups):
    image, headers, names = types['blocks']['sections'](obj)
    table = headers[names.index('.symtab')]
    strings = headers[table[6]][4]
    for offset, _, length, info, _, section in struct.iter_unpack(
            '>IIIBBH', image[table[4]:table[4]+table[5]]):
        if info != 2 or not length or not section:
            continue
        start = strings+offset
        if (image[start:image.index(0, start)].decode(), length) in groups:
            return True
    return False


def collect(build, split, links):
    stock = build/'workdir/CxxObject'
    counts = {}
    units = {}
    objects = {}
    for module in editors:
        name = 'lib'+module+'lo.so'
        groups = types['duplicates'](links/(name+'.stripped'), links/name)
        rows = (links/(name+'.list')).read_text().split()
        count = 0
        for obj in map(Path, rows):
            if obj.is_relative_to(stock):
                root, options = stock, 'stock'
            elif obj.is_relative_to(split):
                root, options = split, 'stock+split'
            else:
                # Generated sources and application-specific overrides must
                # retain their own recipes and private includes.
                continue
            if not contributes(obj, groups):
                continue
            rel = obj.relative_to(root)
            if (rel in objects or obj.suffix != '.o' or rel.parts[0] != module
                    or '..' in rel.parts or rows.count(str(obj)) != 1):
                raise ValueError(obj)
            objects[rel] = obj
            units[rel] = (str(rel.with_suffix('')), None, options)
            count += 1
        counts[module] = count
    if counts != {'sw': 117, 'sc': 83, 'sd': 83}:
        raise ValueError(('review editor type contributors', counts))
    print(counts, flush=True)
    return units, objects


def orders(links, out, objects):
    for module in editors:
        prefix = 'lib'+module+'lo.so.'
        replacements = {str(src): str(out/'trial'/rel) for rel, src in objects.items()
                        if rel.parts[0] == module}
        for kind in ('list', 'ld'):
            name = prefix+kind
            rows = (links/name).read_text().splitlines(keepends=True)
            with (out/name).open('x') as stream:
                for row in rows:
                    if kind == 'list':
                        row = ' '.join(replacements.get(s, s) for s in row.split())+'\n'
                    else:
                        path, sep, selector = row.lstrip().partition('(')
                        if sep and path in replacements:
                            row = row.replace(path, replacements[path], 1)
                    stream.write(row)


def rebuild(src, build, split, links, out, jobs):
    units, objects = collect(build, split, links)
    types['compile_pairs'](src, build, None, units, objects, out, jobs, editors)
    orders(links, out, objects)


if __name__ == '__main__':
    if len(sys.argv) != 7:
        raise SystemExit('SRC BUILD SPLIT_OBJECTS LINK_INPUTS OUT JOBS')
    rebuild(*(Path(p).resolve() for p in sys.argv[1:6]), int(sys.argv[6]))
