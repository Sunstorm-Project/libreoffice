"""Retain the 332 name order only for a relink with matching symbol requests."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
names = runpy.run_path(str(here/'desktop-names251.py'))
probes,check = names['probes'],names['check']
stage = probes['stage']


def transfer(reference,control,order,out):
    # Check both controls after applying the same fixed-call pass. No
    # execution samples or executable addresses are transferred.
    old = stage['Executable']((reference/stage['main']).read_bytes())
    src = stage['Executable']((control/stage['main']).read_bytes())
    with TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp)
        for file in control.iterdir():
            if file.is_file() and ('.so' in file.name or file.name==stage['main']):
                (root/file.name).hardlink_to(file)
        for name, data in probes['calls']['prepare'](control):
            target = root/name
            target.unlink()
            target.write_bytes(data)
        new = probes['place'](root,src)
        a,b = (probes['streams'](path,elf) for path,elf in ((reference,old),(root,new)))
    check(a==b and old.names==new.names and old.ss==new.ss and old.ds==new.ds and
          all(old.bytes(s)==new.bytes(s) for s in
              ('.hash','.dynstr','.gnu.version','.gnu.version_r')) and
          all(x[0]==y[0] and x[3:]==y[3:] for x,y in zip(old.sy,new.sy,strict=True)),
          'desktop lookup profile no longer matches')
    original = names['place'](old,a,order)
    indices = [int(s) for s in order.read_text().splitlines()[2:]]
    result = names['apply'](new,indices,names['prefix'](new,b))
    check(result.t==original.t,'different name layout')
    with out.open('x') as stream:
        print(sha256(new.b).hexdigest(),sha256(result.b).hexdigest(),*indices,
              sep='\n',file=stream)
    check(names['place'](new,b,out).b==result.b,'name layout replay differs')


if __name__=='__main__':
    transfer(*map(Path,sys.argv[1:]))
