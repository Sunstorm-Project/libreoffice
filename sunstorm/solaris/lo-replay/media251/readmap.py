"""Attribute QEMU blk_co_preadv requests to ISO9660 Rock Ridge files."""
import sys,collections,bisect,os
iso,trace,device,*milestones=sys.argv[1:]
seen=set()
requested=0
requests=other_bytes=other_requests=0
f=open(iso,'rb')
def get(pos,n):
    f.seek(pos)
    return f.read(n)
def number(b):
    return int.from_bytes(b[:4],'little')
def entries(r):
    while len(r)>=4 and r[2]>=4:
        v,r=r[:r[2]],r[r[2]:]
        if v[:2]==b'NM': yield v[5:]
        if v[:2]==b'CE': yield from entries(get(number(v[4:])*2048+number(v[12:]),number(v[20:])))
files=[]
import struct
sections=collections.Counter()
regions={}
def region(i,pos):
    if i not in regions:
        start,end,path=files[i]
        hdr=get(start,52)
        parts=[]
        if hdr[:6]==b'\x7fELF\x01\x02':
            off=struct.unpack_from('>I',hdr,32)[0]
            stride,count,names=struct.unpack_from('>HHH',hdr,46)
            rows=[struct.unpack('>10I',get(start+off+j*stride,40)) for j in range(count)]
            table=get(start+rows[names][4],rows[names][5])
            for r in rows:
                if r[1]==8 or not r[5]:continue
                parts.append((start+r[4],start+r[4]+r[5],table[r[0]:].split(b'\0')[0].decode()))
        regions[i]=parts
    for a,b,n in regions[i]:
        if a<=pos<b:return n
    return 'other' 
def visit(rec,path):
    start=number(rec[2:])*2048
    size=number(rec[10:])
    if rec[25]&2:
        buf=get(start,size)
        i=0
        while i<size:
            if not buf[i]:
                i=(i//2048+1)*2048
                continue
            r=buf[i:i+buf[i]]
            i+=len(r)
            n=r[32]
            raw=r[33:33+n]
            if raw in (b'\0',b'\1'):continue
            nm=b''.join(entries(r[33+n+(1-n%2):])) or raw
            visit(r,path+'/'+nm.decode(errors='replace'))
    elif size:
        files.append((start,start+size,path))
pvd=get(16*2048,2048)
assert pvd[1:6]==b'CD001'
visit(pvd[156:190],'')
files.sort()
starts=[x[0] for x in files]
reads=collections.Counter()
blocks=collections.defaultdict(set)
target=os.getenv('READMAP_TARGET')
if target:
    base,limit,filename=next(x for x in files if x[2]==target)
    import hashlib
    print('#',hashlib.sha256(get(base,limit-base)).hexdigest())
for line in open(trace):
    v=line.split()
    if len(v)<9 or v[0]!='blk_co_preadv': continue
    if v[2]!=device:
        other_bytes+=int(v[8])
        other_requests+=1
        continue
    requests+=1
    pos=int(v[6])
    end=pos+int(v[8])
    if target:
        if pos<limit and end>base:print(max(0,pos-base),min(end,limit)-base)
        continue
    while pos<end:
        i=bisect.bisect_right(starts,pos)-1
        name=files[i][2] if i>=0 and pos<files[i][1] else 'other'
        stop=min(end,2048*(1+pos//2048))
        leaf=name.rsplit('/',1)[-1]
        if leaf in milestones and leaf not in seen:
            seen.add(leaf)
            if os.getenv('READMAP_COUNTS'):
                print('counts',leaf,requests-1,other_requests,other_bytes//1024)
            print('first',leaf,'KiB',requested//1024,'dynstr',sections['.dynstr']//1024,'text',sections['.text']//1024)
        requested+=stop-pos
        sections[region(i,pos) if name!="other" else "other"]+=stop-pos
        reads[name]+=stop-pos
        blocks[name].add(pos//2048)
        pos=stop
if target:sys.exit(0)
print(len(files),'files, KiB read',sum(reads.values())//1024,'distinct sectors KiB',sum(map(len,blocks.values()))*2)
for n,total in reads.most_common(14):
    print(total//1024,len(blocks[n])*2,n)

print([(n,v//1024) for n,v in sections.most_common(12)])
