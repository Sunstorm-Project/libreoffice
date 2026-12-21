"""Build the SPARC Writer export unit twice and verify the original object."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

recipe = runpy.run_path(str(Path(__file__).resolve().parent.parent/'writer-table-demand.py'))


def build(commands, base, out):
    src = Path('/src')
    template = 'sw/source/filter/xml/xmlimp.cxx'
    unit = recipe['unit']
    cc = 'sparc-sun-solaris2.7-g++'
    line, = [s for s in commands.read_text().splitlines() if ' -c $S/'+template+' ' in s]
    cmd = line[line.index(cc+' '):].replace(template, str(unit))
    for key, value in [('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                       ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')]:
        cmd = cmd.replace(key, value)
    args = shlex.split(cmd)
    i, j = args.index('-c')+1, args.index('-o')+1
    objects = (base/'libswlo.so.list').read_text().split()
    original, = [Path(s) for s in objects if s.endswith('/'+str(unit.with_suffix('.o')))]
    if (Path(args[i]) != src/unit or not original.is_file() or '-fPIC' not in args
            or any(a.startswith('-M') for a in args) or '&&' in args):
        raise ValueError('unexpected Writer command or input')
    out.mkdir()
    replacement = out/original.name
    args[j] = str(out/'control.o')
    subprocess.run(args, cwd=src, check=True)
    if Path(args[j]).read_bytes() != original.read_bytes():
        raise ValueError('different Writer control')
    (out/unit).parent.mkdir(parents=True)
    (out/unit).write_bytes((src/unit).read_bytes())
    recipe['adapt'](out)
    args[i], args[j] = str(out/unit), str(replacement)
    subprocess.run([*args, '-I'+str((src/unit).parent)], cwd=src, check=True)
    if replacement.read_bytes() == original.read_bytes():
        raise ValueError('Writer object unchanged')
    for suffix in ('list', 'ld'):
        name = 'libswlo.so.'+suffix
        data = (base/name).read_text()
        if suffix == 'list' and data.split().count(str(original)) != 1:
            raise ValueError(name)
        (out/name).write_text(data.replace(str(original), str(replacement)))
    print('identical control', original, original.stat().st_size, replacement.stat().st_size)


if __name__ == '__main__':
    build(*(Path(s).resolve() for s in sys.argv[1:]))
