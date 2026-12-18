"""Check ELF32 SPARC symbols against the actual packaged consumers."""
from pathlib import Path
import struct, sys

def symbols(path):
    with path.open('rb') as f:
        head=f.read(52)
        if not head.startswith(b'\x7fELF'): return {},set()
        assert head[4:6]==b'\1\2' and len(head)==52,path
        off=struct.unpack_from('>I',head,32)[0]
        size,count=struct.unpack_from('>HH',head,46)
        assert size==40 and count>0,path
        f.seek(off)
        sections=[struct.unpack('>10I',f.read(size)) for i in range(count)]
        def data(idx):
            h=sections[idx]
            f.seek(h[4])
            return f.read(h[5])
        exports={}
        imports=set()
        for i,h in enumerate(sections):
            if h[1]!=11: continue
            strings=data(h[6])
            for n,_,sz,info,vis,idx in struct.iter_unpack('>IIIBBH',data(i)):
                if not n or info>>4 not in (1,2): continue
                name=strings[n:strings.index(b'\0',n)]
                if not idx: imports.add(name)
                else: exports[name]=(info,vis,sz if info&15==1 else 0)
        return exports,imports

p=Path(sys.argv[1])
base,old=symbols(p/'libsofficeapp.so')
new,imports=symbols(Path(sys.argv[2]))
assert len(base)>10000 and len(new)>10000
gone=base.keys()-new.keys()
added=new.keys()-base.keys()
changed={n for n in base.keys()&new.keys() if base[n]!=new[n]}
print('missing',len(gone),'added',len(added),'changed',len(changed),'new imports',len(imports-old))
assert not changed,sorted(changed)[:5]
assert all(base[n][0]>>4==2 for n in gone),[n for n in gone if base[n][0]>>4!=2][:5]
assert all(new[n][0]>>4==2 for n in added),[n for n in added if new[n][0]>>4!=2][:5]
scanned=0
for file in p.rglob('*'):
    if not file.is_file() or file.name=='libsofficeapp.so': continue
    _,used=symbols(file)
    if used: scanned+=1
    assert not used&gone,(file,used&gone)
providers=set()
for name in ('libstdc++.so.6','libgcc_s.so.1'):
    if (p/name).exists():providers.update(symbols(p/name)[0])
assert not imports-old-providers, sorted(imports-old-providers)[:6]
print(scanned,'dynamic consumers checked')
