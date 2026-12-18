"""Inventory symbols from the complete private ELF32 SPARC program directory."""
from pathlib import Path
import struct,sys
root=Path(sys.argv[1])
for f in sorted(root.rglob('*')):
    if not f.is_file():
        continue
    with f.open('rb') as source:
        if source.read(4)!=b'\x7fELF':
            continue
        source.seek(0)
        data=source.read()
    if data[4:6]!=b'\x01\x02' or struct.unpack_from('>H',data,18)[0] not in (2,18):
        raise ValueError(f'Wrong architecture in {f}')
    off=struct.unpack_from('>I',data,32)[0]
    size,count,index=struct.unpack_from('>HHH',data,46)
    if size!=40 or not count:
        raise ValueError(f'No section table in {f}')
    rows=[struct.unpack_from('>10I',data,off+i*size) for i in range(count)]
    for r in rows:
        if r[1]!=11:
            continue
        strings=rows[r[6]][4]
        for n,v,length,info,other,idx in struct.iter_unpack('>IIIBBH',data[r[4]:r[4]+r[5]]):
            if n and info>>4:
                print(f.relative_to(root),'D' if idx else 'U',data[strings+n:data.index(b'\0',strings+n)].decode())
