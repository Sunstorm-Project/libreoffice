# SPDX-License-Identifier: MPL-2.0
"""Compile the active file and UNO sources into individual SPARC code sections."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import runpy
import subprocess
import sys

media = Path(__file__).resolve().parent
targets = {'libucb1.so': 'ucb1', 'libucpfile1.so': 'ucpfile1',
           'libstocserviceslo.so': 'stocservices', 'libpackage2.so': 'package2',
           'libxstor.so': 'xstor', 'libfilterconfiglo.so': 'filterconfig'}


def check_headers(src, dest, stem, sectioned, ordinary):
    # A mismatched private layout can link successfully. Verify the files
    # read by both compiles, including translation units using nested includes.
    folder = Path(stem).parent
    def dependencies(obj):
        words = obj.with_suffix('.d').read_text().replace('\\\n',' ').split()
        return {(src/word).resolve() for word in words[1:] if word.endswith(('.cxx','.hxx'))}
    files = dependencies(sectioned)
    if files != dependencies(ordinary) or dest/(stem+'.cxx') not in files:
        raise ValueError(('different document sources',stem))
    if any(p.parent==src/folder and (dest/folder/p.name).exists() for p in files):
        raise ValueError(('original private header in overlay',stem))
    if (dest/folder/'xstorage.hxx' in files and
            dest/folder/'xstor-children251.hxx' not in files):
        raise ValueError(('missing inline storage directory',stem))
    required = {'xstorage':'xstorage.hxx', 'owriteablestream':'owriteablestream.hxx',                'filtask':'filtask.hxx'}.get(Path(stem).name)
    if required and dest/folder/required not in files:
        raise ValueError(('missing document header',stem))


def split(dest, config, filters, package, *, overlays_only=False):
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
    import desktop251 as desk
    dest.mkdir()
    src = Path('/src')
    build = Path.cwd()
    root = build/'workdir/CxxObject'
    changes = {'libxstor.so': package/'xstor.list'}
    units = targets
    if overlays_only:
        units = {name:targets[name] for name in ('libucpfile1.so','libxstor.so','libfilterconfiglo.so')}
        routing = runpy.run_path(str(media/'filter-sources251.py'))
        routing['generate'](src,dest)
    else:
        changes.update({'libpackage2.so': package/'package.list',
                        'libfilterconfiglo.so': filters/'objects.list'})
    sources = {}
    directory = Path('ucb/source/ucp/file')
    overlay = runpy.run_path(str(media/'file-properties251.py'))['overlay']
    overlay(src/directory,dest/directory)
    plain = {}
    storage = Path('package/source/xstor')
    storage_units = {}
    storage_plain = []
    file_plain = []
    filter_plain = []
    for name in units:
        base = desk.liblists[name]
        order = [Path(o).relative_to(root) for o in base.read_text().split()]
        active = [Path(o) for o in changes.get(name, base).read_text().split()]
        for unit, obj in zip(order, active, strict=True):
            if not obj.is_relative_to(root) and not str(obj).endswith('/'+str(unit)):
                raise ValueError((unit, obj))
            if obj.is_relative_to(root) and obj != root/unit:
                raise ValueError((unit, obj))
            stem = str(unit.with_suffix(''))
            source = ((src/unit) if obj == root/unit else obj).with_suffix('.cxx')
            if stem in sources or not source.is_file():
                raise ValueError(source)
            if name == 'libucpfile1.so':
                if unit.parent != directory or source != (src/unit).with_suffix('.cxx'):
                    raise ValueError(('review file provider unit',unit))
                source = (dest/unit).with_suffix('.cxx')
                plain[stem] = dest/'plain'/unit.name
                file_plain.append(plain[stem])
            if name == 'libxstor.so':
                if unit.parent != storage:
                    raise ValueError(('review xstor unit', unit))
                storage_units[source.name] = source
                source = (dest/unit).with_suffix('.cxx')
                plain[stem] = dest/'plain'/unit.name
                storage_plain.append(plain[stem])
            if overlays_only and name == 'libfilterconfiglo.so':
                if unit.parent != routing['folder'] or obj!=root/unit:
                    raise ValueError(('review filter cache unit',unit))
                source = (dest/unit).with_suffix('.cxx')
                plain[stem] = dest/'plain'/unit.name
                filter_plain.append(plain[stem])
            sources[stem] = source
        (dest/(name+'.list')).write_text(''.join(str(dest/unit)+'\n' for unit in order))

    runpy.run_path(str(media/'xstor-children251.py'))['overlay'](
        src/storage, dest/storage, storage_units)
    if (len(file_plain)!=14 or len(storage_plain)!=9 or len(set(plain.values()))!=len(plain)):
        raise ValueError('review document overlay membership')
    (dest/'plain').mkdir()
    (dest/'plain.list').write_text(''.join(str(p)+'\n' for p in file_plain))
    (dest/'xstor-plain.list').write_text(''.join(str(p)+'\n' for p in storage_plain))
    if overlays_only:
        if len(filter_plain)!=10:
            raise ValueError('review filter directory membership')
        (dest/'filter-plain.list').write_text(''.join(str(p)+'\n' for p in filter_plain))
    tools = runpy.run_path(str(media/'desktop-objects251.py'))
    commands = tools['recipes'](set(sources), src, build, dest/'commands', units.values())
    for stem, path in sources.items():
        cmd = commands[stem]
        cmd[cmd.index('-c')+1] = path
        cmd[cmd.index('-o')+1] = dest/(stem+'.o')
        if path != src/(stem+'.cxx'):
            cmd.append('-I'+str((src/stem).parent))
        # OSL_LOG_PREFIX embeds __FILE__ in both a UTF-16 exception
        # literal and its template name. Keep the overlay's include and
        # dependency paths real, but identify its source by the gbuild path.
        if path.parent == dest/directory:
            cmd.append(f'-fmacro-prefix-map={dest}={src}')

    directory = config/'configmgr/source'
    local = [Path(p) for p in (config/'objects.list').read_text().split()]
    if len(set(local)) != len(local) or len(local) != 31:
        raise ValueError('review configuration list')
    flags = tools['native_flags'](src, build)
    for obj in local:
        if obj.parent != directory or obj.suffix != '.o':
            raise ValueError(obj)
        stem = 'configmgr/source/'+obj.stem
        commands[stem] = [tools['compiler'], '-I'+str(directory), *flags, '-UVCL_DLLIMPLEMENTATION',
                          '-I/src/configmgr/inc', '-I/src/configmgr/source', '-c', obj.with_suffix('.cxx'),
                          '-o', dest/(stem+'.o')]
    (dest/'libconfigmgrlo.so.list').write_text(''.join(str(dest/'configmgr/source'/p.name)+'\n' for p in local))

    def compile_unit(stem):
        obj = dest/(stem+'.o')
        obj.parent.mkdir(parents=True, exist_ok=True)
        with obj.with_suffix('.log').open('w') as log:
            def compile_one(target, extra):
                cmd = list(commands[stem])
                cmd[cmd.index('-o')+1] = target
                if stem in plain:
                    cmd.extend(['-MD','-MF',target.with_suffix('.d')])
                subprocess.run([*cmd,*extra],cwd=src,stdout=log,
                               stderr=subprocess.STDOUT,check=True)
            if stem in plain:
                compile_one(plain[stem],[])
            compile_one(obj,['-ffunction-sections'])
            if stem in plain:
                check_headers(src,dest,stem,obj,plain[stem])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(compile_unit, commands))
    print(len(commands), 'file, UNO and configuration units')


if __name__ == '__main__':
    sys.path.insert(0,str(media))
    split(*(Path(p).resolve() for p in sys.argv[1:]))
