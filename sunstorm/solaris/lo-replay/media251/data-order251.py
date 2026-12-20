"""Group immutable SPARC input sections referenced by profiled functions.

Use static relocation edges as an approximation of references. Neither
executing a function nor reading a page proves any particular data access.
"""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import re
import runpy
import struct
import sys

order = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))
groups = ('.rodata', '.data.rel.ro')


def group(section):
    for prefix in groups:
        if section == prefix or section.startswith(prefix+'.'):
            return prefix
    return None


def visit(obj, path, scores, masks, links, definitions, external, include_plain=False):
    image, headers, names = order['sections'](path)
    if struct.unpack_from('>H', image, 16)[0] != 1:
        raise ValueError(path)
    sym = names.index('.symtab')
    table = headers[sym]
    strings = headers[table[6]][4]
    symbols = []
    plain = 0
    for off, _, _, info, _, index in struct.iter_unpack(
            '>IIIBBH', image[table[4]:table[4]+table[5]]):
        start = strings+off
        name = image[start:image.index(0, start)].decode()
        section = names[index] if index < len(names) else ''
        symbols.append((name, section))
        if include_plain and section == '.text' and info & 15 == 2:
            plain |= scores.get(name, (0,))[0]
        if info >> 4 in (1, 2) and name and group(section):
            definitions[name].add((obj, section))
    for h in headers:
        if h[1] != 4:  # SHT_RELA
            continue
        if h[6] != sym or h[9] != 12:
            raise ValueError((obj, 'unexpected relocation table'))
        src = names[h[7]]
        node = obj, src
        is_data = group(src)
        bits = scores.get(src.removeprefix('.text.'), (0,))[0] if src.startswith('.text.') else 0
        if src == '.text':
            bits = plain
        if not is_data and not bits:
            continue
        indices = {i >> 8 for _, i, _ in struct.iter_unpack('>III', image[h[4]:h[4]+h[5]])}
        for i in indices:
            target, section = symbols[i]
            if is_data:
                # A dispatch table can reference an observed out-of-line function.
                mask = scores.get(target, (0,))[0]
                if section.startswith('.text.'):
                    mask |= scores.get(section[6:], (0,))[0]
                if mask:
                    masks[node] |= mask
                if group(section):
                    links[node].add((obj, section))
            elif group(section):
                masks[obj, section] |= bits
            elif not section and target:
                external[target] |= bits


def references(objects, scores, include_plain=False):
    definitions, links = defaultdict(set), defaultdict(set)
    masks, external = defaultdict(int), defaultdict(int)
    for obj, path in objects:
        visit(obj, path, scores, masks, links, definitions, external, include_plain)
    for symbol, mask in external.items():
        for key in definitions.get(symbol, ()):
            masks[key] |= mask
    # One extra edge reaches the name via an RTTI object or a string
    # through a pointer. Do not walk the whole type hierarchy.
    for node, mask in list(masks.items()):
        for key in links.get(node, ()):
            masks[key] |= mask
    return masks


def emit(changes, scores, archives):
    masks = references(order['inputs'](changes, archives), scores)
    for dest in groups:
        rows = sorted((-bits.bit_count(), bits, obj, section)
                      for (obj, section), bits in masks.items()
                      if group(section) == dest and re.fullmatch(r'[A-Za-z0-9_.$]+', section))
        if not rows:
            raise ValueError('no references for '+dest)
        print(dest, len(rows), file=sys.stderr)
        print(dest+' : {')
        for _, _, obj, section in rows:
            print('  '+obj+'('+section+')')
        print('}')


if __name__ == '__main__':
    parser = ArgumentParser()
    for key in ('reference','profile','changes'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--archive', type=Path, action='append', default=[])
    args = parser.parse_args()
    emit(args.changes, order['weights'](args.reference, args.profile), args.archive)
