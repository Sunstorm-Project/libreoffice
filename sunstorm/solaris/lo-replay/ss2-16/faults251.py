"""Classify guest reads by UFS backing file and ELF section, with exact counter checks."""
from pathlib import Path
import os
prefix=os.environ.get('SST251_UFS_PREFIX','/export/home/lo251/')
if prefix not in ('/export/home/lo251/','/export/home/lo37/'):
    raise ValueError('Unexpected guest installation prefix')
from collections import Counter,defaultdict
from bisect import bisect_right
from functools import lru_cache
import struct,sys
vm,blockmap,stage=map(Path,sys.argv[1:4])
ranges=[]
for line in blockmap.read_text().splitlines():
    start,size,pos,name=line.split('\t',3)
    ranges.append((int(start),int(start)+int(size),int(pos),name))
if not any(name==prefix+'libreoffice/program/soffice.bin' for _,_,_,name in ranges):
    raise ValueError('No soffice.bin in block map for '+prefix)
ranges.sort()
starts=[x[0] for x in ranges]
assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
@lru_cache(None)
def sections(path):
    with path.open('rb') as f:
        header=f.read(52)
        if not header.startswith(b'\x7fELF\x01\x02'):return []
        offset,=struct.unpack_from('>I',header,32)
        size,count,index=struct.unpack_from('>HHH',header,46)
        assert size==40
        f.seek(offset)
        rows=list(struct.iter_unpack('>10I',f.read(size*count)))
        f.seek(rows[index][4])
        names=f.read(rows[index][5])
        return sorted((r[4],r[4]+r[5],names[r[0]:].split(b'\0')[0].decode()) for r in rows if r[1]!=8 and r[5])
if len(sys.argv)==5:
    (span,)=[(a,b) for a,b,label in sections(stage/'libreoffice/program/libsofficeapp.so') if label=='.text']
    Path(sys.argv[4]).write_text('%d\t%d\n'%span)
def classify(off,n,full_path=False):
    end=off+n
    while off<end:
        idx=bisect_right(starts,off)-1
        if idx<0 or ranges[idx][1]<=off:
            stop=min(end,starts[idx+1] if idx+1<len(ranges) else end)
            yield '[other]','-',off,stop-off
        else:
            base,limit,pos,name=ranges[idx]
            stop=min(limit,end)
            pos+=off-base
            section='-'
            if name.startswith(prefix):
                path=stage/name[len(prefix):]
                if not full_path: name=path.name
                if path.is_file():
                    for a,b,label in sections(path):
                        if pos<a:
                            stop=min(stop,off+a-pos)
                            break
                        if pos<b:
                            section=label
                            stop=min(stop,off+b-pos)
                            break
            elif name.startswith('/usr/'):name='[usr]'+Path(name).name
            elif name!='[swap]': name='[other]'
            yield name,section,pos,stop-off
        assert stop>off
        off=stop
check={}
for line in (vm/'symbol-io.tsv').read_text().splitlines():
    key,_,n,_,ops,*rest=line.split()
    check[key]=(int(n),int(ops))
reads=[]
with (vm/'reads.trace').open() as f:
    for line in f:
        parts=line.split()
        assert parts[0]=='blk_co_preadv' and parts[5]=='offset'
        reads.append((int(parts[6]),int(parts[8])))
# The initial 512-byte disk-label probe precedes the device counters.
assert reads.pop(0)==(0,512)

prior=0
blocks=defaultdict(Counter)
for tag,(total,ops) in check.items():
    assert ops<=len(reads) and sum(n for _,n in reads[:ops])==total,(tag,total,ops,len(reads))
    items=Counter()
    other=Counter()
    for off,n in reads[prior:ops]:
        for name,kind,pos,length in classify(off,n):
            items[name,kind]+=length
            if name.startswith('[usr]'):other['OS /usr']+=length
            elif name.startswith('['):other[name]+=length
            elif name in ('libsofficeapp.so','libsclo.so'):other[name]+=length
            else:other['other package']+=length
            while length:
                count=min(length,4096-pos%4096)
                blocks[tag][name,pos//4096]+=count
                length-=count
                pos+=count
    assert sum(items.values())==sum(n for _,n in reads[prior:ops])
    prior=ops
    if tag=='test-base':continue
    if __import__('os').getenv('ELF_READS251')=='1':
        for (name,kind),n in sorted(items.items()):
            if not name.startswith('['):
                print(tag,name,kind,n,sep='\t',file=sys.stderr)
        continue
    print(tag,round(sum(items.values())/1048576,2),'MiB',[(k,round(v/1048576,2)) for k,v in other.most_common()])
    categories=Counter()
    for (name,kind),n in items.items():
        if name.startswith('['): continue
        if kind in ('.dynstr','.dynsym','.hash','.gnu.version','.gnu.version_r','.rela.dyn','.rela.plt','.dynamic'):
            categories['link metadata']+=n
        elif kind=='.text':categories['code']+=n
        elif kind=='.rodata':categories['constants']+=n
        else:categories['other']+=n
    print('package MiB',[(k,round(n/1048576,2)) for k,n in categories.most_common()])
    print('top KiB',[(n,s,round(v/1024)) for (n,s),v in items.most_common(7)])
    for name in ('libsofficeapp.so','libsclo.so'):
        counts=Counter({p:n for (k,p),n in blocks[tag].items() if k==name})
        print(name,'pages',len(counts),'read KiB',sum(counts.values())//1024,'most read',counts.most_common(3))
    if tag in ('first','formula','repeat','recalc'):
        for (name,page),amount in blocks[tag].items():
            if name in ('libsofficeapp.so','libsclo.so'):
                print(tag,name,page,amount,sep='\t',file=sys.stderr)
