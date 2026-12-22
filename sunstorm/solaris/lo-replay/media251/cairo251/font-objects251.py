# SPDX-License-Identifier: MPL-2.0
"""Split the existing Solaris font code into separately placeable functions."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import shlex
import shutil
import subprocess
import sys

cc = 'sparc-sun-solaris2.7-gcc'
ar = 'sparc-sun-solaris2.7-ar'


def run(*args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True).splitlines()


def rebuild(root, work):
    # Recreate only the makefile fragments in a private copy. The gbuild
    # target can remove them after building the static library.
    src = root/'freetype'
    ft = work/'freetype'
    shutil.copytree(src, ft)
    unix = ft/'builds/unix'
    shutil.copyfile(unix/'unix.mk', ft/'config.mk')
    run('./config.status', 'unix-cc.mk', 'unix-def.mk', cwd=unix)
    archive = src/'instdir/lib/libfreetype.a'
    order = run(ar, 't', archive, cwd=work)
    if len(set(order)) != 44 or len(order) != 44 or any(Path(n).name != n for n in order):
        raise ValueError('review FreeType archive')
    targets = [(ft/'objs'/name).with_suffix('.lo') for name in order]
    commands = run('make', '-Bn', *targets, cwd=ft)
    jobs = {}
    for line in commands:
        if '--mode=compile' not in line:
            continue
        tool, mode, *args = shlex.split(line)
        if (tool, mode, args[0]) != ('./builds/unix/libtool', '--mode=compile', cc):
            raise ValueError(line)
        i = args.index('-o')
        target = Path(args[i+1])
        if target not in targets or target.stem in jobs or args.count('-c') != 1:
            raise ValueError(line)
        args[i:i+2] = ['-fPIC', '-DPIC', '-ffile-prefix-map='+str(ft)+'='+str(src)]
        jobs[target.stem] = ft, args, src/'objs'/target.with_suffix('.o').name
    if len(jobs) != len(order):
        raise ValueError('incomplete FreeType recipes')
    fc = root/'fontconfig/src'
    objects = sorted((fc/'.libs').glob('*.o'))
    if len(objects) != 29:
        raise ValueError('review Fontconfig inputs')
    command = runpy.run_path(str(Path(__file__).with_name('installed-fonts251.py')))['font_command']
    for obj in objects:
        name = obj.stem
        if name in jobs:
            raise ValueError(name)
        generated = work/'trial' if name in ('fccache', 'fcxml') else None
        if generated is not None:
            obj = generated/obj.name
        jobs[name] = fc, command(fc, name, generated), obj

    plain = work/'original'
    split = work/'sectioned'
    plain.mkdir()
    split.mkdir()

    def compile_one(job):
        cwd, args, obj = job
        if not {'-mcpu=v7', '-O2', '-fPIC', '-c'} <= set(args):
            raise ValueError(obj)
        subprocess.run([*args, '-o', plain/obj.name], cwd=cwd, check=True)
        if (plain/obj.name).read_bytes() != obj.read_bytes():
            return obj.name
        subprocess.run([*args, '-ffunction-sections', '-o', split/obj.name], cwd=cwd, check=True)

    with ThreadPoolExecutor(4) as pool:
        bad = list(filter(None, pool.map(compile_one, jobs.values())))
    if bad:
        raise ValueError(('different font inputs', bad))
    for folder in (plain, split):
        run(ar, 'rcs', 'libfreetype.a', *order, cwd=folder)
        (folder/'fc.objects').write_text(''.join(str(folder/p.name)+'\n' for p in objects))
    # The archive includes per-member timestamps. Check the ordered
    # member contents, then check the linked library independently.
    for name in order:
        if subprocess.check_output([ar, 'p', archive, name]) != (plain/name).read_bytes():
            raise ValueError(('changed FreeType member', name))
    print(len(jobs), 'font objects reproduced and sectioned')


if __name__ == '__main__':
    rebuild(*map(Path, sys.argv[1:]))
