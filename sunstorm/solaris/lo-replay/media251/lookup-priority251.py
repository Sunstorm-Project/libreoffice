"""Prioritize names referenced by the bundled application in private SysV chains."""
from pathlib import Path
from collections import Counter
import runpy
import struct

idx = runpy.run_path(str(Path(__file__).with_name('definition-index251.py')))
ops, check, Elf = (idx[k] for k in ('ops', 'check', 'Elf'))
# ICU's negative probes regressed in the eight-page model.
targets = (ops['core'], *ops['apps'], 'libstdc++.so.6', 'libxml2.so.16',
           'libcairo-lo.so.2', 'libvclplug_genlo.so', 'libuno_cppuhelpergcc3.so.3')


def generate(image, demand, frequency=None):
    off, count, chains = idx['index'](image)
    data = bytearray(image.b)
    for key, chain in chains.items():
        if any(image.names[i].endswith(b'_get_implementation') for i in chain):
            continue
        # Stable partition by spelling preserves version and weak/strong order.
        prev = key
        def rank(i):
            name = image.names[i]
            return -frequency[name] if frequency is not None else name not in demand
        for i in sorted(chain, key=rank):
            struct.pack_into('>I', data, off + 8 + 4*prev, i)
            prev = count + i
        struct.pack_into('>I', data, off + 8 + 4*prev, 0)
    return type(image)(bytes(data))


def verify(before, after, demand, frequency=None):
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
        if frequency is not None:
            groups = {}
            for i in chain:
                groups.setdefault(frequency[before.names[i]], []).append(i)
            expected[key] = [i for weight in sorted(groups, reverse=True) for i in groups[weight]]
        else:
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


def sal_demand(image, stream, demand):
    # SAL spans nine symbol/string pages. At eight pages, a failed eager
    # lookup can evict a hot page simply by visiting a chain in a new order.
    # Price whole chains in order of saved comparisons, with both hits and
    # misses present. A pinned bucket retains its complete original order.
    _, count, chains = idx['index'](image)
    eager = [s for s,now in stream if now]
    probes = [ops['bucket'](s,count) for s in eager]
    frequency = Counter(s for s,_ in stream)
    def visit(key,s):
        for i in chains.get(key,()):
            yield i
            if image.names[i] == s and image.sy[i][-1]:
                break
    def cost():
        return ops['page_misses'](image,(i for key,s in zip(probes,eager)
                                         for i in visit(key,s)),8)
    changes = []
    for key,chain in chains.items():
        if any(image.names[i].endswith(b'_get_implementation') for i in chain):
            continue
        order = sorted(chain,key=lambda i:image.names[i] not in demand)
        if order != chain:
            saved = sum((chain.index(i)-j)*frequency[image.names[i]] for j,i in enumerate(order))
            changes.append((-saved,key,order))
    limit = cost()
    selected = demand.copy()
    for _,key,order in sorted(changes):
        prior = chains[key]
        chains[key] = order
        trial = cost()
        if trial > limit:
            chains[key] = prior
            selected.update(image.names[i] for i in prior)
        else:
            limit = trial
    return selected


def ordered(before, name, callers, rank_runtime=False):
    stream = [(symbol, eager) for client, refs in callers.items()
              for symbol, local, eager in refs if not local or client == name]
    demand = {symbol for symbol, _ in stream}
    if name == 'libuno_sal.so.3':
        demand = sal_demand(before,stream,demand)
    frequency = None
    if rank_runtime and name == 'libstdc++.so.6':
        # Keep the complete probe order of startup misses. The loader
        # may visit every entry on its way to the next provider.
        _, count, chains = idx['index'](before)
        definitions = {before.names[i] for c in chains.values() for i in c if before.sy[i][-1]}
        pinned_buckets = {ops['bucket'](s, count) for s, now in stream
                          if now and s not in definitions}
        frequency = Counter(s for s, _ in stream if ops['bucket'](s, count) not in pinned_buckets)
    after = generate(before, demand, frequency)
    verify(before, after, demand, frequency)
    if before.b == after.b:
        return before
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
            if resolved and frequency is not None:
                # Ranked probes may skip other active names. Each successful
                # lookup must still stop at the original definition.
                def hits(image, chains):
                    for symbol in names:
                        yield next(i for i in chains[ops['bucket'](symbol, count)]
                                   if image.names[i] == symbol and image.sy[i][-1])
                prior = list(hits(before, chains))
                check(prior == list(hits(after, idx['index'](after)[2])), 'changed runtime binding')
            elif resolved:
                # A positive probe can only lose unrelated comparisons.
                check([i for i in old if i in pinned or before.names[i] in demand] == new,
                      'changed positive probes')
            for cap in (8, 32, 64, 128, 256):
                a, b = (ops['page_misses'](before, seq, cap) for seq in (old, new))
                print(name, eager, resolved, cap, len(old), len(new), a, b)
                check(b <= a, ('priority lookup regression', name, eager, resolved, cap))
    return after


def stage(program, rank_runtime=False):
    callers = clients(program)
    changed = []
    for name in targets:
        path = program/name
        check(not path.is_symlink() and name in callers, name)
        before = Elf(path.read_bytes())
        after = ordered(before, name, callers, rank_runtime)
        if before.b == after.b:
            continue
        path.write_bytes(after.b)
        changed.append(name)
    check(changed, 'no priority changes')
    return changed
