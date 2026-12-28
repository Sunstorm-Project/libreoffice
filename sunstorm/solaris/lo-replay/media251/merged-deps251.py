"""Coalesce DT_NEEDED edges to verified empty SPARC merged-library forwarders."""
from pathlib import Path
import runpy
import struct

audit = runpy.run_path(str(Path(__file__).with_name('check-program251.py')))
Image, require = audit['Image'], audit['require']
core = 'libsofficeapp.so'
anchors = ('libcomphelper.so', 'libutllo.so', 'libvcllo.so')
markers = {'_DYNAMIC', '_GLOBAL_OFFSET_TABLE_', '_PROCEDURE_LINKAGE_TABLE_',
           '_end', '_etext', '_edata'}


def dynamic(data):
    offset, = struct.unpack_from('>I', data, 28)
    width, count = struct.unpack_from('>HH', data, 42)
    require(width == 32, 'Unexpected program headers')
    headers = list(struct.iter_unpack('>8I', data[offset:offset+width*count]))
    segment, = [h for h in headers if h[0] == 2]
    start, size = segment[1], segment[4]
    tags = list(struct.iter_unpack('>II', data[start:start+size]))
    require(tags[-1] == (0, 0) and all(t == (0, 0) for t in tags[tags.index((0, 0)):]),
            'Invalid dynamic terminator')

    def at(address, length):
        for typ, pos, va, _, span, *_ in headers:
            if typ == 1 and va <= address and address + length <= va + span:
                return pos + address - va
        raise ValueError('Unmapped dynamic data')

    require(start == at(segment[2], size), 'Ambiguous dynamic segment')
    fields = dict(tags)
    base = at(fields[5], fields[10])

    def string(index):
        return data[base+index:data.index(0, base+index, base+fields[10])].decode('ascii')

    return start, tags, string, at


def forwarder(path, image):
    if image.needed != {core} or image.defs != markers or image.refs or image.weak_refs:
        return False
    data = path.read_bytes()
    _, tags, string, _ = dynamic(data)
    # Only the exact no-code linker shape emitted by merge251.py. No
    # constructors, destructors, relocations, filters or version requirements.
    require([t for t, _ in tags if t] == [1, 14, 4, 5, 6, 10, 11, 7, 8, 9]
            and dict(tags)[8] == 0 and string(dict(tags)[14]) == path.name, path)
    return True


def compact(data, aliases, keep):
    start, tags, string, at = dynamic(data)
    fields = dict(tags)
    # Position-dependent flags and Solaris direct bindings would make moving
    # entries unsafe. Accept only the known GNU SPARC client tag set.
    allowed = set(range(15)) | {20, 23, 0x6ffffffe, 0x6fffffff, 0x6ffffff0, 0x6ffffff9}
    require(fields.keys() <= allowed, 'Unknown dynamic tag')
    if 0x6fffffff in fields:
        address = fields[0x6ffffffe]
        for _ in range(fields[0x6fffffff]):
            _, _, file, _, step = struct.unpack_from('>HHIII', data, at(address, 16))
            require(string(file) not in aliases, 'Versioned forwarder')
            address += step
    matches = [(t, v) for t, v in tags if t == 1 and string(v) in aliases]
    require(len(matches) == len(aliases), 'Duplicate or missing dependency')
    if keep is None:
        result = [tag for tag in tags if tag not in matches]
    else:
        anchor, = [tag for tag in matches if string(tag[1]) == keep]
        # Preserve the first path to the core and the order of all other DSOs.
        result = [anchor if tag == matches[0] else tag for tag in tags
              if tag == matches[0] or tag not in matches]
    result.extend([(0, 0)] * (len(tags) - len(result)))
    out = bytearray(data)
    for i, tag in enumerate(result):
        struct.pack_into('>II', out, start+8*i, *tag)
    return bytes(out)


def stage(program):
    paths = {p.name: p for p in program.iterdir() if '.so' in p.name and p.is_file()}
    images = {n: Image(p) for n, p in paths.items()}
    stubs = {n for n, image in images.items() if forwarder(paths[n], image)}
    require(set(anchors) <= stubs, 'Unexpected merged library set')
    changed = {}
    for name, before in images.items():
        aliases = before.needed & stubs
        if len(aliases) < 2:
            continue
        keep = next((n for n in anchors if n in aliases), None)
        require(keep, ('No validated common dependency', name))
        path = paths[name]
        require(not path.is_symlink() and path.stat().st_nlink == 1, path)
        data = compact(path.read_bytes(), aliases, keep)
        path.write_bytes(data)
        after = Image(path)
        require(after.needed == (before.needed - aliases) | {keep}
                and (before.defs, before.refs) == (after.defs, after.refs), name)
        changed[name] = len(aliases)-1
    print(len(changed), 'clients,', sum(changed.values()), 'redundant dependencies removed')
    return changed
