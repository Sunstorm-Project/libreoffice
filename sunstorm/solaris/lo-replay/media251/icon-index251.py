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
    key=b'I'+item.filename.encode()
    if key in records or off>=1<<24 or item.file_size>=1<<16:
        raise ValueError(('review compact Colibre record',item.filename))
    records[key]=off.to_bytes(3,'big')+struct.pack('>HI',item.file_size,item.CRC)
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
    prefix=directory+slash
    # Split small and large commands. Keep localized directories exact.
    if prefix==b'cmd/' and len(stem)>3 and stem.startswith((b'sc_',b'lc_')):
        prefix+=stem[:3]
        stem=stem[3:]
    groups.setdefault((kind,png,prefix),[]).append((stem,v))
buckets=[]
masks=[]
directories=bytearray()
descriptors=[]
targets={}
aliases=bytearray()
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
        if kind==b'L':
            if v not in targets:
                targets[v]=len(aliases)
                aliases.extend(bytes([len(v)])+v)
            v=struct.pack('>H',targets[v])
        buckets[slot]+=bytes([len(stem)])+stem+v
if max(len(aliases),len(buckets),len(directories),max(len(key[2]) for key in groups))>65535:
    raise ValueError('icon directory exceeds index limits')
offsets=[0]
for b in buckets: offsets.append(offsets[-1]+len(b))
data=b''.join(buckets)
with open('icon-index251.hxx','w') as f:
    png_only=all(item.filename=='links.txt' or item.filename.endswith('.png') for item in z.infolist())
    svg_links=any(key.startswith(b'L') and key.endswith(b'.svg') for key in records)
    print('constexpr bool indexedSvgLinks251 =',str(svg_links).lower(),';',file=f)
    print('constexpr bool indexedPngOnly251 =',str(png_only).lower(),';',file=f)
    print('constexpr unsigned archiveSize251=',len(raw),';',file=f)
    print('struct IconGroup251 { unsigned char kind,png; unsigned short pos,len,first,count; };',file=f)
    print('constexpr IconGroup251 groups251[]={',file=f)
    for row in descriptors: print('{'+','.join(map(str,row))+'},',file=f)
    print('};',file=f)
    print('constexpr unsigned char dirs251[]={',','.join(map(str,directories)),'};',file=f)
    print('constexpr unsigned char masks251[]={',','.join(map(str,masks)),'};',file=f)
    print('constexpr unsigned offsets251[]={',','.join(map(str,offsets)),'};',file=f)
    for name,values in [('entries251',data),('aliases251',aliases)]:
        print('constexpr unsigned char '+name+'[]={',file=f)
        for i in range(0,len(values),64):
            print(','.join(map(str,values[i:i+64]))+',',file=f)
        print('};',file=f)
Path('icon-index251.sha256').write_text(digest+'\n')
print(len(records),'icon and alias records, bytes including targets',len(data)+len(aliases),'largest bucket',max(map(len,buckets)))
