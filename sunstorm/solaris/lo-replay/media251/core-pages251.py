"""Attribute resident virtual pages by overlapping ELF section and object bytes."""
from collections import Counter
from pathlib import Path
import struct,hashlib,sys
binary=Path('text-read251.so').read_bytes()
assert hashlib.sha256(binary).hexdigest()==Path('core251.sha').read_text().split()[0]
assert binary[:6]==b'\x7fELF\x01\x02'
offset=struct.unpack_from('>I',binary,32)[0]
stride,count,strings=struct.unpack_from('>HHH',binary,46)
headers=[struct.unpack_from('>10I',binary,offset+i*stride) for i in range(count)]
table=headers[strings][4]
lines=Path(sys.argv[1]).read_text().splitlines()
assert 'mapcode=0' in lines
resident=set()
for l in lines:
    if not l.startswith('corebits '):continue
    _,base,page,n,mask=l.split()
    base=int(base,16);page=int(page);n=int(n)
    assert len(mask)==(n+3)//4 and base%page==0
    for j in range(n):
        if int(mask[j//4],16)&(1<<(j%4)):resident.add(base+j*page)
assert resident
total=sum(int(l.split()[2]) for l in lines if l.startswith('libsofficeapp.so '))
assert total*1024==len(resident)*page
def overlap(a,size):
    return sum(min(p+page,a+size)-max(a,p) for p in range(a-a%page,a+size,page) if p in resident)
sec=Counter()
for pos,_,flags,a,_,size,*_ in headers:
    if flags&2:
        name=binary[table+pos:binary.index(0,table+pos)].decode()
        sec[name]=overlap(a,size)
sec['other']=total*1024-sum(sec.values())
assert sec['other']>=0
mods=Counter()
for l in Path('core-full251.map').read_text().splitlines():
    fields=l.split()
    if len(fields)<4: continue
    _,a,size,obj=fields[:4]
    key=obj.replace('/CxxObject/workdir/','/CxxObject/generated/').split('/CxxObject/')[-1].split('/')[0] or 'other'
    if key=='workdir': key=obj.split('/')[-1].split('(')[0]
    mods[key]+=overlap(int(a,16),int(size,16))
mods['unattributed']=sec['.text']-sum(mods.values())
assert mods['unattributed']>=0
print('core KiB',total)
for category,vals in [('section',sec),('text by module',mods)]:
    print(category,[(k,round(v/1024,1)) for k,v in vals.most_common(16)])
