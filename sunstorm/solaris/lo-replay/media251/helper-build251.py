# SPDX-License-Identifier: MPL-2.0
"""Recompile the full private helper with its exact source and section order."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

here = Path(__file__).resolve().parent
generated = Path('/tmp/check/workdir/UnoApiHeadersTarget')
original = Path('/src/cppuhelper/source')


def build(commands, helper, service, bases, reader, out, program):
    out.mkdir()
    headers = generated/'udkapi/comprehensive'
    overlay = out/'include'
    runpy.run_path(str(here/'helper-literals251.py'))['generate'](headers, overlay)
    lines = commands.read_text().splitlines()
    objects = (helper/'split').read_text().split()
    order = (helper/'order.ld').read_text()
    sources = {'defaultbootstrap': service, 'shlib': service,
               'servicemanager': helper, 'compbase': bases, 'implbase_ex': bases,
               'tdmgr': bases, 'typemanager': reader}
    if len({Path(p).stem for p in objects}) != 26 or len(objects) != 26:
        raise ValueError('review helper source list')
    for variant in ('control', 'trial'):
        (out/('objects-'+variant)).mkdir()

    manager = helper/'cppuhelper/source/servicemanager.cxx'
    runpy.run_path(str(here/'service-bank251.py'))['generate'](
        program, manager, out/'servicemanager.cxx')

    def compile_unit(old):
        name = Path(old).stem
        stem = 'cppuhelper/source/' + name
        line, = [s for s in lines if ' -c $S/'+stem+'.cxx ' in s]
        line = line[line.index('sparc-sun-solaris2.7-g++ '):]
        for key, val in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                         ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
            line = line.replace(key, val)
        args = shlex.split(line)
        i, j = args.index('-c')+1, args.index('-o')+1
        if (args[i] != '/src/'+stem+'.cxx' or args[j] != '/tmp/check/workdir/CxxObject/'+stem+'.o'
                or '-fPIC' not in args or set(args) & {'&&', '-MF', '-MMD', '-MD'}
                or '-I'+str(headers) not in args):
            raise ValueError(stem)
        if name in sources:
            args[i] = str(sources[name]/(stem+'.cxx'))
            args.append('-I'+str(original))
        if name == 'servicemanager':
            args.append('-Os')  # Same final override as the ordered catalog build.
        if name == 'typemanager':
            args.insert(1, '-I'+str(reader))
            j = args.index('-o')+1
        for variant in ('control', 'trial'):
            path = out/('objects-'+variant)/(name+'.o')
            args[j] = str(path)
            if variant == 'trial':
                if name == 'servicemanager':
                    args[i] = str(out/'servicemanager.cxx')
                    args.insert(1, '-I'+str(manager.parent))
                args.insert(args.index('-I'+str(headers)), '-I'+str(overlay))
            with path.with_suffix('.log').open('w') as log:
                subprocess.run([*args, '-ffunction-sections'], cwd='/src', stdout=log,
                               stderr=log, check=True)
            if variant == 'control' and path.read_bytes() != Path(old).read_bytes():
                raise ValueError('helper control mismatch '+old)
        return old, str(path)

    with ThreadPoolExecutor(3) as pool:
        links = list(pool.map(compile_unit, objects))
    for old, new in links:
        order = order.replace(old+'(', new+'(')
    (out/'order.ld').write_text(order)
    (out/'split').write_text(' '.join(new for old, new in links)+'\n')
    print(len(links), 'helper units matched before applying the header overlay')


if __name__ == '__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:]))
