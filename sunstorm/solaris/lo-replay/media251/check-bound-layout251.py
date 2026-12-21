# SPDX-License-Identifier: MPL-2.0
"""Verify SPARC lookup layout without relying on the placement permutation."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'bound-layout251.py'))
idx = runpy.run_path(str(here/'definition-index251.py'))
check, stage = ops['check'], ops['stage']
Elf = stage['Elf']


def identities(e):
    return [(name, sym[1:], stage['version'](e, i))
            for i, (name, sym) in enumerate(zip(e.names, e.sy, strict=True))]


def verify(a, b):
    check(a.sec == b.sec and len(a.b) == len(b.b), 'section layout')
    # This includes all SPARC instructions, the relative-run initializer,
    # fixed data words, program headers, padding and loader directives.
    copy = bytearray(b.b)
    for name in ('.hash', '.dynsym', '.dynstr', '.gnu.version', '.rela.dyn', '.rela.plt'):
        if name in a.sec:
            start, length = a.sec[name][4:6]
            copy[start:start+length] = a.bytes(name)
    check(copy == a.b, 'unrelated data')
    check(a.b != b.b, 'unchanged client')
    for pos in a.pinned():
        end = a.t.index(0, pos)+1
        check(a.t[pos:end] == b.t[pos:end], 'dynamic string')
    old, new = identities(a), identities(b)
    check(old[:a.ds[7]] == new[:a.ds[7]] and Counter(old) == Counter(new),
          'symbol identity')
    # Compare even the unrequested and colliding names, in loader order.
    def chains(e, ids):
        _, count, buckets = idx['index'](e)
        return count, {k:[ids[i] for i in chain] for k,chain in buckets.items()}
    check(chains(a, old) == chains(b, new), 'lookup order')
    for section in ('.rela.dyn', '.rela.plt'):
        def records(image, ids):
            for v, info, addend in struct.iter_unpack('>III', image.bytes(section)):
                check(info >> 8 < len(ids), 'relocation index')
                yield v, info & 255, addend, ids[info >> 8]
        check(list(records(a, old)) == list(records(b, new)), 'relocation changed')
    stage['rel']['groups'](b)


def audit(control, candidate):
    roots = (control, candidate)
    clients, targets = ops['calls']['inventory'](control)
    check(ops['calls']['inventory'](candidate) == (clients, targets), 'target inventory')
    for p in roots:
        stage['verify'](p)
    check((control/stage['main']).read_bytes() == (candidate/stage['main']).read_bytes(),
          'desktop changed')
    desktop = stage['Executable']((control/stage['main']).read_bytes())
    for name in clients:
        a, b = [stage['rel']['read_image'](p, name) for p in roots]
        verify(a, b)
        ops['compare'](name, a, b, targets, desktop)
        def reject(pos, reason):
            data = bytearray(b.b)
            data[pos] ^= 1
            try:
                verify(a, Elf(bytes(data)))
            except ValueError as exc:
                check(str(exc) == reason, exc)
            else:
                raise ValueError(('accepted invalid client', name, pos))
        reject(b.sec['.plt'][4]+52, 'unrelated data')
        reject(b.sec['.got'][4], 'unrelated data')
        reject(b.sec['.rela.dyn'][4]+3, 'relocation changed')
        reject(b.sec['.rela.plt'][4]+11, 'relocation changed')
        reject(b.sec['.gnu.version'][4]+3, 'symbol identity')
        reject(b.ds[4]+16*b.ds[7]+7, 'symbol identity')
        reject(b.ss[4]+max(b.pinned()), 'dynamic string')
    print(len(clients), 'clients verified, seven negative cases each')


if __name__ == '__main__':
    audit(*map(Path, sys.argv[1:]))
