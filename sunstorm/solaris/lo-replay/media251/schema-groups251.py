# SPDX-License-Identifier: MPL-2.0
"""Index whole schema groups in final packaged XML. Preserve the original group boundaries."""
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.parsers import expat
import re

oor = '{http://openoffice.org/2001/registry}'
name = oor + 'name'
marker = 'sst-schema251'
types = {'xs:'+s for s in ('string', 'boolean', 'short', 'int', 'long', 'double')}
types.update(('oor:string-list', 'oor:int-list'))
attributes = {'group': {name, oor+'extensible', oor+'nillable'},
              'prop': {name, oor+'type', oor+'nillable', oor+'localized'},
              'value': set(), 'it': set()}
children = {'group': {'group', 'prop'}, 'prop': {'value'}, 'value': {'it'}, 'it': set()}


def eligible(group):
    if len(group.findall('.//prop')) < 4:
        return False
    for x in group.iter():
        if (x.tag not in attributes or set(x.attrib) - attributes[x.tag]
                or any(c.tag not in children[x.tag] for c in x)):
            return False
        if x.tag in ('prop','group') and not x.get(name):
            return False
        if x.tag == 'prop' and (x.get(oor+'type') not in types or len(x) > 1):
            return False
        if x.tag == 'group' and len({c.get(name) for c in x}) != len(x):
            raise ValueError('duplicate schema member')
    return True


def index(raw, branches=False, scalars=False, members=False):
    if members and not scalars:
        raise ValueError('member runs require scalar support')
    if scalars:
        import runpy
        packed = runpy.run_path(str(Path(__file__).with_name('schema-scalars251.py')))
        if not branches or packed['marker'] in raw or packed['members_marker'] in raw:
            raise ValueError('scalar runs require plain nested schema input')
    key = 'sst-branch251' if branches else marker
    if marker.encode() in raw or b'sst-branch251' in raw:
        raise ValueError('schema already indexed')
    root = ET.fromstring(raw)
    if root.tag != oor+'data':
        raise ValueError('unexpected schema container')
    starts, ends, stack = [], {}, []
    parser = expat.ParserCreate()
    def start(tag, attrs):
        stack.append(parser.CurrentByteIndex)
        starts.append(stack[-1])
    def finish(tag):
        ends[stack.pop()] = parser.CurrentByteIndex
    parser.StartElementHandler = start
    parser.EndElementHandler = finish
    parser.Parse(raw, True)
    positions = dict(zip(root.iter(), starts, strict=True))
    head = raw[starts[0]:raw.index(b'>', starts[0])]
    if (b'xmlns:oor="http://openoffice.org/2001/registry"' not in head
            or b'xmlns:xs="http://www.w3.org/2001/XMLSchema"' not in head):
        raise ValueError('review namespace bindings for schema records')
    edits = []
    for schema in root.findall(oor+'component-schema'):
        if b'xmlns' in raw[positions[schema]:ends[positions[schema]]]:
            raise ValueError('review schema namespace override')
        groups = schema.findall('component/group')
        if branches:
            # Only walk real groups. Reject paths through a set, node-ref or
            # arbitrary extension. Process children first so the length of a
            # parent includes every inserted marker in its own body.
            def visit(element):
                for child in element.findall('group'):
                    yield from visit(child)
                    yield child
            groups = [group for child in schema if child.tag in ('component','templates')
                      for group in visit(child)]
        indexed = {g for g in groups if eligible(g)}
        # The reader decodes scalar runs within the enclosing replay,
        # including small child groups without their own branch marker.
        # Never emit a run in a group parsed directly from the main file.
        def pack(group):
            edits.extend(packed['runs'](raw, group, positions))
            if not members:
                return
            combined = list(packed['runs'](raw, group, positions, grouped=True))
            edits.extend(combined)
            for child in group.findall('group'):
                if child not in indexed and not any(
                        start <= positions[child] < end for start, end, _ in combined):
                    pack(child)

        for group in groups:
            if group not in indexed:
                continue
            start = positions[group]
            pos = raw.index(b'>', start)
            stop = ends[start]
            if scalars:
                pack(group)
            size = stop-pos-1 + sum(len(data)-(end-where) for where,end,data in edits
                                      if pos < where < stop)
            segment = raw[start:stop+8]
            if (not segment.startswith(b'<group ') or not segment.endswith(b'</group>')
                    or b'<!' in segment or b'<?' in segment
                    or re.search(rb'<group [^>]+/>', segment)
                    or not 0 < size <= 65535 or pos-start >= 65535):
                raise ValueError(('unexpected schema fragment', group.get(name)))
            edits.append((pos, pos, (' '+key+'="'+str(size)+'"').encode()))
    chunks = []
    offset = 0
    for pos, end, data in sorted(edits):
        if offset > pos:
            raise ValueError('overlapping schema edits')
        chunks.extend((raw[offset:pos], data))
        offset = end
    return b''.join(chunks+[raw[offset:]])


def stage(root, branches=False, scalars=False, members=False):
    result = {}
    for path in [root/'main.xcd', *sorted(root.glob('*.tree251'))]:
        raw = path.read_bytes()
        updated = index(raw, branches, scalars, members)
        if updated != raw:
            result[path] = updated
    if root/'main.xcd' not in result:
        raise ValueError('no shared schema groups')
    return result
