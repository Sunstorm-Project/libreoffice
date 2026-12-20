"""Host-only SPARC private symbol experiment. Never write a package image."""
from collections import Counter
from pathlib import Path
import re
import runpy
import struct
import sys

ops = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, check = ops['Elf'], ops['check']
owners = b"""vcl comphelper basegfx svx SdrObject connectivity accessibility
SfxObjectShell svt utl sdr sfx EditEngine SfxBaseModel OutputDevice drawinglayer
ucbhelper Outliner tools weld EditView dbtools BrowseBox SfxViewShell OutlinerView
SdrModel SdrVirtObj SvXMLExport""".split()
prefixes = tuple(str(len(n)).encode() + n for n in owners)


def spelling(name):
    # Seven A..P digits contribute 0x45555551 plus a 28-bit integer.
    # Only the last digit can fold a high nibble in the SysV hash.
    value = ops['bucket'](name, 1 << 28)
    for high in (4, 5):
        digits = ((high << 28) | (value ^ (high << 4))) - 0x45555551
        if 0 <= digits < 1 << 28:
            result = bytes(65 + int(c, 16) for c in '%07x' % digits)
            check(ops['bucket'](result, 1 << 28) == value, name)
            return result


def inventory(tree):
    images = {}
    literals = set()
    for path in sorted(tree.rglob('*')):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if data.startswith(b'\x7fELF'):
            check(data[4:6] == b'\1\2' and data[16:18] in (b'\0\2', b'\0\3'), path)
            # Parse ET_EXEC for exclusion only. It can never be rewritten.
            image = Elf(data[:16] + b'\0\3' + data[18:])
            rel = path.relative_to(tree)
            images[rel] = (image, data[17] == 3 and rel.parent == Path('program'))
            pos, size = image.ss[4:6]
            data = data[:pos] + b'\0' + data[pos+size:]
        literals.update(re.findall(rb'_ZN[A-Za-z_0-9]+', data))
    return images, literals


def plan(images, literals):
    core = Path('program') / ops['core']
    definitions = Counter()
    imports = set()
    excluded = set(literals)
    names = set()
    for path, (image, private) in images.items():
        for i, (name, sym) in enumerate(zip(image.names, image.sy)):
            version = (image.unpack('H', image.sec['.gnu.version'][4]+2*i)[0]
                       if '.gnu.version' in image.sec else 1)
            names.add(name)
            if not private or version != 1:
                excluded.add(name)
            elif path == core and sym[3:5] == (18, 0) and 0 < sym[-1] < 0xff00:
                definitions[name] += 1
            elif sym[1:] == (0, 0, 18, 0, 0):
                imports.add(name)
            else:
                excluded.add(name)
    candidates = {n: spelling(n) for n in imports - excluded if definitions[n] == 1
                  and re.sub(rb'^_ZN[KVR]*', b'', n).startswith(prefixes)
                  and n.startswith(b'_ZN')}
    counts = Counter(candidates.values())
    return {n: t for n, t in candidates.items() if t and counts[t] == 1 and t not in names}


def pack(image, aliases):
    data = bytearray(image.b)
    pins = sorted((p, image.t.index(0, p)+1) for p in image.pinned())
    cursor = 1
    strings = {b'': 0}
    for i in sorted(range(len(image.sy)), key=lambda i: image.sy[i][0]):
        old = image.names[i]
        name = aliases.get(old, old)
        if name not in strings:
            size = len(name)+1
            for start, end in pins:
                if cursor < end and cursor+size > start:
                    cursor = end
            check(cursor+size <= len(image.t), 'string overflow')
            strings[name] = cursor
            pos = image.ss[4]+cursor
            data[pos:pos+size] = name+b'\0'
            cursor += size
        struct.pack_into('>I', data, image.ds[4]+16*i, strings[name])
    out = Elf(bytes(data))
    check(out.names == [aliases.get(n, n) for n in image.names], 'names')
    check(all(out.t[p:q] == image.t[p:q] for p, q in pins), 'pinned strings')
    check(all(a[1:] == b[1:] for a, b in zip(image.sy, out.sy)), 'symbol metadata')
    check(out.bytes('.hash') == image.bytes('.hash'), 'hash')
    return out


def main(tree):
    images, literals = inventory(tree)
    aliases = plan(images, literals)
    check(aliases, 'no candidates')
    core = Path('program') / ops['core']
    before = images[core][0]
    after = pack(before, aliases)
    consumers = probes = 0
    tested = set()
    for path, (image, private) in images.items():
        if not (aliases.keys() & set(image.names)):
            continue
        check(private, path)
        out = pack(image, aliases)
        consumers += 1
        original = ops['requests'](image)
        updated = ops['requests'](out)
        check(updated == [aliases.get(n, n) for n in original], path)
        ids = list(ops['walk'](before, original))
        check(ids == list(ops['walk'](after, updated)), path)
        probes += len(ids)
        if path.name in ops['apps']:
            seq = list(ops['walk'](before, ops['requests'](before))) + ids
            old, new = [[ops['page_misses'](e, seq, c) for c in (8, 32, 64, 128, 256)]
                        for e in (before, after)]
            print(path.name, old, new)
            check(all(x >= y for x, y in zip(old, new)), 'page regression')
            tested.add(path.name)
    check(tested == set(ops['apps']), 'missing application')
    print(len(images), 'images', consumers, 'participants', len(aliases), 'names', probes, 'core probes')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
