"""Bound the profile backup encoder workspace on the Solaris replay."""
from hashlib import sha256
from pathlib import Path
import shlex
import subprocess
import sys


def edit(source):
    start = source.index('        bool copy_content_compress(')
    end = source.index('    public:', start)
    # This replaces both streaming loops, including their cleanup paths.
    if sha256(source[start:end].encode()).hexdigest() != (
            '96236cfe98ac0e50310b1e253223fb54854ae1836377288a281086964377e6f2'):
        raise ValueError('Review profile backup stream handling')
    codec = Path(__file__).with_name('backup-stream251.inc').read_text()
    text = source[:start] + codec + '\n' + source[end:]
    for old, new in [('BACKUP_FILE_HELPER_BLOCK_SIZE = 16384;', 'BACKUP_FILE_HELPER_BLOCK_SIZE = 4096;'),
                     ('copy_content_compress(rTargetHandle)', 'copy_stream251(rTargetHandle, true)'),
                     ('copy_content_uncompress(rTargetHandle)', 'copy_stream251(rTargetHandle, false)')]:
        if text.count(old) != 1:
            raise ValueError(('review PACK entry',old))
        text = text.replace(old,new)
    return text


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
