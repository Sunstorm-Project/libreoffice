"""Check complete before/after SS2 manifests, callers, and Calc lookup ordering."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
plan = runpy.run_path(str(here/'one-font.py'))
audit = runpy.run_path(str(here.parent/'check-program251.py'))
index = runpy.run_path(str(here.parent/'definition-index251.py'))
Image, require = audit['Image'], audit['require']
Elf = index['Elf']
fonts = plan['fonts']
fc = plan['fc']
program = Path('libreoffice/program')


def manifest(root):
    result = {}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ',1)
        path = Path(name)
        require(not path.is_absolute() and '..' not in path.parts and path not in result, name)
        src = root/'tree'/path
        require(not src.is_symlink() and sha256(src.read_bytes()).hexdigest()==digest, name)
        result[path] = digest
    return result


def check_calc(old,new):
    def symbols(elf):
        return Counter((name, *sym[1:], elf.unpack('H',elf.sec['.gnu.version'][4]+2*i)
                        if '.gnu.version' in elf.sec else ())
                       for i,(name,sym) in enumerate(zip(elf.names,elf.sy)))
    def search(elf):
        result = {}
        for chain in index['index'](elf)[2].values():
            for i in chain:
                result.setdefault(elf.names[i],[]).append(elf.sy[i][1:])
        return result
    require(old.sec==new.sec and symbols(old)==symbols(new) and search(old)==search(new),
            'Calc symbol change')
    require(all(old.bytes(n)==new.bytes(n) for n in old.sec
                if n not in ('.hash','.dynsym','.dynstr')), 'Calc changed outside lookup tables')
    for _,info,_ in index['ops']['relocations'](old):
        i = info >> 8
        require(old.names[i]==new.names[i] and old.sy[i][1:]==new.sy[i][1:], 'Calc relocation')


def compare(before, after):
    a,b = manifest(before),manifest(after)
    require(a.keys()==b.keys(),'Package inventory changed')
    old = before/'tree'/program
    new = after/'tree'/program
    plan['verify'](new,Image)
    provider = Image(new/fc)
    full = fonts(provider.defs)
    changed = {n for n in a if a[n]!=b[n]}
    expected = {program/n for n in (plan['core'],fc,'libcairo-lo.so.2',*plan['clients'])}
    require(expected <= changed <= expected|{program/'libsclo.so'},'Review changed set')
    names = set()
    total = Counter()
    for rel in sorted(changed):
        x,y = old/rel.name,new/rel.name
        left,right = Image(x),Image(y)
        require(left.needed==right.needed and left.weak_refs==right.weak_refs,rel)
        require(left.defs-fonts(left.defs)==right.defs-fonts(right.defs),rel)
        require(right.refs-left.refs <= full,rel)
        names.update(fonts(left.defs))
        u,v = Elf(x.read_bytes()),Elf(y.read_bytes())
        if rel.name=='libsclo.so':
            check_calc(u,v)
        total['bytes'] += len(u.b)-len(v.b)
        for section in ('.text','.rodata','.rela.dyn','.rela.plt'):
            total[section] += u.sec[section][5]-v.sec[section][5]
        print(rel.name,len(u.b),len(v.b),len(fonts(right.refs)))
    require(full==names,'FreeType API change')
    print(len(a),'files',len(full),'font definitions',dict(total))


if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
