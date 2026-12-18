"""Inventory C++ symbols exclusive to one staged Solaris ELF image."""
from pathlib import Path
from collections import Counter
import sys,struct,re
def symbols(path):
    with path.open('rb') as f:
        h=f.read(52)
        if h[:6]!=b'\x7fELF\x01\x02':return
        f.seek(struct.unpack_from('>I',h,32)[0])
        sections=[struct.unpack('>10I',f.read(40)) for _ in range(struct.unpack_from('>H',h,48)[0])]
        for s in sections:
            if s[1]!=11:continue
            t=sections[s[6]]
            f.seek(t[4])
            strings=f.read(t[5])
            f.seek(s[4])
            for i,_,_,info,vis,idx in struct.iter_unpack('>IIIBBH',f.read(s[5])):
                if strings[i:i+2]==b'_Z':
                    yield strings[i:strings.index(b'\0',i)].decode(),info,vis,idx

if __name__=='__main__':
    root=Path(sys.argv[1])
    main=root/'libreoffice/program/libsofficeapp.so'
    keep=set()
    for f in root.rglob('*'):
        if f.is_file() and f!=main:
            keep.update(n for n,*_ in symbols(f))
    names={n for n,info,vis,idx in symbols(main) if idx and not vis and info in (17,33,34) and n not in keep and re.fullmatch('_Z[A-Za-z0-9_]+',n)}
    print(len(keep),len(names),sum(len(n)+1 for n in names),Counter(n[:4] for n in names).most_common(12))
    # Retain whole RTTI/vtable families shared with other packaged modules.
    prefix=('_ZTS','_ZTI','_ZTV','_ZTT')
    external={n[4:] for n in keep if n.startswith(prefix)}
    local=sorted(n for n in names if n.startswith(prefix) and n[4:] not in external)
    assert local
    print(len(local),'private type symbols',sum(len(n)+1 for n in local),'name bytes')
    Path(sys.argv[2] if len(sys.argv)>2 else 'private-data251.list').write_text('\n'.join(local)+'\n')
