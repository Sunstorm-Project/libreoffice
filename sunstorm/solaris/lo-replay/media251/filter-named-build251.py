"""Build control and named lookup variants from the 123 replay inputs."""
from pathlib import Path
import os
import shlex
import shutil
import subprocess as sp
import sys

compact = sys.argv[1] == '--entries'
args = sys.argv[2:] if compact else sys.argv[1:]
source, out, replay = (Path(x).resolve() for x in args)
out.mkdir()
media = Path(__file__).resolve().parent
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
sys.path.insert(0, str(replay))
import desktop251 as desktop

desktop.start = [*desktop.start, desktop.root/'service-advice/hint.o']
folder = Path('filter/source/config/cache')
lib = 'libfilterconfiglo.so'
driver = 'sparc-sun-solaris2.7-g++'
commands = (source/'commands').read_text().splitlines()


def command(marker):
    line, = [l for l in commands if marker in l and driver in l]
    return shlex.split(line[line.index(driver):].replace('$S/', '/src/').replace(
        '$W/', '/tmp/check/workdir/').replace('$I/', '/tmp/check/instdir/').replace(
        '$B/', '/tmp/check/'))


for variant in ('control', 'candidate'):
    work = out/variant
    shutil.copytree(Path('/src')/folder, work/folder)
    sp.run([sys.executable, media.parent/'filter-storage.py', work], check=True)
    if compact or variant == 'candidate':
        sp.run([sys.executable, media.joinpath('filter-named251.py'), work], check=True)
    if compact and variant == 'candidate':
        sp.run([sys.executable, media/'filter-entry251.py', work], check=True)
    link = (source/'filter.list').read_text().split()
    names = ['basecontainer', 'filtercache', 'filterfactory', 'typedetection']
    if compact and variant == 'candidate':
        # Rebuild every client of the private registration list.
        names = [Path(obj).stem for obj in link]
        if len(set(names)) != len(link) or any(not (work/folder/(n+'.cxx')).is_file() for n in names):
            raise ValueError(link)
    for name in names:
        stem = folder/name
        cmd = command(' -c $S/' + str(folder/'filtercache.cxx') + ' ')
        cmd[cmd.index('/src/' + str(folder/'filtercache.cxx'))] = str(work/stem.with_suffix('.cxx'))
        obj = str(work/stem.with_suffix('.o'))
        cmd[cmd.index('-o')+1] = obj
        cmd.append('-I/src/' + str(folder))
        sp.run(cmd, cwd='/src', check=True)
        idx, = [i for i, item in enumerate(link) if item.endswith('/' + str(stem.with_suffix('.o')))]
        link[idx] = obj
    desktop.liblists[lib] = work/'objects.list'
    desktop.liblists[lib].write_text(' '.join(link) + '\n')
    desktop.logs = work/'logs'
    desktop.logs.mkdir()
    if desktop.link(lib, work):
        raise RuntimeError((desktop.logs/lib).read_text())
    sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', work/lib], check=True)
    if variant == 'control':
        reference = out.parent if compact else source/'joined/candidate'
        sp.run(['cmp', reference/lib, work/lib], check=True)
    print(variant, (work/lib).stat().st_size, flush=True)

def contract(path):
    symbols = sp.check_output(['sparc-sun-solaris2.7-nm', '-D', '-P', path], text=True)
    dynamic = sp.check_output(['sparc-sun-solaris2.7-readelf', '-d', path], text=True)
    return (sorted(line.split()[:2] for line in symbols.splitlines()),
            [line for line in dynamic.splitlines() if '(NEEDED)' in line or '(SONAME)' in line])


if contract(out/'control'/lib) != contract(out/'candidate'/lib):
    raise RuntimeError('filter dynamic contract changed')
