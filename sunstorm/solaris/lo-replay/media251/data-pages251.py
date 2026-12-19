"""Count pages touched by named, uniquely matched data objects in linked files."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import re
import runpy
import struct

api = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))


def objects(path):
    image, headers, names = api['sections'](path)
    symbols = headers[names.index('.symtab')]
    strings = headers[symbols[6]][4]
    count = Counter()
    found = {}
    for off, addr, size, info, _, idx in struct.iter_unpack(
            '>IIIBBH', image[symbols[4]:symbols[4]+symbols[5]]):
        if idx >= len(names) or not size or (info & 15) != 1:
            continue
        if names[idx] not in ('.rodata', '.data.rel.ro'):
            continue
        start = strings+off
        name = image[start:image.index(0, start)].decode()
        key = names[idx], name
        count[key] += 1
        h = headers[idx]
        if not h[3] <= addr < addr+size <= h[3]+h[5]:
            raise ValueError((path, name))
        found[key] = addr-h[3]+h[4], size
    return {k:v for k,v in found.items() if count[k] == 1}


def pages(table, keys):
    result = set()
    for k in keys:
        pos, size = table[k]
        result.update(range(pos//4096, (pos+size+4095)//4096))
    return len(result)


def compare(control, candidate, order):
    a, b = objects(control), objects(candidate)
    targets = set()
    for line in order.read_text().splitlines():
        m = re.search(r'\((\.rodata|\.data\.rel\.ro)(?:\.local)?\.([\w.$]+)\)$', line)
        if m:
            targets.add(m.groups())
    matched = targets & a.keys() & b.keys()
    if not matched:
        raise ValueError('no matched data')
    for section in ('.rodata', '.data.rel.ro'):
        keys = {k for k in matched if k[0] == section}
        if any(a[k][1] != b[k][1] for k in keys):
            raise ValueError('matched object changed size')
        print(section, len(keys), sum(a[k][1] for k in keys), pages(a, keys), pages(b, keys))


if __name__ == '__main__':
    parser = ArgumentParser()
    for key in ('control','candidate','order'):
        parser.add_argument(key, type=Path)
    compare(**vars(parser.parse_args()))
