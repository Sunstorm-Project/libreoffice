"""Compare lookup results and relocation semantics in the actual staged pair."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
m = runpy.run_path(str(here/'lookup-reuse251.py'))
check = m['check']
records = runpy.run_path(str(here/'check-reloc-order251.py'))['records']
manifest = runpy.run_path(str(here/'check-definition-index251.py'))['manifest']


def chains(image):
    def entry(i):
        version = image.unpack('H',image.sec['.gnu.version'][4]+2*i)
        return image.names[i], image.sy[i][1:], version
    return {key:[entry(i) for i in seq] for key,seq in image.chains()}


def report(old,new):
    a,b = manifest(old),manifest(new)
    names = (m['core'],*m['apps'])
    check(a.keys()==b.keys() and {n for n in a if a[n]!=b[n]}==
          {'libreoffice/program/'+n for n in names},'unexpected changes')
    for name in names:
        x,y = [m['ops']['read_image'](p/'tree/libreoffice/program',name) for p in (old,new)]
        check(chains(x)==chains(y),'changed symbol resolution')
        for section in ('.rela.dyn','.rela.plt'):
            check(all(a==b for a,b in zip(records(x,section),records(y,section),strict=True)),section)
        for section in x.sec:
            if section not in ('.dynsym','.dynstr','.hash','.gnu.version','.rela.dyn','.rela.plt'):
                check(x.bytes(section)==y.bytes(section),section)
        print(name,'matched lookup chains, versions, relocations and other sections')


if __name__=='__main__':
    report(*map(Path,sys.argv[1:]))
