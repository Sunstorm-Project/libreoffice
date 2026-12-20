"""Bound the profile backup encoder workspace on the Solaris replay."""
from pathlib import Path
import shlex
import subprocess
import sys


def edit(source):
    old = 'deflateInit(&zstream, Z_BEST_COMPRESSION)'
    if source.count(old) != 1:
        raise ValueError('Review profile backup encoder')
    return source.replace(old, 'deflateInit2(&zstream, Z_BEST_COMPRESSION, Z_DEFLATED, 15, 5, Z_DEFAULT_STRATEGY)')


def build(base, commands):
    unit = 'comphelper/source/misc/backupfilehelper'
    items = (base/'inputs').read_text().split()
    old, = [x for x in items if x.endswith('/'+unit+'.o')]
    src = Path('/src')/(unit+'.cxx')
    line, = [s for s in commands.read_text().splitlines() if ' -c $S/'+unit+'.cxx ' in s]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key, val in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                     ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key, val)
    args = shlex.split(cmd)
    if '-fPIC' not in args or set(args) & {'&&', '-MF', '-MD', '-MMD'}:
        raise ValueError('Review backup compile command')
    out = Path.cwd()
    new = out/'backupfilehelper.o'
    args[args.index('-o')+1] = str(out/'control.o')
    args += ['-ffunction-sections', '-Os']
    subprocess.run(args, cwd='/src', check=True)
    subprocess.run(['cmp', old, out/'control.o'], check=True)
    target = out/'backupfilehelper.cxx'
    target.write_text(edit(src.read_text()))
    args[args.index(str(src))] = str(target)
    args[args.index('-o')+1] = str(new)
    subprocess.run(args+['-I'+str(src.parent)], cwd='/src', check=True)
    items[items.index(old)] = str(new)
    order = (base/'order.ld').read_text()
    if old+'(' not in order:
        raise ValueError('Missing layout order inputs')
    (out/'order.ld').write_text(order.replace(old+'(',str(new)+'('))
    (out/'inputs').write_text('\n'.join(items)+'\n')
    for name in ('libsclo.so.list','libsclo.so.order','desktop251.py','language-link251.py'):
        (out/name).write_bytes((base/name).read_bytes())


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
