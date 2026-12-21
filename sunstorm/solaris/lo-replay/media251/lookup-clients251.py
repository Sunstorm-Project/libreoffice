"""Place shared-core name strings by module and external client probes."""
from pathlib import Path
import runpy

ops = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, core, apps = (ops[k] for k in ('Elf', 'core', 'apps'))
walk, requests, check = (ops[k] for k in ('walk', 'requests', 'check'))


def symbols(elf):
    return list(dict.fromkeys(info >> 8 for _, info, _ in ops['relocations'](elf) if info >> 8))


def streams(program, image):
    base = requests(image)
    runs = {'source': symbols(image)}
    runs['core'] = list(walk(image, (image.names[i] for i in runs['source'])))
    for app in apps:
        module = Elf((program/app).read_bytes())
        runs[app] = list(walk(image, base + requests(module)))
        runs[app + '-calls'] = list(walk(image, (module.names[i] for i in symbols(module))))

    # Only model imports. A chain may be visited even for a missing name.
    eager, calls = [], []
    for path in sorted(program.glob('lib*.so*')):
        if path.name in (core, *apps) or path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if data[:6] != b'\x7fELF\x01\x02':
            continue
        client = Elf(data)
        if '.rela.dyn' not in client.sec:
            continue
        indices = [i for i in symbols(client) if not client.sy[i][-1]]
        eager.extend(client.names[i] for i in indices if i in client.now)
        calls.extend(client.names[i] for i in indices)
    runs['clients'] = list(walk(image, eager))
    runs['client-calls'] = list(walk(image, calls))
    return runs


def arrange(image, runs, seed_count=1):
    # Preserve the previously optimized bootstrap prefix. Seed the tail
    # with external probes, then follow the engines and other clients.
    keep = set(runs['source']) | set(runs['core'])
    for app in apps:
        keep.update(runs[app])
    original = sorted(range(len(image.sy)), key=lambda i: image.sy[i][0])
    order = dict.fromkeys(i for i in original if i in keep)
    seeds = list(dict.fromkeys(i for i in runs['clients'] if i not in keep))
    check(len(seeds) >= seed_count, 'insufficient client probes')
    order.update(dict.fromkeys(seeds[:seed_count]))
    for app in apps:
        order.update(dict.fromkeys(runs[app + '-calls']))
    order.update(dict.fromkeys(runs['client-calls']))
    order.update(dict.fromkeys(original))
    return image.pack({i: -rank for rank, i in enumerate(order)})


def stage(program, seed_count=1):
    path = program/core
    before = Elf(path.read_bytes())
    runs = streams(program, before)
    after = arrange(before, runs, seed_count)
    improvements = 0
    for tag, indices in runs.items():
        for capacity in (8, 32, 64, 128, 256):
            old, new = (ops['page_misses'](e, indices, capacity) for e in (before, after))
            print('client-layout', tag, capacity, old, new)
            check(new <= old, ('lookup regression', tag, capacity, old, new))
            improvements += new < old
    check(improvements > 0, 'no client lookup improvement')
    path.write_bytes(after.b)
    return core
