"""Index self-contained TypeDetection properties without replacing any XML values."""
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.parsers import expat
import re

oor = '{http://openoffice.org/2001/registry}'
name = oor+'name'
marker = 'sst-record251'


def index(raw):
    tree = ET.fromstring(raw)
    parser = expat.ParserCreate()
    starts, ends, stack = [], {}, []
    def begin(tag, attrs):
        stack.append(parser.CurrentByteIndex)
        starts.append(stack[-1])
    def end(tag):
        ends[stack.pop()] = parser.CurrentByteIndex
    parser.StartElementHandler = begin
    parser.EndElementHandler = end
    parser.Parse(raw, True)
    positions = dict(zip(tree.iter(), starts, strict=True))
    if any(marker in x.attrib for x in tree.iter()):
        raise ValueError('already indexed')
    edits = []
    for component in tree:
        kind = component.get(name)
        if (component.tag != oor+'component-data' or kind not in ('Filter', 'Types')
                or component.get(oor+'package') != 'org.openoffice.TypeDetection'):
            continue
        collection = 'Filters' if kind == 'Filter' else 'Types'
        for group in component:
            if group.tag != 'node' or group.get(name) != collection:
                raise ValueError('unexpected type detection set')
            for item in group:
                op = item.get(oor+'op', 'modify')
                if (item.tag != 'node' or not item.get(name) or not len(item)
                        or op not in ('replace', 'modify')
                        or set(item.attrib)-{name,oor+'op',oor+'mandatory',oor+'finalized'}
                        or any(x.tag != 'prop' for x in item)):
                    raise ValueError(('unexpected type detection record', item.attrib))
                start = positions[item]
                pos = raw.index(b'>', start)
                stop = ends[start]
                body = raw[start:stop+7]
                if (not body.startswith(b'<node ') or not body.endswith(b'</node>')
                        or b'<!' in body or b'<?' in body or b'xmlns' in body
                        or body.count(b'</node>') != 1 or not 0 < stop-pos-1 <= 65535):
                    raise ValueError('non-local XML in record')
                # The borrowed reader supplies exactly these namespace bindings.
                copy = ET.fromstring(b'<root xmlns:oor="http://openoffice.org/2001/registry">'
                                     + body + b'</root>')[0]
                copy.tail = item.tail
                if ET.tostring(copy) != ET.tostring(item):
                    raise ValueError('inherited record namespace changed')
                edits.append((pos, stop-pos-1, kind, item.get(name), op))
    result = bytearray()
    last = 0
    for pos, size, *_ in edits:
        result.extend(raw[last:pos])
        result.extend((' '+marker+'="'+str(size)+'"').encode())
        last = pos
    result.extend(raw[last:])
    if re.sub(rb' sst-record251="[0-9]+"', b'', result) != raw:
        raise ValueError('unexpected data outside record markers')
    return bytes(result), edits


def stage(root):
    changes = {}
    counts = {}
    for path in sorted(Path(root).rglob('*.xcd')):
        data, entries = index(path.read_bytes())
        if entries:
            changes[path] = data
            for _, _, kind, key, op in entries:
                counts[kind,key,op] = counts.get((kind,key,op),0)+1
    if not counts or any(v != 1 or (kind,key,'replace') not in counts
                         for (kind,key,op),v in counts.items()):
        raise ValueError('missing or conflicting type detection records')
    print(len(counts), 'indexed type detection records and updates')
    return changes
