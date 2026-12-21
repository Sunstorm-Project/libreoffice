"""Compile the matched SPARC view contact with and without the private overlay."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

recipe = runpy.run_path(str(Path(__file__).with_name('view-cache251.py')))
header,unit = recipe['header'],recipe['unit']


def build(base,out):
    root = Path('/src')
    cc = 'sparc-sun-solaris2.7-g++'
    row, = [x for x in (base/'log3').read_text().splitlines() if ' -c $S/'+str(unit)+' ' in x]
    row = row[row.index(cc+' '):]
    for key, value in [('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                       ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')]:
        row = row.replace(key, value)
    args = shlex.split(row)
    src,obj = args.index('-c')+1,args.index('-o')+1
    if (args[src]!=str(root/unit) or '-fPIC' not in args or '-O2' not in args or
            any(a.startswith('-M') for a in args) or '&&' in args):
        raise ValueError('unexpected drawing compile')
    args.extend(['-ffunction-sections','-Os'])
    out.mkdir()
    reference = base/unit.with_suffix('.o')
    args[obj] = str(out/'control.o')
    subprocess.run(args,cwd=root,check=True)
    if Path(args[obj]).read_bytes()!=reference.read_bytes():
        raise ValueError('drawing control differs')
    for file in (unit,header):
        (out/file).parent.mkdir(parents=True,exist_ok=True)
        (out/file).write_bytes((root/file).read_bytes())
    recipe['apply'](out)
    args[src],args[obj] = str(out/unit),str(out/unit.with_suffix('.o'))
    changed = [cc,'-I'+str(out/'include'),*args[1:],'-iquote',str((root/unit).parent)]
    subprocess.run(changed,cwd=root,check=True)
    # Check the base and derived layout with the actual SPARC compiler.
    test = out/'sizes.cxx'
    test.write_text('''#include <svx/sdr/contact/viewcontact.hxx>
struct Derived251 : sdr::contact::ViewContact { int marker; };
char base_size[sizeof(sdr::contact::ViewContact)];
char child_size[sizeof(Derived251)];
char base_align[alignof(sdr::contact::ViewContact)];
''')
    def sizes(flags,name):
        path = out/name
        flags[flags.index('-c')+1]=str(test)
        flags[flags.index('-o')+1]=str(path)
        subprocess.run(flags,cwd=root,check=True)
        listing = subprocess.check_output(['sparc-sun-solaris2.7-nm','-S',path],text=True)
        return {items[3]:int(items[1],16) for line in listing.splitlines()
                if len(items:=line.split())==4 and items[3] in {'base_size','child_size','base_align'}}
    layout = sizes(args.copy(),'old-size.o')
    if len(layout)!=3 or layout!=sizes(changed.copy(),'new-size.o'):
        raise ValueError('changed ViewContact layout')
    print('matched SPARC object and sizes',layout)


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
