"""Attribute fixed UFS file reads and record cache identity over six launches.

Installed file reads include read-ahead. A persistent cache inode alone does
not prove a hit. Dynamic files created by the guest are outside this map.
"""
import argparse
from collections import Counter
from pathlib import Path
import re
import runpy

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))
prefix = traffic['prefix']+'libreoffice/'
apps = {'calc':'results', 'writer':'warm-writer', 'draw':'warm-draw'}


def file_class(path):
    if path.startswith(prefix+'share/fonts/truetype/') and path.endswith('.ttf'):
        return 'bundled'
    if path.startswith(prefix+'program/resource/common/fonts/'):
        return 'resource'
    if path.startswith(('/usr/openwin/lib/X11/fonts/Type1/',
                        '/usr/openwin/lib/X11/fonts/TrueType/')):
        return 'openwin'
    if path.startswith((prefix+'presets/database/',prefix+'share/bibliography251/')):
        return 'database'
    if path.startswith(prefix+'presets/'):
        return 'other_presets'
    if path.startswith(prefix+'share/registry/'):
        return 'registry'
    return None


def metadata(path, expected):
    homes = []
    caches = {}
    for line in path.read_bytes().splitlines():
        if line.startswith(b'profile251 '):
            _, mode, home = line.decode('ascii').split()
            homes.append((mode, home))
        if line.startswith(b'fontcache251 '):
            fields = line.decode('ascii').split()
            if len(fields) == 13 and fields[2].startswith('l') and fields[-2] == '->':
                # Fontconfig supplies compatibility names for older cache formats.
                continue
            if len(fields) != 11 or not fields[2].startswith('-') or not fields[6].isdigit():
                raise ValueError((path, line))
            name = fields[-1]
            if '/.cache/fontconfig/' not in name or not fields[1].isdigit() or name in caches:
                raise ValueError((path, line))
            if '.cache-' in Path(name).name:
                caches[name] = (int(fields[1]), int(fields[6]), *fields[7:10])
    if homes != expected:
        raise ValueError((path, homes, expected))
    if (not expected and caches) or any(not name.startswith(expected[0][1]+'/.cache/fontconfig/')
           for name in caches):
        raise ValueError(path)
    return set(caches.items())


def tree_report(vm, paths, totals):
    recipe = Path(__file__).resolve().parents[1]/'media251/component-trees251.py'
    expected = set(runpy.run_path(str(recipe))['sources'])
    trees = {Path(path).stem: path for path in paths.values()
             if path.startswith(prefix+'share/registry/') and path.endswith('.tree251')}
    if trees.keys() != expected:
        raise ValueError(('wrong tree set', trees.keys() ^ expected))
    print('run app launch parse_requests')
    seen = set()
    for app, folder in apps.items():
        for phase in ('open', 'reopen'):
            log = (vm/folder/f'{app}-{phase}.log').read_bytes().splitlines()
            requests = [row.split()[1].decode('utf-8') for row in log if row.startswith(b'ui251 ')]
            if not requests:
                raise ValueError(('missing configuration trace', app, phase))
            active = [name for name in requests if name in trees]
            seen.update(active)
            print(vm.name, app, phase, ','.join(active) or '-')
    print('run component requested disk_bytes_by_phase')
    for name, path in sorted(trees.items()):
        reads = [f'{app}-{group}={counts[path]}' for (app, group), counts in totals.items()
                 if counts[path]]
        print(vm.name, name, int(name in seen), ','.join(reads) or '-')


def report(vm, blockmap, shared, trees=False, demand=False):
    watched = {prefix+name for name in (
        'program/liblocaledata_en.so',
        'program/liblocaledata_es.so',
        'program/liblocaledata_euro.so',
        'program/liblocaledata_others.so',
        'share/calc/tablestyles.xml',
        'share/svx/tablestyles.xml',
        'program/libdeployment.so',
        'program/libdeploymentmisclo.so',
        'share/config/soffice.cfg/simpress/layoutlist.xml',
        'share/config/soffice.cfg/simpress/objectlist.xml',
        'share/registry/org.openoffice.Office.WriterWeb.tree251',
    )} if demand else set()
    paths = {}
    samples = set()
    for row in blockmap.read_text().splitlines():
        off, _, _, name = row.split('\t', 3)
        if name.endswith(('/biblio.odb','/biblio/biblio.dbf','/biblio/biblio.dbt')) and file_class(name)=='database':
            samples.add(name)
        if file_class(name) or name in watched:
            paths[int(off)] = name
    if demand:
        watched.update(samples)
        us = prefix+'program/libsstlocaleus.so'
        if us in paths.values():
            watched.update(prefix+'program/libsstlocale'+part+'.so'
                           for part in ('us','gb','ie','region'))
        else:
            print(vm.name,'US-only provider absent from installation map')
        legacy = prefix+'presets/config/autotbl.fmt'
        if legacy in paths.values():
            watched.add(legacy)
        else:
            print(vm.name,'legacy table preset absent from installation map')
    if not {'bundled','resource','database','registry'} <= {file_class(p) for p in paths.values()}:
        raise ValueError('incomplete installation map')
    missing = watched.difference(paths.values())
    if missing:
        raise ValueError(('missing demand probe files', sorted(missing)))
    ranges = traffic['extents'](blockmap, True)
    selected = [(a,b,paths.get(a,kind)) for a,b,kind in ranges]
    totals = traffic['report'](vm, selected, list(apps), True, emit=False)
    home = None
    if shared:
        home = (vm/'profile251.home').read_text().strip()
        if not re.fullmatch(r'/var/tmp/lo251suite\.[0-9]+', home):
            raise ValueError(home)
    previous = set()
    print('run app phase cache_files same_metadata bundled_files bundled_B resource_B '
          'openwin_B database_B other_presets_B registry_B')
    for app, folder in apps.items():
        for phase in ('open', 'reopen'):
            mode = 'initialize' if (app, phase) == ('calc', 'open') else 'reuse'
            caches = metadata(vm/folder/f'{app}-{phase}.log', [(mode, home)] if shared else [])
            sizes = Counter()
            fonts = set()
            for name, size in totals[app, phase].items():
                kind = file_class(name)
                if kind:
                    sizes[kind] += size
                if kind == 'bundled':
                    fonts.add(name)
            print(vm.name, app, phase, len(caches) if shared else '-',
                  len(previous & caches) if shared else '-', len(fonts),
                  *(sizes[k] for k in ('bundled','resource','openwin','database',
                                       'other_presets','registry')))
            previous = caches
    if trees:
        tree_report(vm, paths, totals)
    if demand:
        print('run file total_bytes reads_by_phase')
        for name in sorted(watched):
            hits = [(app+'-'+phase, values[name]) for (app,phase),values in totals.items()
                    if values[name]]
            print(vm.name, name[len(prefix):], sum(n for _,n in hits),
                  ','.join(f'{tag}={n}' for tag,n in hits) or '-')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('map', type=Path)
    parser.add_argument('vm', type=Path)
    parser.add_argument('--shared', action='store_true')
    parser.add_argument('--trees', action='store_true',
                        help='compare configuration parser requests with mapped registry reads')
    parser.add_argument('--demand', action='store_true',
                        help='show deployment, bibliography, locales, table styles, Draw layout and WriterWeb reads through exit')
    args = parser.parse_args()
    report(args.vm, args.map, args.shared, args.trees, args.demand)
