"""Pack UNOIDL module directories in private media. Keep entity offsets stable."""
import struct


def require(ok, message):
    if not ok:
        raise ValueError(message)


def directories(data):
    require(data[:8] == b'UNOIDL\xff\0' and len(data) >= 16, 'UNOIDL header')
    tables = {}
    seen = set()

    def visit(path, offset, count):
        require(len(path) < 64 and offset not in seen and 16 <= offset
                and offset + 8 * count <= len(data), 'invalid module directory')
        seen.add(offset)
        entries = []
        tables[path] = offset, entries
        for i in range(count):
            start, target = struct.unpack_from('<II', data, offset + 8*i)
            require(16 <= start < len(data) and 16 <= target < len(data), 'entry bounds')
            name = data[start:data.index(0, start)]
            require(name and name.isascii() and (not entries or entries[-1][0] < name),
                    'directory order')
            if data[target] == 0:
                require(target + 5 <= len(data), 'module header')
                visit(path + (name,), target + 5, struct.unpack_from('<I', data, target+1)[0])
            entries.append((name, start, target))

    visit((), *struct.unpack_from('<II', data, 8))
    return tables


def identity(tables):
    return {path: [(name, None if path+(name,) in tables else target)
                   for name, _, target in entries]
            for path, (_, entries) in tables.items()}


def pack(data):
    tables = directories(data)
    result = bytearray(data)
    result.extend(bytes(-len(result) % 4096))
    offsets = {}
    # The root and common namespace chain share the first block. Keep
    # small subtrees together, skipping to a new block only when needed.
    for path in sorted(tables):
        entries = tables[path][1]
        size = 5 + sum(9 + len(name) for name, _, _ in entries)
        left = -len(result) % 4096
        if left and left < min(4096, size):
            result.extend(bytes(left))
        offsets[path] = len(result)
        result.extend(struct.pack('<BI', 0, len(entries)))
        result.extend(bytes(8 * len(entries)))
        for name, _, _ in entries:
            result.extend(name + b'\0')
    require(len(result) < 2**31, 'signed UNOIDL offset')
    for path, (_, entries) in tables.items():
        pos = offsets[path] + 5
        start = pos + 8 * len(entries)
        for name, _, target in entries:
            struct.pack_into('<II', result, pos, start, offsets.get(path+(name,), target))
            pos += 8
            start += len(name)+1
    struct.pack_into('<I', result, 8, offsets[()] + 5)
    out = bytes(result)
    require(out[:8] == data[:8] and out[12:len(data)] == data[12:], 'payload changed')
    require(identity(directories(out)) == identity(tables), 'entity map changed')
    return out
