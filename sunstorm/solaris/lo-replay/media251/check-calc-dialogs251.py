"""Audit the installed private Calc dialog boundary and loader footprint."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-program251.py'))
Image, check = audit['Image'], audit['require']
Elf = runpy.run_path(str(here/'symbol-layout251.py'))['Elf']
calc, dialogs = 'libsclo.so', 'libsstscdialogs.so'
entry = 'sst_calc_dialog_v1'


def footprint(path):
    elf = Elf(path.read_bytes())
    loads = [elf.unpack('8I',elf.word(28)+32*i) for i in range(elf.unpack('H',44)[0])]
    writable = sum(h[5] for h in loads if h[0]==1 and h[6]&2)
    return len(elf.b), writable, elf.sec['.rela.dyn'][5]//12


def compare(old, new):
    images = {p.name:Image(p) for p in new.iterdir() if '.so' in p.name or p.name=='soffice.bin'}
    base, engine, provider = Image(old/calc),images[calc],images[dialogs]
    check(provider.defs=={entry} and calc in provider.needed, 'wrong provider')
    check(engine.needed==base.needed and all(dialogs not in i.needed for i in images.values()),
          'eager dialog dependency')
    check(all(s.encode()+b'\0' in (new/calc).read_bytes() for s in (dialogs,entry)),
          'missing loader names')
    for n,i in images.items():
        if n!=calc:
            check(not (engine.defs-base.defs)&i.defs, ('duplicate definition',n))
            check(not (base.defs-engine.defs)&(i.refs|i.weak_refs), ('lost export',n))
    check(not (engine.defs-base.defs)-provider.refs,'unnecessary export')
    check(not any('CreateRefDialogController' in s for s in provider.refs),'recursive dispatch')
    ui = images['libforuilo.so'].defs
    check((base.refs & ui)==((engine.refs | provider.refs) & ui),'lost formula references')
    for path in (old/calc,new/calc,new/dialogs):
        print(path.name,*footprint(path))


if __name__ == '__main__':
    compare(*(Path(p) for p in sys.argv[1:]))
