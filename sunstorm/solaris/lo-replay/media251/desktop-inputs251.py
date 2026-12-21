# SPDX-License-Identifier: MPL-2.0
"""Move a profiled desktop link to a directory independent of its build roots."""
from hashlib import sha256
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys

groups = ('-Wl,--start-group', '-Wl,--end-group')
selector = re.compile(r'  ([A-Za-z0-9+._/-]+)(:[A-Za-z0-9+._/-]+)?(\(\.[^() ]+\))')
compiler_files = ('crt1.o', 'crti.o', 'crtbegin.o', 'crtend.o', 'crtn.o',
                  'libgcc_eh.a', 'libgcc.a')


def compiler(name):
    result = subprocess.check_output(
        ['sparc-sun-solaris2.7-gcc', '-print-file-name='+name], text=True).strip()
    if not Path(result).is_absolute() or not Path(result).is_file():
        raise ValueError('missing SPARC compiler input '+name)
    return result


def translate(source, target, paths):
    """Rewrite only complete file selectors, including archive member syntax."""
    with source.open() as src, target.open('x') as dst:
        for line in src:
            if line in ('.text : {\n', '.data.rel.ro : {\n', '.rodata : {\n', '}\n'):
                dst.write(line)
                continue
            row = selector.fullmatch(line.rstrip('\n'))
            if not row or row[1] not in paths:
                raise ValueError('unmatched placement '+line)
            dst.write('  '+paths[row[1]]+(row[2] or '')+row[3]+'\n')


def dependencies(folder, sdk, libraries):
    # Follow only DT_NEEDED. The target SDK and explicitly linked DSOs
    # take precedence over the directory of indirect link libraries.
    image = runpy.run_path(str(Path(__file__).with_name('check-program251.py')))['Image']
    pending = set()
    present = set()
    for f in sorted(folder.iterdir()):
        obj = image(f)
        name = obj.soname or f.name
        if name in present:
            raise ValueError('duplicate desktop library '+name)
        present.add(name)
        pending.update(obj.needed)
    while pending:
        name = min(pending)
        pending.remove(name)
        if name in present:
            continue
        if not name or Path(name).name != name or name == '..':
            raise ValueError(name)
        present.add(name)
        if any((root/name).is_file() for root in (sdk/'lib', sdk/'openwin/lib')):
            continue
        obj = image(libraries/name)
        if obj.soname and obj.soname != name:
            raise ValueError(('indirect library', name, obj.soname))
        shutil.copyfile(libraries/name, folder/name)
        pending.update(obj.needed)


def unit(path, build, index):
    # Keep module names visible to the page-trace tools. Single-file overlays
    # may have unrelated objects with identical basenames (e.g. stream.o).
    parts = path.parts
    if path.is_relative_to(build/'workdir'):
        return path.relative_to(build/'workdir').as_posix()
    for i, part in enumerate(parts[1:], 1):
        if part in ('source', 'unx', 'headless', 'null'):
            return '/'.join(parts[i-1:])
    return f'overlay/{index:04d}/'+path.name


def capture(build, profile, sdk, libraries, visibility, dest):
    # Migration of an existing profile. Subsequent links use only the new tree,
    # the cross compiler, its target SDK and a regenerated service registry.
    dest.mkdir()
    paths = {compiler(n): 'compiler/'+n for n in compiler_files}
    for name in ('entry.o', 'bind.o'):
        paths[str(profile/name)] = 'generated/'+name
    for name in ('lib', 'objects'):
        (dest/name).mkdir()
    main, = (build/'workdir/LinkTarget/Executable/soffice.bin.objectlist').read_text().split()
    if Path(main).name != 'main.o':
        raise ValueError(main)
    shutil.copyfile(build/main, dest/'main.o')
    paths[main] = 'main.o'
    body = []
    for i, item in enumerate((profile/'body').read_text().split()):
        if '..' in Path(item).parts:
            raise ValueError(item)
        if item in groups:
            body.append(item)
            continue
        if item not in paths:
            p = build/item
            if p.is_relative_to(sdk):
                name = 'sdk/'+str(p.relative_to(sdk))
            else:
                if p.suffix in ('.o', '.a'):
                    name = 'objects/'+unit(p, build, i)
                    (dest/name).parent.mkdir(parents=True, exist_ok=True)
                elif re.fullmatch(r'lib[\w+.-]+\.so(?:\.\d+)*', p.name):
                    name = 'lib/'+p.name
                else:
                    raise ValueError(item)
                if (dest/name).exists():
                    raise ValueError('ambiguous input '+name)
                shutil.copyfile(p, dest/name)
            paths[item] = name
        body.append(paths[item])
    dependencies(dest/'lib', sdk, libraries)
    (dest/'body').write_text(''.join(x+'\n' for x in body))
    translate(profile/'order.ld', dest/'order.ld', paths)
    shutil.copyfile(profile/'pool.bin', dest/'pool.bin')
    shutil.copyfile(visibility, dest/'visibility.map')
    with (dest/'control.sha256').open('x') as out:
        for name in ('soffice.bin', 'libsofficeapp.so'):
            print(sha256((profile/name).read_bytes()).hexdigest(), ' control/'+name, file=out)


def prepare(root, sdk, out):
    for f in root.rglob('*'):
        if f.is_symlink():
            raise ValueError('indirect profile input '+str(f))
    expected = (root/'control.sha256').read_text().splitlines()
    if len(expected) != 2 or any(not re.fullmatch('[0-9a-f]{64}  control/'+re.escape(name), row)
                                 for name,row in zip(('soffice.bin','libsofficeapp.so'),expected)):
        raise ValueError('incomplete link control')
    paths = {'generated/'+n: str(out/n) for n in ('entry.o','bind.o')}
    paths.update({'compiler/'+n: compiler(n) for n in compiler_files})
    paths['main.o'] = str(root/'main.o')
    body = (root/'body').read_text().splitlines()
    if any(body.count(x) != 1 for x in groups) or body.index(groups[0]) >= body.index(groups[1]):
        raise ValueError('invalid archive group')
    with (out/'body').open('x') as stream:
        for name in body:
            if name in groups:
                print(name, file=stream)
                continue
            if (not re.fullmatch(r'(objects|lib|compiler|sdk)/[A-Za-z0-9+._/-]+', name)
                    or any(s in ('', '.', '..') for s in name.split('/'))):
                raise ValueError(name)
            if name.startswith('sdk/'):
                paths[name] = str(sdk/name[4:])
            elif not name.startswith('compiler/'):
                paths[name] = str(root/name)
            if not Path(paths[name]).is_file():
                raise FileNotFoundError(paths[name])
            print(paths[name], file=stream)
    if not all(re.fullmatch(r'/[A-Za-z0-9+._/-]+', p) for p in paths.values()):
        raise ValueError('invalid linker path')
    translate(root/'order.ld', out/'order.ld', paths)


if __name__ == '__main__':
    command, *args = sys.argv[1:]
    {'capture': capture, 'prepare': prepare}[command](*(Path(x).resolve() for x in args))
