"""Keep the verified transfer bridge in a private Solaris replay image."""
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile

old = b'libcurl.so.4'
new = b'lo_curl.so.4'
clients = ('libsofficeapp.so', 'libLanguageToollo.so', 'libuuilo.so')


def parse(path):
    b = path.read_bytes()
    if b[:6] != b'\x7fELF\x01\x02' or struct.unpack_from('>H', b, 18)[0] != 2:
        raise ValueError(path)
    start = struct.unpack_from('>I', b, 32)[0]
    stride, count = struct.unpack_from('>HH', b, 46)
    if stride != 40:
        raise ValueError(path)
    sections = list(struct.iter_unpack('>10I', b[start:start+count*stride]))
    symbols = set()
    offsets = []
    for section in sections:
        if section[1] not in (6, 11):
            continue
        strings = sections[section[6]]
        base, end = strings[4], strings[4]+strings[5]
        dynamic = section[1] == 6
        fmt = '>II' if dynamic else '>IIIBBH'
        for fields in struct.iter_unpack(fmt, b[section[4]:section[4]+section[5]]):
            if dynamic and fields[0] != 1:
                continue
            i = base + fields[1 if dynamic else 0]
            name = b[i:b.index(0, i, end)]
            if dynamic:
                if name in (old, new):
                    offsets.append((i, name))
            elif name.startswith(b'curl_'):
                # A local or hidden definition cannot satisfy another DSO.
                if fields[-1] and (fields[3] >> 4 not in (1, 2) or fields[4] & 3 not in (0, 3)):
                    continue
                symbols.add((name, bool(fields[-1])))
    return offsets, symbols


def replace(path, data):
    # A staged path may be a symlink or hard link into the reference tree.
    # Publish a new inode only in this stage.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        dest = Path(tmp)/path.name
        dest.write_bytes(data)
        shutil.copymode(path, dest)
        os.replace(dest, path)


def transfer_clients(root):
    if (root/'libsstsign.so').is_file():
        return ('libsstsign.so', *clients[1:])
    return clients


def stage(root, bridge):
    clients = transfer_clients(root)
    exports = {name for name, defined in parse(bridge)[1] if defined}
    plans = []
    for filename in clients:
        path = root/filename
        needed, symbols = parse(path)
        if len(needed) != 1 or any(defined or sym not in exports for sym, defined in symbols):
            raise ValueError((filename, needed, symbols))
        offset, name = needed[0]
        if name == old:
            plans.append((path, offset))
        print(filename, len(symbols), 'curl references')
    target = root/new.decode()
    if not target.exists() or not target.samefile(bridge):
        if target.exists():
            replace(target, bridge.read_bytes())
        else:
            if target.is_symlink():
                raise ValueError(target)
            shutil.copy2(bridge, target)
    for path, offset in plans:
        data = path.read_bytes()
        if data[offset:offset+len(old)] != old or len(old) != len(new):
            raise ValueError(path)
        replace(path, data[:offset]+new+data[offset+len(old):])
    for filename in clients:
        if [name for _, name in parse(root/filename)[0]] != [new]:
            raise ValueError(filename)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    stage(root, Path(sys.argv[2]) if len(sys.argv) > 2 else Path(new.decode()))
