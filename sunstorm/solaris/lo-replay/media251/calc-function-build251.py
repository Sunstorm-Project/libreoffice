"""Rebuild the two Calc objects and preserve the dialog split's symbol visibility."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path as P
import runpy
import shlex
import shutil
import subprocess
import sys

root = P.cwd()
ops, module, dialog, base = [P(p).resolve() for p in sys.argv[1:]]
generate = runpy.run_path(str(P(__file__).with_name('calc-function-text251.py')))['generate']
generate(P('/src'), ops, root/'fixed')
(root/'control').mkdir()
cmds = (module/'commands').read_text().splitlines()
symbols = runpy.run_path(str(dialog/'draw-providers251.py'))['symbols']
exposed = dialog/'0-66-funcdesc.o'


def compile(name):
    shell=name=='cellsh1'
    stem='sc/source/'+('ui/view/cellsh' if shell else 'core/data/funcdesc')
    line,=[l for l in cmds if ' -c $S/'+stem+'.cxx ' in l]
    cmd=line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key,value in (('$S/','/src/'),('$W/','/tmp/check/workdir/'),('$B/','/tmp/check/'),('$I/','/tmp/check/instdir/')):
        cmd=cmd.replace(key,value)
    a=shlex.split(cmd)
    if '-fPIC' not in a or set(a)&{'&&','-MD','-MMD','-MF'}:
        raise ValueError('unexpected compilation flags')
    i=a.index('-c')+1
    j=a.index('-o')+1
    if shell:
        a[i]=str(ops/'sc/source/ui/view/cellsh1.cxx')
        original=ops/'cellsh1.o'
        a+=['-I/src/sc/source/ui/view','-I/src/svx/inc','-ffunction-sections']
    else:
        original=module/'split'/(stem+'.o')
        a.append('-ffunction-sections')
    for mode in ['control','fixed']:
        obj=root/mode/(name+'.o')
        a[j]=str(obj)
        if mode=='fixed':a[i]=str(root/mode/(name+'.cxx'))
        subprocess.run(a,cwd='/src',check=True)
        if mode=='control' and obj.read_bytes()!=original.read_bytes():raise ValueError((name,'control mismatch'))
        if not shell:
            names={n for n,d,o,pos in symbols(exposed.read_bytes()) if o&3==0}
            data=bytearray(obj.read_bytes())
            for n,d,o,pos in symbols(data):
                if n in names and o&3 in (1,2):data[pos]&=0xfc
            obj.write_bytes(data)
            if mode=='control' and obj.read_bytes()!=exposed.read_bytes():raise ValueError('visibility mismatch')
        print(mode,name,obj.stat().st_size,flush=True)

with ThreadPoolExecutor(2) as pool:
    list(pool.map(compile, ['funcdesc','cellsh1']))

for suffix in ('list','ld'):
    name = 'libsclo.so.'+suffix
    data = (base/name).read_text()
    for original, obj in [(ops/'cellsh1.o','cellsh1.o'), (exposed,'funcdesc.o')]:
        if suffix == 'list' and data.splitlines().count(str(original)) != 1:
            raise ValueError(original)
        data = data.replace(str(original), str(root/'fixed'/obj))
    (root/name).write_text(data)
shutil.copyfile(base/'runs.o', root/'runs.o')
