"""Count SPARC ELF32 relocation target pages, excluding lazy PLT slots."""
import struct
import sys
from pathlib import Path
from collections import Counter

def inspect(path, page=4096):
    with path.open('rb') as f:
        header=f.read(52)
        if header[:6]!=b'\x7fELF\x01\x02' or struct.unpack_from('>H', header,18)[0]!=2:
            return
        f.seek(struct.unpack_from('>I',header,32)[0])
        sections=[struct.unpack('>10I', f.read(40)) for _ in range(struct.unpack_from('>H',header,48)[0])]
        counts=Counter()
        affected=set()
        for section in sections:
            if section[1]!=4 or not section[2]&2:
                continue
            f.seek(section[4])
            for target, info, _ in struct.iter_unpack('>IIi', f.read(section[5])):
                kind=info&255
                if kind in (0,21): # NONE or JMP_SLOT
                    continue
                counts[kind]+=1
                affected.add(target//page)
        return len(affected)*page//1024, sum(counts.values()), counts[22], path.name

if __name__=='__main__':
    root=Path(sys.argv[1])
    items=[inspect(p) for p in root.glob('*.so*') if p.is_file() and not p.is_symlink()]
    print('target_KiB relocations relative file')
    for item in sorted(filter(None,items),reverse=True):
        print(*item)
