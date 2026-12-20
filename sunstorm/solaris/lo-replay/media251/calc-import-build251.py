"""Replay the two Calc imports against a verified SPARC module link."""
from pathlib import Path
import runpy
import shlex
import shutil
import subprocess
import sys

generate = runpy.run_path(str(Path(__file__).with_name('calc-import251.py')))['generate']


def build(commands, base, out):
    src = Path('/src')
    root = Path('/tmp/check')
    out.mkdir()
    control, fixed = out/'control', out/'fixed'
    control.mkdir()
    generate(src, fixed)
    lines = commands.read_text().splitlines()
    objects = (base/'libsclo.so.list').read_text().splitlines()
    replacements = []
    for unit, template in [('core/tool/formulaopt', 'core/tool/calcconfig'),
                           ('filter/xml/xmlimprt', 'filter/xml/xmlimprt')]:
        # The saved module commands contain calcconfig from the same
        # library. Require byte equality for formulaopt before using it.
        line, = [s for s in lines if ' -c $S/sc/source/'+template+'.cxx ' in s]
        cc = 'sparc-sun-solaris2.7-g++'
        cmd = line.split(cc+' ', 1)[1].split('&&')[0].replace(template, unit)
        for var, folder in [('$S', src), ('$W', root/'workdir'),
                            ('$B', root), ('$I', root/'instdir')]:
            cmd = cmd.replace(var+'/', str(folder)+'/')
        args = shlex.split(cmd)
        i, j = args.index('-c')+1, args.index('-o')+1
        source = src/'sc/source'/(unit+'.cxx')
        if (Path(args[i]) != source or '-DSC_DLLIMPLEMENTATION' not in args
                or any(a.startswith('-M') for a in args)):
            raise ValueError(unit)
        obj, = [Path(s) for s in objects if s.endswith('/sc/source/'+unit+'.o')]
        if unit.endswith('xmlimprt'):
            args.append('-ffunction-sections')
        args[j] = str(control/obj.name)
        subprocess.run([cc, *args], check=True, cwd=src)
        if (control/obj.name).read_bytes() != obj.read_bytes():
            raise ValueError(('different control', obj))
        args[j], args[i] = str(fixed/obj.name), str(fixed/source.name)
        subprocess.run([cc, *args, '-I'+str(source.parent)], check=True, cwd=src)
        replacements.append(obj)
    for suffix in ('list', 'ld'):
        name = 'libsclo.so.'+suffix
        data = (base/name).read_text()
        for obj in replacements:
            data = data.replace(str(obj), str(fixed/obj.name))
        (out/name).write_text(data)
    shutil.copyfile(base/'runs.o', out/'runs.o')


if __name__ == '__main__':
    build(*(Path(s).resolve() for s in sys.argv[1:]))
