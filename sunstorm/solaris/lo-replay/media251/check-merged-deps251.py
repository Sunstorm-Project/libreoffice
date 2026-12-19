"""Compare two assembled SPARC program directories before and after coalescing."""
from collections import deque
from pathlib import Path
import runpy
import struct
import sys

ops = runpy.run_path(str(Path(__file__).with_name('merged-deps251.py')))
require, dynamic = ops['require'], ops['dynamic']


def inventory(root):
    graph = {}
    stubs = set()
    for path in root.iterdir():
        if '.so' not in path.name or not path.is_file():
            continue
        image = ops['Image'](path)
        if ops['forwarder'](path, image):
            stubs.add(path.name)
        _, tags, string, _ = dynamic(path.read_bytes())
        graph[path.name] = [string(v) for t, v in tags if t == 1]
    return graph, stubs


def order(graph, roots):
    queue = deque(roots)
    seen = {}
    while queue:
        name = queue.popleft()
        if name not in seen:
            seen[name] = None
            queue.extend(graph.get(name, []))
    return list(seen)


def compare(old, new):
    before, stubs = inventory(old)
    after, remaining = inventory(new)
    require(stubs == remaining and before.keys() == after.keys(), 'Program inventory changed')
    for name in before:
        a, b = (old/name).read_bytes(), (new/name).read_bytes()
        aliases = set(before[name]) & stubs
        if len(aliases) < 2:
            require(a == b, name)
        else:
            pos, tags, _, _ = dynamic(a)
            end = pos + 8*len(tags)
            require(len(a) == len(b) and a[:pos] == b[:pos] and a[end:] == b[end:], name)
            _, result, _, _ = dynamic(b)
            require([x for x in tags if x[0] > 1] == [x for x in result if x[0] > 1], name)
            require(len(set(after[name]) & stubs) == 1 and set(after[name]) <= set(before[name]), name)
        left, right = order(before, [name]), order(after, [name])
        require([n for n in left if n not in stubs] == [n for n in right if n not in stubs], name)
    for app in ('libswlo.so', 'libsclo.so', 'libsdlo.so'):
        roots = [ops['core'], 'libvclplug_genlo.so', app]
        left, right = (set(order(g, roots)) for g in (before, after))
        require(right <= left and (left-right) <= stubs and left != right, app)
        print(app, len(left & stubs), 'to', len(right & stubs), 'reachable forwarders')

    data = bytearray((old/'libswlo.so').read_bytes())
    pos, tags, _, _ = dynamic(data)
    aliases = set(before['libswlo.so']) & stubs
    for tag in (0x6ffffdfd, 0x6ffffeff):
        damaged = bytearray(data)
        struct.pack_into('>I', damaged, pos+8*next(i for i,v in enumerate(tags) if v[0] == 12), tag)
        try:
            ops['compact'](bytes(damaged), aliases, 'libcomphelper.so')
        except ValueError as error:
            require(str(error) == 'Unknown dynamic tag', error)
        else:
            raise ValueError('Accepted unknown tag')


if __name__ == '__main__':
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
