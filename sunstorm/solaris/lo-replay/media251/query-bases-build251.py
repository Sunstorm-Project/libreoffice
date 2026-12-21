"""Build a private SPARC base-query overlay using the recorded helper commands."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shlex
import subprocess
import sys

names = ('implbase_ex', 'compbase', 'tdmgr', 'typemanager')
source = Path('/src/cppuhelper/source')


def build(commands, base, root, variant):
    lines = commands.read_text().splitlines()
    inputs = (base/'split').read_text().split()
    order = (base/'order.ld').read_text()
    folder = root/variant
    folder.mkdir()

    def compile_unit(name):
        stem = 'cppuhelper/source/'+name
        line, = [line for line in lines if ' -c $S/'+stem+'.cxx ' in line]
        line = line[line.index('sparc-sun-solaris2.7-g++ '):]
        for key, value in [('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                           ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')]:
            line = line.replace(key, value)
        args = shlex.split(line)
        i, j = args.index('-c')+1, args.index('-o')+1
        if (args[j] != '/tmp/check/workdir/CxxObject/'+stem+'.o'
                or args[i] != '/src/'+stem+'.cxx' or '-fPIC' not in args
                or set(args) & {'&&', '-MF', '-MMD', '-MD'}):
            raise ValueError(stem)
        prior, = [s for s in inputs if s.endswith('/'+name+'.o')]
        path = folder/(name+'.o')
        args[j] = str(path)
        if variant == 'trial':
            args[i] = str(root/(stem+'.cxx'))
            args.append('-I'+str(source))
        with path.with_suffix('.log').open('w') as log:
            subprocess.run([*args, '-ffunction-sections'], cwd='/src', stdout=log,
                           stderr=log, check=True)
        if variant == 'control' and path.read_bytes() != Path(prior).read_bytes():
            raise ValueError('helper baseline mismatch '+prior)
        return prior, str(path)

    with ThreadPoolExecutor(3) as pool:
        for old, new in pool.map(compile_unit, names):
            if old+'(' not in order:
                raise ValueError(old)
            order = order.replace(old+'(', new+'(')
            inputs[inputs.index(old)] = new
            print(variant, old, Path(old).stat().st_size, Path(new).stat().st_size)
    (folder/'order.ld').write_text(order)
    (folder/'split').write_text(' '.join(inputs)+'\n')


if __name__ == '__main__':
    if sys.argv[4] not in ('control', 'trial'):
        raise ValueError(sys.argv[4])
    build(*(Path(arg).resolve() for arg in sys.argv[1:4]), sys.argv[4])
