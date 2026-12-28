"""Offline ELF32/SPARC .dynstr locality experiment. No ABI renaming or index changes."""
import argparse
import bisect
import collections
from pathlib import Path
import struct

CORE='libsofficeapp.so'
APPS=('libswlo.so','libsclo.so','libsdlo.so')

def check(cond,msg):
    if not cond: raise ValueError(msg)

class Elf:
    image_type = 3
    def __init__(self,b):
        self.b=b
        check(b[:6]==b'\x7fELF\x01\x02' and self.unpack('HH',16)==(self.image_type,2),
              'unexpected SPARC ELF32 image type')
        pos=self.word(32)
        size,count,idx=self.unpack('HHH',46)
        check(size==40 and idx<count,'section headers')
        sections=[self.unpack('10I',pos+size*i) for i in range(count)]
        table=sections[idx][4]
        self.sec={b[table+h[0]:b.index(0,table+h[0])].decode():h for h in sections}
        self.ss=self.sec['.dynstr']
        self.ds=self.sec['.dynsym']
        self.t=self.bytes('.dynstr')
        self.sy=list(struct.iter_unpack('>IIIBBH',self.bytes('.dynsym')))
        self.names=[self.t[i[0]:self.t.index(0,i[0])] for i in self.sy]
        self.now=set()
        self.plt=set()
        for section,ids in [('.rela.dyn',self.now),('.rela.plt',self.plt)]:
            if section in self.sec:
                ids.update(info>>8 for _,info,_ in struct.iter_unpack('>III',self.bytes(section)) if info>>8)
        self.links=[n for n,h in self.sec.items() if h[6]==self.ds[6]]

    def bytes(self,k):
        h=self.sec[k]
        return self.b[h[4]:h[4]+h[5]]
    def unpack(self,fmt,pos):
        return struct.unpack_from('>'+fmt,self.b,pos)
    def word(self,pos):
        return self.unpack('I',pos)[0]
    def imports(self,ids):
        return {self.names[i] for i in ids if not self.sy[i][-1]}
    def pinned(self):
        # Keep all non-symbol consumers at their original offsets, including
        # references to suffixes of symbol names. Reject unfamiliar string tags.
        check(set(self.links)<={'.dynamic','.dynsym','.gnu.version_r','.gnu.version_d'}, self.links)
        pinned={0}
        definitions={}
        for tag,v in struct.iter_unpack('>II',self.bytes('.dynamic')):
            if tag in (0x6ffffffc,0x6ffffffd):
                check(tag not in definitions,'duplicate version definition tag')
                definitions[tag]=v
            elif tag in (1,14,15,29,0x7fffffff,0x7ffffffd): pinned.add(v)
            elif tag not in (0,2,3,4,5,6,7,8,9,10,11,12,13,16,17,18,19,20,21,22,23,24,25,26,27,28,30,32,33,0x6ffffff0,0x6ffffff9,0x6ffffffb,0x6ffffffe,0x6fffffff):
                raise ValueError(hex(tag))
        if definitions or '.gnu.version_d' in self.sec:
            # A version name can also be an absolute symbol or a suffix.
            # Preserve every Verdaux string, including parent versions.
            h=self.sec.get('.gnu.version_d')
            check(h and h[1:3]==(0x6ffffffd,2) and h[6]==self.ds[6] and h[7]
                  and definitions=={0x6ffffffc:h[3],0x6ffffffd:h[7]},'version definitions')
            at=h[4]
            limit=at+h[5]
            for j in range(h[7]):
                check(at+20<=limit,'short version definition')
                ver,_,_,count,_,aux,step=self.unpack('HHHHIII',at)
                end=at+step if step else limit
                check(ver==1 and count and aux>=20 and end<=limit and
                      bool(step)==(j+1<h[7]),'invalid version definition')
                pos=at+aux
                for k in range(count):
                    check(pos+8<=end,'short version name')
                    name,more=self.unpack('II',pos)
                    check(0<name<len(self.t) and (more>=8 if k+1<count else not more),
                          'invalid version name')
                    pinned.add(name)
                    pos+=more
                at=end
        if '.gnu.version_r' in self.sec:
            p=self.sec['.gnu.version_r'][4]
            while True:
                _,n,name,aux,step=self.unpack('HHIII',p)
                pinned.add(name)
                q=p+aux
                for _ in range(n):
                    _,_,_,name,skip=self.unpack('IHHII',q)
                    pinned.add(name)
                    q+=skip
                if not step: break
                p+=step
        return pinned

    def chains(self):
        off=self.sec['.hash'][4]
        buckets,nsym=self.unpack('II',off)
        check(nsym==len(self.sy),'hash size')
        tab=self.unpack(str(buckets+nsym)+'I',off+8)
        seen=set()
        for bucket in range(buckets):
            i=tab[bucket]
            seq=[]
            while i:
                check(i<nsym and i not in seen,'invalid chain')
                seen.add(i)
                seq.append(i)
                i=tab[buckets+i]
            if seq: yield bucket,seq

    def pack(self,weights):
        b=bytearray(self.b)
        starts=[0]+[i+1 for i,x in enumerate(self.t[:-1]) if not x]
        def root(i):return starts[bisect.bisect_right(starts,i)-1]
        pins={root(i) for i in self.pinned()}
        byname=collections.defaultdict(list)
        for i,sym in enumerate(self.sy): byname[root(sym[0])].append(i)
        fixed=pins | (set(starts)-byname.keys())
        offsets={}
        begin=0
        for end in sorted(fixed | {len(self.t)}):
            segment=starts[bisect.bisect_left(starts,begin):bisect.bisect_left(starts,end)]
            dest=begin
            for src in sorted(segment,key=lambda r:min((-weights[i],i) for i in byname[r])):
                length=self.t.index(0,src)+1-src
                offsets[src]=dest
                p=self.ss[4]+dest
                b[p:p+length]=self.t[src:src+length]
                dest+=length
            check(dest==end,'string range')
            if end<len(self.t): begin=self.t.index(0,end)+1
        for i,sym in enumerate(self.sy):
            old=sym[0]; base=root(old)
            if base in offsets:
                struct.pack_into('>I',b,self.ds[4]+16*i,offsets[base]+old-base)
        out=type(self)(bytes(b))
        check(out.names==self.names,'symbol name changed')
        check([s[1:] for s in out.sy]==[s[1:] for s in self.sy],'symbol attribute changed')
        check(len(b)==len(self.b),'file size changed')
        for i in self.pinned():
            check(self.t[i:self.t.index(0,i)]==out.t[i:out.t.index(0,i)],'non-symbol string changed')
        # Byte-exact comparison outside string table and st_name fields.
        for i in range(len(self.sy)):
            off=self.ds[4]+16*i
            b[off:off+4]=self.b[off:off+4]
        off,size=self.ss[4:6]
        b[off:off+size]=self.b[off:off+size]
        check(b==self.b,'unrelated data changed')
        return out

    def pages(self,ids):
        pages=set()
        for i in ids:
            p=self.ss[3]+self.sy[i][0]
            pages.update(range(p//4096,(p+len(self.names[i]))//4096+1))
        return len(pages)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('program',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--by-bucket',action='store_true',
                    help='place names from each SysV hash chain together')
    args=ap.parse_args()
    args.out.mkdir(exist_ok=False)
    imports={}
    # Train only on the app and common native UI objects. These are estimates,
    # not records of actual runtime binding.
    for name in (CORE,*APPS,'libvclplug_genlo.so','libconfigmgrlo.so','libi18npoollo.so','libfilterconfiglo.so'):
        e=Elf((args.program/name).read_bytes())
        imports[name]=(e.imports(e.now),e.imports(e.plt))
    for name in (CORE,*APPS):
        e=Elf((args.program/name).read_bytes())
        profiles={}
        weights=collections.Counter()
        bucket_count=e.word(e.sec['.hash'][4])
        chains=list(e.chains())
        for app in APPS if name==CORE else [name]:
            for eager in (False,True):
                targets=set()
                for lib,(now,plt) in imports.items():
                    if lib!=name and (lib==app or lib not in APPS):
                        targets.update(now)
                        if eager:targets.update(plt)
                ids=e.now.copy()
                if eager:ids.update(e.plt)
                # Include hash collisions up to each requested definition.
                for _,seq in chains:
                    last=max((j for j,i in enumerate(seq) if e.names[i] in targets and e.sy[i][-1]),default=-1)
                    ids.update(seq[:last+1])
                profiles[app,eager]=ids
                for i in ids: weights[i]+=1 if eager else 8
        if args.by_bucket:
            # A failed lookup may compare every name in the bucket.
            # Change only placement, preserving lookup order and indices.
            weights=collections.Counter({i:bucket_count-bucket
                                         for bucket,seq in chains for i in seq})
        out=e.pack(weights)
        if args.by_bucket:
            for label,obj in [('before',e),('after',out)]:
                misses=sum(obj.pages(seq) for _,seq in chains)
                hits=sum(obj.pages(seq[:j+1]) for _,seq in chains for j in range(len(seq)))
                print(name,label,'modeled string pages summed over chains',misses,
                      'summed over prefixes',hits)
        for (app,eager),ids in profiles.items():
            print(name,app,'all PLT' if eager else 'non-PLT',len(ids),'symbol strings, modeled pages',e.pages(ids),'->',out.pages(ids))
        (args.out/name).write_bytes(out.b)
        (args.out/name).chmod(0o755)
if __name__=='__main__': main()
