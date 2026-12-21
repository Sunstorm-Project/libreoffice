"""Keep eager lookups fixed and shorten private SPARC lazy call chains."""
from collections import Counter
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
idx = runpy.run_path(str(here/'definition-index251.py'))
reuse = runpy.run_path(str(here/'lookup-reuse251.py'))
ops, check, Elf = idx['ops'], idx['check'], idx['Elf']
core, apps = ops['core'], ops['apps']


def plan(image, callers, strict=False, minimum=2):
    off, count, chains = idx['index'](image)
    eager = {caller.names[i] for caller in callers for i in caller.now}
    calls = Counter(caller.names[i] for caller in callers for i in caller.plt)
    defined = {image.names[i] for chain in chains.values() for i in chain if image.sy[i][-1]}
    # Missing eager and lazy names can exhaust the entire bucket.
    pinned = {ops['bucket'](name, count) for name in (eager | calls.keys()) - defined}
    edits = {}
    for key, chain in chains.items():
        # UNO factories are located by name, outside the relocation stream.
        # Keep their probe prefixes intact for on-demand service creation.
        if key in pinned or any(image.names[i].endswith(b'_get_implementation') for i in chain):
            continue
        # Preserve the prefix through the last eager spelling, including
        # alternate versions. A lazy lookup can skip unrelated entries
        # farther down this chain without changing any eager probe.
        fixed = max((j for j, i in enumerate(chain, 1) if image.names[i] in eager),
                    default=0)
        order = chain[:fixed] + sorted(chain[fixed:], key=lambda i: image.names[i] not in calls)
        if (fixed or strict) and order != chain:
            # A single saved comparison in a mixed chain can displace a
            # reused page in the module-first lookup stream. Count savings
            # once per caller slot and retain the full page-model gate.
            rank = {i: j for j, i in enumerate(chain)}
            saved = sum((rank[i]-j)*calls[image.names[i]] for j, i in enumerate(order))
            if saved < minimum:
                continue
        if order != chain:
            edits[key] = order
    return off, count, edits


def verify(before, after, callers, strict=False, minimum=2):
    off, count, edits = plan(before, callers, strict, minimum)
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


def generate(images, names, strict=False, minimum=2):
    out = dict(images)
    for name in names:
        source = images[name]
        callers = list(images.values()) if name == core else [images[core], source]
        off, count, edits = plan(source, callers, strict, minimum)
        data = bytearray(source.b)
        for key, order in edits.items():
            tail = key
            for i in order:
                struct.pack_into('>I', data, off+8+4*tail, i)
                tail = count+i
            struct.pack_into('>I', data, off+8+4*tail, 0)
        target = Elf(bytes(data))
        verify(source, target, callers, strict, minimum)
        requests = [caller.names[i] for caller in callers for i in caller.plt]
        old, new = [sum(1 for _ in ops['walk'](image, requests)) for image in (source, target)]
        print(name, len(edits), 'chains, PLT probes', old, new)
        out[name] = target
    return out


def stage(program, strict=False, minimum=2):
    check(minimum >= 2, "invalid lazy chain savings threshold")
    images = {n: Elf((program/n).read_bytes()) for n in (core, *apps)}
    after = generate(images, [core], strict, minimum)
    check(after[core].b != images[core].b, 'no lazy calls improved')
    reuse['compare'](images, after)
    path = program/core
    check(not path.is_symlink() and path.stat().st_nlink == 1, 'expected private core')
    path.write_bytes(after[core].b)
    return core
