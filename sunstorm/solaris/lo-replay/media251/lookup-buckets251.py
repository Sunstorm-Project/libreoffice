"""Keep eager lookups fixed and shorten private SPARC lazy call chains."""
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
idx = runpy.run_path(str(here/'definition-index251.py'))
reuse = runpy.run_path(str(here/'lookup-reuse251.py'))
ops, check, Elf = idx['ops'], idx['check'], idx['Elf']
core, apps = ops['core'], ops['apps']


def plan(image, callers):
    off, count, chains = idx['index'](image)
    eager = {caller.names[i] for caller in callers for i in caller.now}
    calls = {caller.names[i] for caller in callers for i in caller.plt}
    defined = {image.names[i] for chain in chains.values() for i in chain if image.sy[i][-1]}
    # Unresolved calls can walk the entire bucket, including other definitions.
    pinned = {ops['bucket'](name, count) for name in eager | (calls - defined)}
    edits = {}
    for key, chain in chains.items():
        if key in pinned:
            continue
        # Stable partition keeps all versions and alternatives of any name in order.
        order = sorted(chain, key=lambda i: image.names[i] not in calls)
        if order != chain:
            edits[key] = order
    return off, count, edits


def verify(before, after, callers):
    off, count, edits = plan(before, callers)
    end = off + before.sec['.hash'][5]
    check(before.b[:off+8] == after.b[:off+8] and before.b[end:] == after.b[end:],
          'change outside SysV chains')
    chains = idx['index'](before)[2]
    chains.update(edits)
    check(chains == idx['index'](after)[2], 'wrong chain order or coverage')
    used = {i for chain in chains.values() for i in chain}
    for i in range(len(before.sy)):
        if i not in used:
            pos = off+8+4*(count+i)
            check(before.word(pos) == after.word(pos), 'unused link changed')


def generate(images, names):
    out = dict(images)
    for name in names:
        source = images[name]
        callers = list(images.values()) if name == core else [images[core], source]
        off, count, edits = plan(source, callers)
        data = bytearray(source.b)
        for key, order in edits.items():
            tail = key
            for i in order:
                struct.pack_into('>I', data, off+8+4*tail, i)
                tail = count+i
            struct.pack_into('>I', data, off+8+4*tail, 0)
        target = Elf(bytes(data))
        verify(source, target, callers)
        requests = [caller.names[i] for caller in callers for i in caller.plt]
        old, new = [sum(1 for _ in ops['walk'](image, requests)) for image in (source, target)]
        print(name, len(edits), 'chains, PLT probes', old, new)
        out[name] = target
    return out


def stage(program):
    images = {n: Elf((program/n).read_bytes()) for n in (core, *apps)}
    after = generate(images, [core])
    check(after[core].b != images[core].b, 'no lazy calls improved')
    reuse['compare'](images, after)
    path = program/core
    check(not path.is_symlink() and path.stat().st_nlink == 1, 'expected private core')
    path.write_bytes(after[core].b)
    return core
