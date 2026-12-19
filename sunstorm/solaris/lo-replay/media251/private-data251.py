"""Inventory C++ symbols exclusive to one staged Solaris ELF image."""
from pathlib import Path
from collections import Counter
import sys,struct,re
def dynamic_tables(f, header):
    # A staged library can have no section headers. Resolve dynamic addresses
    # through the file-backed parts of PT_LOAD, including nonzero VA deltas.
    start, = struct.unpack_from('>I', header, 28)
    size, count = struct.unpack_from('>HH', header, 42)
    if size != 32 or not count:
        raise ValueError(('missing program headers', f.name))
    f.seek(start)
    segments = list(struct.iter_unpack('>8I', f.read(size*count)))
    dynamic, = [row for row in segments if row[0] == 2]
    f.seek(dynamic[1])
    tags = {}
    for tag, value in struct.iter_unpack('>II', f.read(dynamic[4])):
        if tag == 0:
            break
        tags[tag] = value
    if tags[11] != 16:
        raise ValueError(('unexpected DT_SYMENT', f.name))

    def load(address, length):
        pos, = [off + address - va for kind,off,va,_,n,*rest in segments
                if kind == 1 and va <= address and address+length <= va+n]
        f.seek(pos)
        data = f.read(length)
        if len(data) != length:
            raise ValueError(('truncated table', f.name))
        return data

    _, count = struct.unpack('>II', load(tags[4], 8))
    return load(tags[5], tags[10]), load(tags[6], count*16)


def symbols(path):
    with path.open('rb') as f:
        h = f.read(52)
        if h[:6] != b'\x7fELF\x01\x02':
            return
        pos, = struct.unpack_from('>I', h, 32)
        count, = struct.unpack_from('>H', h, 48)
        if not pos or not count:
            strings, table = dynamic_tables(f, h)
        else:
            f.seek(pos)
            sections = [struct.unpack('>10I', f.read(40)) for _ in range(count)]
            dyn = [s for s in sections if s[1] == 11]
            if not dyn:
                return
            section, = dyn
            names = sections[section[6]]
            f.seek(names[4])
            strings = f.read(names[5])
            f.seek(section[4])
            table = f.read(section[5])
        for i,_,_,info,vis,idx in struct.iter_unpack('>IIIBBH', table):
            if strings[i:i+2] == b'_Z':
                yield strings[i:strings.index(b'\0',i)].decode(), info, vis, idx


if __name__=='__main__':
    root=Path(sys.argv[1])
    main=root/'libreoffice/program/libsofficeapp.so'
    keep=set()
    for f in root.rglob('*'):
        if f.is_file() and f!=main:
            keep.update(n for n,*_ in symbols(f))
    names={n for n,info,vis,idx in symbols(main) if idx and not vis and info in (17,33,34) and n not in keep and re.fullmatch('_Z[A-Za-z0-9_]+',n)}
    print(len(keep),len(names),sum(len(n)+1 for n in names),Counter(n[:4] for n in names).most_common(12))
    # Retain whole RTTI/vtable families shared with other packaged modules.
    prefix=('_ZTS','_ZTI','_ZTV','_ZTT')
    external={n[4:] for n in keep if n.startswith(prefix)}
    local=sorted(n for n in names if n.startswith(prefix) and n[4:] not in external)
    assert local
    print(len(local),'private type symbols',sum(len(n)+1 for n in local),'name bytes')
    Path(sys.argv[2] if len(sys.argv)>2 else 'private-data251.list').write_text('\n'.join(local)+'\n')
