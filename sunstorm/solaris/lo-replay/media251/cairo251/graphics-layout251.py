# SPDX-License-Identifier: MPL-2.0
"""Place separately compiled graphics functions using the matching SS2 control."""
from collections import Counter
from pathlib import Path
import re
import runpy
import struct
import sys

root = Path(__file__).resolve().parent.parent
blocks = runpy.run_path(str(root/'block-order251.py'))


profiles = {'font': (692, 602), 'cairo': (680, 680), 'pixman': (101, 101)}


def functions(path):
    rows = sorted(blocks['functions'](path))
    # Only unique symbols are eligible for ordering. Local names shared
    # across units stay in input order and are checked by occurrence.
    counts = Counter(name for name, _, _ in rows)
    seen = Counter()
    result = {}
    for name, pos, size in rows:
        seen[name] += 1
        key = name if counts[name] == 1 else (name, seen[name])
        result[key] = pos, size
    if not result:
        raise ValueError('missing graphics symbols')
    return result


def train(control, trace):
    # Keep only phase membership for named functions. The normal build
    # needs neither a guest nor the original execution trace.
    weights = blocks['weights'](control, trace)
    if not weights:
        raise ValueError('missing profile')
    with trace.open() as stream:
        print(stream.readline().strip())
    for name, (mask, _) in sorted(weights.items()):
        print(name, hex(mask))


def profile(work, lib):
    path = Path(__file__).with_name(lib+'-phases251.list')
    header, *rows = path.read_text().splitlines()
    reference = {name for name, _, _ in blocks['functions'](work/'control/linked', header.split())}
    weights = {}
    for row in rows:
        name, bits = row.split()
        mask = int(bits, 16)
        if (name not in reference or name in weights or not mask or mask & ~0xfffffffe
                or not re.fullmatch(r'[a-zA-Z0-9_.$]+', name)):
            raise ValueError(row)
        weights[name] = mask
    trial = functions(work/'trial/linked')
    selected = {name: mask for name, mask in weights.items() if name in trial}
    if (len(weights), len(selected)) != profiles[lib]:
        raise ValueError(('review graphics profile', len(weights), len(selected)))
    return trial, selected


def order(work, lib='font'):
    trial, weights = profile(work, lib)
    # Give widely shared functions the first pages. Keep adjacent functions
    # from the same object together within each group of identical masks.
    selected = sorted(weights, key=lambda k: (-weights[k].bit_count(), weights[k], trial[k][0]))
    with (work/'order.ld').open('x') as out:
        print('.text : {', file=out)
        for name in selected:
            print('  *(.text.'+name+')', file=out)
        print('}', file=out)


def pages(symbols, weights, bit):
    # Count every page intersecting a selected function. This overestimates
    # the ranges reached on paths through only part of a large function.
    pages = set()
    for name, mask in weights.items():
        if mask & bit:
            pos, size = symbols[name]
            pages.update(range(pos//4096, (pos+size+4095)//4096))
    return len(pages)


def verify_code(old, new, before, after):
    # Check exported values, relative slots and direct calls against the
    # corresponding function in the new link, including local functions.
    elf = runpy.run_path(str(root/'symbol-layout251.py'))['Elf']
    a, b = (elf(p.read_bytes()) for p in (old, new))
    moved = {}
    for name, (pos, _) in before.items():
        dest = after[name][0]
        if moved.setdefault(pos, dest) != dest:
            raise ValueError(('separated aliases', name))

    def helper(image, name):
        names = image.bytes('.strtab')
        address, = [p for i, p, size, *_ in struct.iter_unpack('>IIIBBH', image.bytes('.symtab'))
                    if not size and names.startswith(name+b'\0', i)]
        return address

    for label in (b'__sparc_get_pc_thunk.l7', b'frame_dummy', b'__do_global_dtors_aux'):
        moved[helper(a, label)] = helper(b, label)
    text = list(a.sec).index('.text')
    for name, header in a.sec.items():
        if not header[2] & 2:
            continue
        if header != b.sec[name]:
            raise ValueError(('changed section layout', name))
        if name in ('.text', '.dynsym', '.rela.dyn', '.init', '.fini', '.dynamic'):
            continue
        if header[1] != 8 and a.bytes(name) != b.bytes(name):
            raise ValueError(('changed allocated section', name))
    for (i, addr, size, info, other, idx), actual in zip(a.sy, b.sy, strict=True):
        target = moved[addr] if info & 15 == 2 and idx == text else addr
        if actual != (i, target, size, info, other, idx):
            raise ValueError(('changed dynamic symbol', i))
    for name, fmt, kind in (('.rela.dyn', '>III', 22), ('.dynamic', '>II', 12)):
        rows = [struct.iter_unpack(fmt, obj.bytes(name)) for obj in (a, b)]
        for expected, actual in zip(*rows, strict=True):
            if expected != actual and (expected[-2] != kind or expected[:-1] != actual[:-1]
                                       or moved.get(expected[-1]) != actual[-1]):
                raise ValueError((name, expected, actual))

    def code(label, p, q, size):
        for i in range(0, size, 4):
            x, y = a.word(p+i), b.word(q+i)
            if x >> 30 == 1:
                target = (p+i+4*x) & 0xffffffff
                if y >> 30 != 1 or (q+i+4*y) & 0xffffffff != moved.get(target, target):
                    raise ValueError(('changed call', label, i))
            elif x != y:
                # PIC address generation changes high and low immediates.
                if x >> 30 == 0 and (x >> 22) & 7 == 4 and x >> 22 == y >> 22:
                    continue
                if (x >> 30 == 2 and (x >> 19) & 63 in (0, 2, 3)
                        and x & 8192 and x >> 10 == y >> 10):
                    continue
                raise ValueError(('unexpected instruction change', label, i))

    for name in ('.text', '.init', '.fini'):
        if a.sec[name][3] != a.sec[name][4]:
            raise ValueError('unexpected code bias')
    for name, (pos, size) in before.items():
        code(name, pos, after[name][0], size)
    for name in ('.init', '.fini'):
        pos, size = a.sec[name][4:6]
        code(name, pos, pos, size)


def compare(work, lib='font'):
    before, selected = profile(work, lib)
    split, after = [functions(work/d/'linked') for d in ('sectioned', 'ordered')]
    for candidate in (split, after):
        if {k:v[1] for k,v in before.items()} != {k:v[1] for k,v in candidate.items()}:
            raise ValueError('changed graphics function inventory')
    verify_code(work/'trial/linked', work/'ordered/linked', before, after)
    counts = []
    for bit in [1<<i for i in range(1, 32)] + [0xfffffffe]:
        counts.append([pages(s, selected, bit) for s in (before, split, after)])
    if any(z > x for x, _, z in counts) or counts[-1][-1] >= counts[-1][0]:
        raise ValueError(('review graphics coverage', counts))
    print('phase pages', counts)
    print('sum of phases', *map(sum, zip(*counts[:-1])))
    print('all phases', *counts[-1])


if __name__ == '__main__':
    if sys.argv[1] == 'train':
        train(*map(Path, sys.argv[2:]))
    else:
        {'order': order, 'compare': compare}[sys.argv[1]](Path(sys.argv[2]), *sys.argv[3:])
