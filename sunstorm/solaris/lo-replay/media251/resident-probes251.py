"""Pack desktop symbols probed by external imports after fixed SPARC calls."""
from pathlib import Path
import runpy
import struct
import sys

calls = runpy.run_path(str(Path(__file__).with_name('resident-calls251.py')))
stage = calls['stage']
lookup = stage['lookup']
check = stage['check']
main = stage['main']
apps = stage['apps']
capacities = (8, 32, 64, 128, 256)


def streams(program, exe):
    clients, targets = calls['inventory'](program)
    # Follow the desktop's local DT_NEEDED closure. Include common UNO
    # services by name. This reads the link inventory only at build time.
    common = ['libconfigmgrlo.so', 'libvclplug_genlo.so', 'libfilterconfiglo.so',
              'libi18npoollo.so', 'libucb1.so', 'libucpfile1.so', 'libpackage2.so']
    paths = {p.name:p for p in program.glob('*.so*') if p.is_file() and not p.is_symlink()}
    shared = {}
    def visit(name):
        if name in shared or name in clients:
            return
        shared[name] = None
        for dep in sorted(stage['Image'](program/name).needed):
            if dep in paths:
                visit(dep)
    visit(main)
    for key in common:
        visit(key)
    first, lazy = {}, {}
    startup = {}
    for name in dict.fromkeys([*shared, *apps, *sorted(paths)]):
        image = exe if name == main else stage['Elf'](paths[name].read_bytes())
        if name in apps:
            startup[name] = lookup['requests'](exe) + lookup['requests'](image)
        if name in clients:
            calls['restore'](image, targets)
        for sec, group in (('.rela.dyn', first), ('.rela.plt', lazy)):
            requests = {}
            if sec in image.sec:
                for _, info, _ in struct.iter_unpack('>III', image.bytes(sec)):
                    i = info >> 8
                    if i and not image.sy[i][-1]:
                        symbol = image.names[i]
                        if (name in clients and sec == '.rela.plt' and symbol in targets
                                and image.sy[i][1:] == (0,0,18,0,0)
                                and stage['version'](image,i) == 1):
                            continue
                        requests[symbol] = None
            group[name] = list(requests)
    def join(group, keys):
        return [s for k in keys for s in group[k]]
    other = sorted(first.keys()-shared.keys()-set(apps))
    return {**startup,
            'common':join(first,shared), 'calls':join(lazy,shared),
            **{n+'-calls':lazy[n] for n in apps},
            'optional':join(first,other), 'optional-calls':join(lazy,other)}


def measure(image, runs):
    values = {}
    for name, names in runs.items():
        indices = list(lookup['walk'](image,names))
        values[name] = [lookup['page_misses'](image,indices,n) for n in capacities]
    return values


def bootstrap(exe, runs):
    seen = set(range(exe.ds[7])) | exe.now | exe.plt
    for name in apps:
        seen.update(lookup['walk'](exe, runs[name]))
    # Retain the existing order up through the last bootstrap entry.
    return max(seen)+1


def plan(exe, runs, *, reference=False):
    prefix = bootstrap(exe, runs)
    order = dict.fromkeys(range(prefix))
    order.update(dict.fromkeys(lookup['walk'](exe, runs['common'])))
    if reference:
        # The archived name profile is tied to the original permutation.
        for name in ('libswlo.so-calls', 'libsdlo.so-calls', 'libsclo.so-calls'):
            order.update(dict.fromkeys(lookup['walk'](exe, runs[name])))
    else:
        # Balance early and late probes across the three editors. Include
        # collisions and failed searches, retaining first encounter order
        # within each slice. The existing per-stream gates price the result.
        editors = [list(lookup['walk'](exe, runs[name+'-calls']))
                   for name in ('libsdlo.so', 'libswlo.so', 'libsclo.so')]
        for part in range(4):
            for ids in editors:
                start = len(ids)*part//4
                stop = len(ids)*(part+1)//4
                order.update(dict.fromkeys(ids[start:stop]))
    for name in ('calls', 'optional', 'optional-calls'):
        order.update(dict.fromkeys(lookup['walk'](exe, runs[name])))
    order.update(dict.fromkeys(range(len(exe.sy))))
    return list(order)


def place(program, exe, name_order=None, probe_reference=None):
    runs = streams(program, exe)
    # A new import in a client can reshuffle the entire desktop before
    # applying a measured name profile. Replay its original permutation
    # only for an exactly matched desktop. Price it against today's imports.
    if probe_reference is not None:
        check(name_order is not None, 'probe reference requires a name profile')
        order = plan(exe, streams(probe_reference, exe), reference=True)
        limit = bootstrap(exe, runs)
        check(order[:limit] == list(range(limit)), 'bootstrap order changed')
    else:
        order = plan(exe, runs)
    after = lookup['place'](exe, order)
    check(stage['targets'](exe) == stage['targets'](after), 'fixed function moved')
    before, result = (measure(image, runs) for image in (exe, after))
    for name in runs:
        print('probe misses', name, before[name], result[name])
        check(all(b <= a for a,b in zip(before[name], result[name], strict=True)),
              ('desktop probe regression', name))
    check(result['common'][1] < before['common'][1], 'no common probe improvement')
    if name_order is not None:
        profile = runpy.run_path(str(Path(__file__).with_name('desktop-names251.py')))
        after = profile['place'](after, runs, name_order)
        check(stage['targets'](exe) == stage['targets'](after), 'fixed destination changed')
        if probe_reference is not None:
            check(after.b == (probe_reference/main).read_bytes(),
                  'profile reference desktop mismatch')
    return after


if __name__ == '__main__':
    program = Path(sys.argv[1])
    place(program, stage['Executable']((program/main).read_bytes()))
