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
# The three command sizes share spellings, but a size can have an image,
# a link, or neither. Keep the payloads in separate runs so a lookup only
# reads descriptors for the requested size. Directory ordering stays exact.
sizes=(b'cmd/sc_', b'cmd/lc_', b'cmd/32/')
families={}
for key,items in sorted(groups.items()):
    kind,png,prefix=key
    family=(kind,png,sizes if prefix in sizes else (prefix,))
    families.setdefault(family, {})[key]=items

masks=[]
directories=bytearray()
descriptors={}
targets={}
aliases=bytearray()
names=bytearray()
offsets=[0]
payloads=[]
data=bytearray()
for (kind,png,prefixes),variants in families.items():
    rows={}
    for key,items in variants.items():
        for stem,v in items:
            rows.setdefault(stem,{})[key]=v
    count=(len(rows)+5)//6
    first=len(offsets)-1
    buckets=[[] for _ in range(count)]
    for stem,row in sorted(rows.items()):
        code=zlib.crc32(stem)
        buckets[code%count].append((stem,row,1<<((code>>24)&7)))
    # Each shared spelling has an explicit membership mask. Single-size
    # families need no mask and retain their original length range.
    for bucket in buckets:
        for stem,row,_ in bucket:
            if len(prefixes)>1:
                names.append(sum(1<<prefixes.index(k[2]) for k in row))
            names.append(len(stem))
            names.extend(stem)
        offsets.append(len(names))
    for key in variants:
        prefix=key[2]
        bit=1<<prefixes.index(prefix) if len(prefixes)>1 else 0
        descriptors[key]=(kind[0],int(png),len(directories),len(prefix),
                          first,count,len(payloads),bit)
        directories.extend(prefix)
        for bucket in buckets:
            payloads.append(len(data))
            mask=0
            for _,row,signature in bucket:
                if key not in row:
                    continue
                mask|=signature
                v=row[key]
                if kind==b'L':
                    # Keep the target's size, even for cross-size links.
                    # Alias targets need not have a corresponding image.
                    tag=0
                    if v.endswith(b'.png'):
                        for i,pre in enumerate(sizes,1):
                            if v.startswith(pre):
                                tag=i
                                v=v[len(pre):-4]
                                break
                    if v not in targets:
                        targets[v]=len(aliases)
                        aliases.extend(bytes([len(v)])+v)
                    if targets[v]>=1<<14:
                        raise ValueError('review packed icon alias offsets')
                    v=struct.pack('>H',(tag<<14)|targets[v])
                data.extend(v)
            masks.append(mask)
if max(len(aliases),len(payloads),len(offsets)-1,len(data),len(directories),
       max(len(key[2]) for key in groups))>65535:
    raise ValueError('icon directory exceeds index limits')
# createPath inserts the language immediately before the filename.
# Include aliases even when their image lives in a different directory.
locale_bits=bytearray(32)
for key in records:
    component=key[1:].rpartition(b'/')[0].rpartition(b'/')[2]
    if component and component.isascii():
        code=0
        for c in component:
            code=(code*31+c)&255
        locale_bits[code//8]|=1<<(code%8)
with open('icon-index251.hxx','w') as f:
    png_only=all(item.filename=='links.txt' or item.filename.endswith('.png') for item in z.infolist())
    svg_links=any(key.startswith(b'L') and key.endswith(b'.svg') for key in records)
    print('constexpr bool indexedSvgLinks251 =',str(svg_links).lower(),';',file=f)
    print('constexpr bool indexedPngOnly251 =',str(png_only).lower(),';',file=f)
    print('constexpr unsigned archiveSize251=',len(raw),';',file=f)
    print('struct IconGroup251 { unsigned char kind,png; unsigned short pos,len,first,count,payload,bit; };',file=f)
    print('constexpr IconGroup251 groups251[]={',file=f)
    for _,row in sorted(descriptors.items()): print('{'+','.join(map(str,row))+'},',file=f)
    print('};',file=f)
    print('constexpr unsigned char dirs251[]={',','.join(map(str,directories)),'};',file=f)
    print('constexpr unsigned char masks251[]={',','.join(map(str,masks)),'};',file=f)
    print('constexpr unsigned char localeBits251[]={',','.join(map(str,locale_bits)),'};',file=f)
    width='unsigned short' if len(names)<=65535 else 'unsigned'
    print('constexpr',width,'offsets251[]={',','.join(map(str,offsets)),'};',file=f)
    print('constexpr unsigned short payloads251[]={',','.join(map(str,payloads)),'};',file=f)
    for name,values in [('names251',names),('entries251',data),('aliases251',aliases)]:
        print('constexpr unsigned char '+name+'[]={',file=f)
        for i in range(0,len(values),64):
            print(','.join(map(str,values[i:i+64]))+',',file=f)
        print('};',file=f)
Path('icon-index251.sha256').write_text(digest+'\n')
print(len(records),'icon and alias records, stem bytes',len(names),'descriptor bytes',len(data),
      'table bytes',len(names)+len(data)+len(aliases)+len(directories)+14*len(groups)
      +(2 if len(names)<=65535 else 4)*len(offsets)+3*len(payloads)+len(locale_bits))
