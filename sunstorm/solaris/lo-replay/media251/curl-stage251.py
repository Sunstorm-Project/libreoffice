"""Redirect only verified DT_NEEDED entries in a private test image."""
import struct,sys,shutil
from pathlib import Path
root=Path(sys.argv[1])
old=b'libcurl.so.4'
new=b'lo_curl.so.4'
assert len(old)==len(new)
def parse(path):
    b=path.read_bytes()
    assert b[:6]==b'\x7fELF\x01\x02'
    start=struct.unpack_from('>I',b,32)[0]
    sections=[struct.unpack_from('>10I',b,start+i*40) for i in range(struct.unpack_from('>H',b,48)[0])]
    symbols=set()
    offsets=[]
    for s in sections:
        if s[1] not in (6,11): continue
        base=sections[s[6]][4]
        for fields in struct.iter_unpack('>II' if s[1]==6 else '>IIIBBH',b[s[4]:s[4]+s[5]]):
            i=base+fields[1 if s[1]==6 else 0]
            if s[1]==6:
                if fields[0]==1 and b[i:i+len(old)+1]==old+b'\0': offsets.append(i)
            elif b[i:i+5]==b'curl_':
                symbols.add((b[i:b.index(b'\0',i)],bool(fields[-1])))
    return offsets,symbols
bridge=Path(new.decode())
exports={name for name,defined in parse(bridge)[1] if defined}
plans=[]
for name in ('libsofficeapp.so','libLanguageToollo.so','libuuilo.so'):
    p=root/name
    offsets,symbols=parse(p)
    assert len(offsets)==1 and all(not defined and sym in exports for sym,defined in symbols),symbols
    plans.append((p,offsets[0]))
    print(name,len(symbols),'curl references')
for p,offset in plans:
    with p.open('r+b') as f:
        f.seek(offset)
        f.write(new)
shutil.copy2(bridge,root/bridge)
