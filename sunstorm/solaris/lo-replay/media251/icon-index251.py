"""Pack the existing Colibre ZIP's stored entry offsets and upstream alias rules."""
from pathlib import Path
import struct,sys,zipfile,zlib,hashlib
src=Path(sys.argv[1])
raw=src.read_bytes()
digest=hashlib.sha256(raw).hexdigest()
if len(sys.argv)>2:
    if Path('icon-index251.sha256').read_text().strip()!=digest:
        raise SystemExit('Colibre archive differs from index input')
    sys.exit()
z=zipfile.ZipFile(src)
records={}
for item in z.infolist():
    if item.filename=='links.txt':continue
    assert item.compress_type==0 and not item.flag_bits&1
    i=item.header_offset
    assert raw[i:i+4]==b'PK\x03\x04'
    off=i+30+sum(struct.unpack_from('<HH',raw,i+26))
    assert raw[off:off+item.file_size]==z.read(item)
    records[b'I'+item.filename.encode()]=struct.pack('>III',off,item.file_size,item.CRC)
def big(n):
    folder,slash,file=n.rpartition(b'/')
    if slash and file.startswith(b'lc_'):return folder+b'/32/'+file[3:]
for line in z.read('links.txt').splitlines():
    if line and not line.startswith(b'#'):
        a,b=line.split()
        records[b'L'+a]=b
        if big(a) and big(b): records[b'L'+big(a)]=big(b)
# Keep directory and format checks together. A missing locale or SVG
# request should never touch the distributed archive records.
groups={}
for k,v in sorted(records.items()):
    kind,path=k[:1],k[1:]
    directory,slash,leaf=path.rpartition(b'/')
    png=leaf.endswith(b'.png')
    stem=leaf[:-4] if png else leaf
    if not (0<len(stem)<256 and 0<len(v)<256):
        raise ValueError(k)
    groups.setdefault((kind,png,directory+slash),[]).append((stem,v))
buckets=[]
masks=[]
directories=bytearray()
descriptors=[]
for (kind,png,prefix),items in sorted(groups.items()):
    count=(len(items)+5)//6
    first=len(buckets)
    descriptors.append((kind[0],int(png),len(directories),len(prefix),first,count))
    directories.extend(prefix)
    buckets.extend(bytearray() for _ in range(count))
    masks.extend([0]*count)
    for stem,v in items:
        code=zlib.crc32(stem)
        slot=first+code%count
        masks[slot]|=1<<((code>>24)&7)
        buckets[slot]+=bytes([len(stem),len(v)])+stem+v
if max(len(buckets),len(directories),max(len(key[2]) for key in groups))>65535:
    raise ValueError('icon directory exceeds index limits')
offsets=[0]
for b in buckets: offsets.append(offsets[-1]+len(b))
data=b''.join(buckets)
with open('icon-index251.hxx','w') as f:
    png_only=all(item.filename=='links.txt' or item.filename.endswith('.png') for item in z.infolist())
    print('constexpr bool indexedPngOnly251 =',str(png_only).lower(),';',file=f)
    print('constexpr unsigned archiveSize251=',len(raw),';',file=f)
    print('struct IconGroup251 { unsigned char kind,png; unsigned short pos,len,first,count; };',file=f)
    print('constexpr IconGroup251 groups251[]={',file=f)
    for row in descriptors: print('{'+','.join(map(str,row))+'},',file=f)
    print('};',file=f)
    print('constexpr unsigned char dirs251[]={',','.join(map(str,directories)),'};',file=f)
    print('constexpr unsigned char masks251[]={',','.join(map(str,masks)),'};',file=f)
    print('constexpr unsigned offsets251[]={',','.join(map(str,offsets)),'};',file=f)
    print('constexpr unsigned char entries251[]={',file=f)
    for i in range(0,len(data),64):print(','.join(map(str,data[i:i+64]))+',',file=f)
    print('};',file=f)
Path('icon-index251.sha256').write_text(digest+'\n')
print(len(records),'icon and alias records, bytes',len(data),'largest bucket',max(map(len,buckets)))
