"""Choose size or stock optimization per unit before the suite-wide ABI audit."""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
import shlex
import subprocess


def symbols(path, *flags):
    table = subprocess.check_output(['nm', *flags, str(path)], text=True)
    return {parts[-1].split('@')[0] for line in table.splitlines()
            if len(parts := line.split()) >= 2}


def main():
    args = argparse.ArgumentParser()
    args.add_argument('reference', type=Path)
    args.add_argument('build', type=Path)
    args.add_argument('--coverage-list', type=Path)
    options = args.parse_args()
    build = options.build.resolve()
    exports = symbols(options.reference, '-D', '--defined-only')
    known = symbols(options.reference, '-g')
    commands = (build/'log3').read_text().splitlines()
    stems = (build/'hot').read_text().splitlines()
    if not stems or len(stems) != len(set(stems)):
        raise ValueError('invalid build list')

    units = options.coverage_list or Path(__file__).with_name('suite-size251.list')
    extension = set(units.read_text().splitlines())
    if options.coverage_list and extension != set(stems):
        raise ValueError('coverage list differs from compile inputs')
    if not extension.issubset(stems):
        raise ValueError('incomplete suite extension')

    def select(stem):
        original = Path('/tmp/check/workdir/CxxObject')/(stem+'.o')
        small = build/(stem+'.o')
        if stem not in extension:
            return original, small
        lost = (symbols(original, '-g', '--defined-only') & exports) - symbols(
            small, '-g', '--defined-only')
        new = symbols(small, '-u') - symbols(original, '-u') - known
        # These two tables generate thousands of extra relocations at -Os.
        if not lost and not new and stem not in {
                'vcl/source/app/salvtables', 'toolkit/source/awt/vclxwindows'}:
            return original, small
        source = stem+'.cxx'
        line, = [l for l in commands if ' -c $S/'+source+' ' in l]
        command = line[line.index('sparc-sun-solaris2.7-g++ '):]
        for key, value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                           ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
            command = command.replace(key, value)
        argv = shlex.split(command)
        i = argv.index('-o')+1
        if (argv[i] != str(original) or '-O2' not in argv or '-fPIC' not in argv
                or set(argv) & {'&&', '-MF', '-MMD', '-MD'}):
            raise ValueError(source)
        split = build/'split'/(stem+'.o')
        split.parent.mkdir(parents=True, exist_ok=True)
        argv[i] = str(split)
        with split.with_suffix('.log').open('w') as log:
            subprocess.run([*argv, '-ffunction-sections'], cwd='/src',
                           stdout=log, stderr=log, check=True)
        print(stem, len(lost), len(new), flush=True)
        return original, split

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(select, stems))
    (build/'selected.tsv').write_text(''.join(f'{a}\t{b}\n' for a, b in rows))


if __name__ == '__main__':
    main()
