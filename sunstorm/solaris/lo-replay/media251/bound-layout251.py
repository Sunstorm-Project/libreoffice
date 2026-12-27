# SPDX-License-Identifier: MPL-2.0
"""Place lookup data in the order still needed after fixed desktop bindings."""
from collections import Counter
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
calls = runpy.run_path(str(here/'resident-calls251.py'))
stage, check = calls['stage'], calls['check']
lookup = stage['lookup']
reuse = runpy.run_path(str(here/'lookup-reuse251.py'))
caps = (8, 16, 32, 64, 128, 256, 4096)


def streams(image, targets):
    # restore validates both the fixed SPARC instructions and every remaining
    # loader stub before we classify entries. An eager binder can still read
    # the entire table, so keep that path in the comparison too.
    _, fixed = calls['restore'](image, targets)
    slots = list(calls['slots'](image, targets))
    check(fixed and fixed == sum(t is not None for _, _, t in slots), 'unbound client')
    eager = reuse['requests'](image, '.rela.dyn')
    all_calls = list(eager)
    pending = list(eager)
    relocs = struct.iter_unpack('>III', image.bytes('.rela.plt'))
    for (_, info, _), (_, _, target) in zip(relocs, slots, strict=True):
        all_calls.append(info >> 8)
        if target is None:
            pending.append(info >> 8)
    return {name: list(dict.fromkeys(ids)) for name, ids in
            (('eager', eager), ('pending', pending), ('all', all_calls))}


def probes(image, ids):
    chains = dict(image.chains())
    start = image.sec['.hash'][4]
    count = image.word(start)
    for i in ids:
        name = image.names[i]
        yield i, None
        key = lookup['bucket'](name, count)
        yield None, start+8+4*key
        for j in chains.get(key, ()):
            yield j, None
            if image.names[j] == name and image.sy[j][-1]:
                break
            yield None, start+8+4*(count+j)


def place(image, requests, desktop, *, final=False):
    # The desktop also searches module exports. Insert the entries it
    # probes after each eager set, including failed searches. Put names
    # of unresolved calls before those of already bound calls. Keep
    # symbol records for imported functions in original PLT request order
    # in case the loader resolves everything eagerly.
    strings = dict.fromkeys(range(image.ds[7]))
    symbols = strings.copy()
    tail = Counter()
    for mode, ids in requests.items():
        for i, _ in probes(image, ids):
            if i is None:
                continue
            if final and mode == 'all':
                # Only names left after eager and pending requests can
                # move. Group repeated full-binding probes first, keeping
                # first occurrence order for equal counts.
                tail[i] += 1
            else:
                strings[i] = None
            if mode != 'pending' or image.sy[i][-1]:
                symbols[i] = None
        if mode in ('eager', 'pending'):
            section = '.rela.dyn' if mode == 'eager' else '.rela.plt'
            names = (desktop.names[i] for i in reuse['requests'](desktop, section))
            for i in lookup['walk'](image, names):
                strings[i] = symbols[i] = None
    strings.update(dict.fromkeys(i for i,_ in tail.most_common()))
    for order in (strings, symbols):
        order.update(dict.fromkeys(range(len(image.sy))))
    packed = image.pack({i:-j for j,i in enumerate(strings)})
    result, inverse = lookup['permute'](packed, list(symbols))
    check(lookup['permute'](result, inverse)[0].b == packed.b, 'client permutation')
    return result


def symbol_pages(image, index, size=4096):
    for _, page in reuse['symbol_pages']('', image, index, size):
        yield page
    if '.gnu.version' in image.sec:
        yield (image.sec['.gnu.version'][4]+2*index)//size


def combined_pages(desktop, image, requests, module_first, size):
    # Simulate both search orders. Count source records even if the
    # provider supplies the definition immediately. Do not give each
    # object a separate cache.
    scope = (image, desktop) if module_first else (desktop, image)
    chains = {obj:dict(obj.chains()) for obj in scope}
    bases = {obj:obj.sec['.hash'][4] for obj in scope}
    for mode, ids in requests.items():
        own = reuse['requests'](desktop, '.rela.dyn')
        if mode != 'eager':
            own = list(dict.fromkeys(own + reuse['requests'](desktop, '.rela.plt')))
        pages = []
        for client, indices in ((desktop, own), (image, ids)):
            for i in indices:
                pages.extend((client, p) for p in symbol_pages(client, i, size))
                name = client.names[i]
                for obj in scope:
                    start = bases[obj]
                    count = obj.word(start)
                    key = lookup['bucket'](name, count)
                    pages.append((obj, (start+8+4*key)//size))
                    for j in chains[obj].get(key, ()):
                        pages.extend((obj, p) for p in symbol_pages(obj, j, size))
                        if obj.names[j] == name and obj.sy[j][-1]:
                            break
                        pages.append((obj, (start+8+4*(count+j))//size))
                    else:
                        continue
                    break
        yield (mode, 'module-first' if module_first else 'desktop-first'), pages


def combined(desktop, image, requests, module_first, size=4096):
    return {key:[reuse['misses'](pages, cap) for cap in caps]
            for key,pages in combined_pages(desktop,image,requests,module_first,size)}


# The two files can be read with independent half-block origins. These are
# lookup coverage models, not a prediction of which sectors UFS will fetch.
origins = ((4096,0,0), (8192,0,0), (8192,0,4096), (8192,4096,0), (8192,4096,4096))


def aligned(desktop, image, requests, module_first):
    # Walk the actual chains once. Adjacent references to the same 8 KiB
    # block (a name crossing its midpoint) have identical LRU effects.
    for key,pages in combined_pages(desktop,image,requests,module_first,4096):
        for size,exe_bias,dso_bias in origins:
            blocks = pages if size==4096 else [
                (obj,(page+(exe_bias if obj is desktop else dso_bias)//4096)//2)
                for obj,page in pages]
            yield (size,exe_bias,dso_bias,*key), [reuse['misses'](blocks,c) for c in caps]


def measure(image, requests):
    values = {}
    for mode, ids in requests.items():
        visits = []
        pages = []
        for j, offset in probes(image, ids):
            if j is None:
                pages.append(offset//4096)
            else:
                visits.append(j)
                pages.extend(symbol_pages(image, j))
        for tag, seq in (('source', ids), ('local', visits)):
            values[mode, tag] = [lookup['page_misses'](image, seq, cap) for cap in caps]
        values[mode, 'tables'] = [reuse['misses'](pages, cap) for cap in caps]
    return values


def compare(name, old, new, targets, desktop):
    def metrics(image):
        requests = streams(image, targets)
        result = measure(image, requests)
        if name in stage['apps']:
            for reverse in (False, True):
                result.update(combined(desktop, image, requests, reverse))
        return result

    a, b = metrics(old), metrics(new)
    for k in a:
        check(all(y <= x for x,y in zip(a[k], b[k], strict=True)),
              ('lookup regression', name, k, a[k], b[k]))
        if k[1] not in ('source', 'local'):
            print(name, *k, 'lookup pages', a[k], b[k])
    check(b['eager', 'tables'][-1] < a['eager', 'tables'][-1],
          ('no startup footprint reduction', name))


def prepare(program):
    verify = runpy.run_path(str(here/'check-bound-layout251.py'))['verify']
    clients, targets = calls['inventory'](program)
    desktop = stage['Executable']((program/stage['main']).read_bytes())
    for name in clients:
        before = stage['rel']['read_image'](program, name)
        after = place(before, streams(before, targets), desktop)
        verify(before, after)
        compare(name, before, after, targets, desktop)
        yield name, after.b
