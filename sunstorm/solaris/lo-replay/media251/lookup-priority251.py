"""Prioritize names referenced by the bundled application in private SysV chains."""
from pathlib import Path
import runpy
import struct

idx = runpy.run_path(str(Path(__file__).with_name('definition-index251.py')))
ops, check, Elf = (idx[k] for k in ('ops', 'check', 'Elf'))
# ICU's negative probes regressed in the eight-page model.
targets = (ops['core'], *ops['apps'], 'libstdc++.so.6', 'libxml2.so.16',
           'libcairo-lo.so.2', 'libvclplug_genlo.so', 'libuno_cppuhelpergcc3.so.3')


def generate(image, demand):
    off, count, chains = idx['index'](image)
    data = bytearray(image.b)
    for key, chain in chains.items():
        if any(image.names[i].endswith(b'_get_implementation') for i in chain):
            continue
        # Stable partition by spelling preserves version and weak/strong order.
        prev = key
        for i in sorted(chain, key=lambda i: image.names[i] not in demand):
            struct.pack_into('>I', data, off + 8 + 4*prev, i)
            prev = count + i
        struct.pack_into('>I', data, off + 8 + 4*prev, 0)
    return Elf(bytes(data))


def verify(before, after, demand):
    off, count, chains = idx['index'](before)
    end = off + before.sec['.hash'][5]
    check(before.b[:off+8] == after.b[:off+8] and before.b[end:] == after.b[end:],
          'changed outside chains')
    expected = {}
    untouched = set(range(len(before.sy)))
    for key, chain in chains.items():
        untouched.difference_update(chain)
        if any(before.names[i].endswith(b'_get_implementation') for i in chain):
            expected[key] = chain
            continue
        expected[key] = [i for active in (True, False) for i in chain
                         if (before.names[i] in demand) == active]
    check(idx['index'](after)[2] == expected, 'wrong membership or priority')
    for i in untouched:
        pos = off + 8 + 4*(count+i)
        check(before.word(pos) == after.word(pos), 'unused link changed')


def clients(program):
    result = {}
    for path in sorted(program.glob('lib*.so*')):
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if data[:6] != b'\x7fELF\x01\x02':
            continue
        e = Elf(data)
        result[path.name] = [(e.names[i], bool(e.sy[i][-1]), i in e.now)
                             for i in dict.fromkeys(info >> 8
                             for sec in ('.rela.dyn', '.rela.plt') if sec in e.sec
                             for _, info, _ in struct.iter_unpack('>III', e.bytes(sec))
                             if info >> 8)]
    return result


def stage(program):
    callers = clients(program)
    changed = []
    for name in targets:
        path = program/name
        check(not path.is_symlink() and name in callers, name)
        before = Elf(path.read_bytes())
        stream = [(symbol, eager) for client, refs in callers.items()
                  for symbol, local, eager in refs if not local or client == name]
        demand = {symbol for symbol, _ in stream}
        after = generate(before, demand)
        verify(before, after, demand)
        if before.b == after.b:
            continue
        defined = {before.names[i] for _, chain in before.chains()
                   for i in chain if before.sy[i][-1]}
        # Factory chains retain their entire original probe sequence, including
        # entries without a relocation caller.
        pinned = {i for _, chain in before.chains()
                  if any(before.names[j].endswith(b'_get_implementation') for j in chain)
                  for i in chain}
        for eager in (True, False):
            for resolved in (True, False):
                names = [s for s, now in stream if (now or not eager)
                         and (not resolved or s in defined)]
                old, new = (list(ops['walk'](e, names)) for e in (before, after))
                check(len(new) <= len(old), 'more chain visits')
                if resolved:
                    # A positive probe can only lose unrelated comparisons.
                    check([i for i in old if i in pinned or before.names[i] in demand] == new,
                          'changed positive probes')
                for cap in (8, 32, 64, 128, 256):
                    a, b = (ops['page_misses'](before, seq, cap) for seq in (old, new))
                    print(name, eager, resolved, cap, len(old), len(new), a, b)
                    check(b <= a, ('priority lookup regression', name, eager, resolved, cap))
        path.write_bytes(after.b)
        changed.append(name)
    check(changed, 'no priority changes')
    return changed
