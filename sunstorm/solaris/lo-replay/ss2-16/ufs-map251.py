"""Read-only block map for the private Sun-labelled big-endian Solaris UFS1 disk."""
import mmap,sys,struct,stat
from pathlib import Path
import os,hashlib,runpy
from contextlib import contextmanager
if not __debug__:
    raise RuntimeError('UFS checks require assertions')
inventory = '--inventory' in sys.argv[2:]
qcow = '--qcow2' in sys.argv[2:]
inodes = '--inodes' in sys.argv[2:]
if inodes and inventory:
    raise ValueError('choose one inventory format')
@contextmanager
def source():
    if qcow:
        reader=runpy.run_path(str(Path(__file__).with_name('qcow-read251.py')))
        with reader['open_disk'](sys.argv[1]) as disk:
            yield disk
    else:
        with open(sys.argv[1],'rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as disk:
            yield disk
prefix=os.environ.get('SST251_UFS_PREFIX','/export/home/lo251/')
if prefix not in ('/export/home/lo251/','/export/home/lo37/'):
    raise ValueError('Unexpected guest installation prefix')
def unpack(fmt,off):
    return struct.unpack('>'+fmt,disk[off:off+struct.calcsize('>'+fmt)])
def mounted(base,capacity):
    sb=base+8192
    assert unpack('I',sb+1372)==(0x11954,)
    mount=disk[sb+212:sb+724].split(b'\0',1)[0].decode().rstrip('/')
    iblk,_,cgoff,cgmask=unpack('4I',sb+16)
    bsize,fsize=unpack('2I',sb+48)
    ipg,fpg=unpack('2I',sb+184)
    assert (bsize,fsize)==(8192,1024) and ipg and fpg
    visited=set()
    def blocks(n,level):
        if not level:
            yield n
        elif n:
            for k in unpack('2048I',base+n*fsize):
                yield from blocks(k,level-1)
        else:
            for i in range(2048**level):yield 0
    def walk(ino,path):
        group,i=divmod(ino,ipg)
        addr=base+(group*fpg+cgoff*(group&~cgmask)+iblk)*fsize+i*128
        mode,=unpack('H',addr)
        if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):return
        if inodes and stat.S_ISREG(mode):
            if path.startswith((prefix,'/export/home/cde/lib/','/usr/')):
                if any(ch in path for ch in '\r\n\t'):
                    raise ValueError(path)
                print('u' if mount=='/usr' else 'p',ino,path,sep='\t')
            return
        if ino in visited:return
        visited.add(ino)
        size,=unpack('Q',addr+8)
        assert size<=capacity
        pos=0
        children=[]
        check=path.startswith(prefix+'libreoffice/program/') and Path(path).name in verify
        record=inventory and stat.S_ISREG(mode) and path.startswith(prefix)
        digest=hashlib.sha256() if record else None
        content=bytearray()
        for j,ptr in enumerate(unpack('15I',addr+40)):
            if pos>=size:break
            for block in blocks(ptr,max(0,j-11)):
                if pos>=size:break
                length=min(bsize,size-pos)
                if block:
                    off=base+block*fsize
                    assert off+length<=base+capacity
                    if stat.S_ISDIR(mode):
                        i=0
                        while i<length:
                            idx,rec,num=unpack('IHH',off+i)
                            assert 8<=rec<=length-i and num<=rec-8
                            name=disk[off+i+8:off+i+8+num]
                            if idx and name not in (b'.',b'..'):
                                children.append((idx,path+'/'+name.decode('utf8','replace')))
                            i+=rec
                    else:
                        if check:content.extend(disk[off:off+length])
                        if not inventory: print(off,(length+1023)//1024*1024,pos,path,sep='\t')
                if record:
                    digest.update(disk[off:off+length] if block else bytes(length))
                pos+=length
        assert pos==size
        if record:
            print(digest.hexdigest(),size,oct(mode&0o777),path[len(prefix):],sep='\t')
        if check:
            name=Path(path).name
            assert content==(stage/name).read_bytes(),name
            verify.remove(name)
        for child in children:walk(*child)
    walk(2,mount)
stage=None if inventory or inodes else Path(sys.argv[2])/'libreoffice/program'
verify=set() if inventory or inodes else {'libsofficeapp.so','libsclo.so','libconfigmgrlo.so','libvclplug_genlo.so','soffice.bin'}
with source() as disk:
    assert unpack('H',508)==(0xdabe,)
    heads,sectors=unpack('HH',436)
    for i in range(8):
        cylinder,count=unpack('II',444+8*i)
        if i==2 or not count:continue
        base=cylinder*heads*sectors*512
        if unpack('H',142+4*i)==(3,):
            if not inventory and not inodes: print(base,count*512,0,'[swap]',sep='\t')
        else:mounted(base,count*512)
assert not verify,verify
