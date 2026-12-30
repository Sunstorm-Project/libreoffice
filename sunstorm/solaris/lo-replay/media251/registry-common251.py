# SPDX-License-Identifier: MPL-2.0
"""Share common registry spellings in the existing 8 KiB lookup directory."""
from collections import Counter, deque
import json
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET

words = runpy.run_path(str(Path(__file__).with_name('registry-words251.py')))
size = 2048
limit = 3


def literals(header):
    return [json.loads(s) for s in re.findall(r' w[0-9]+\{u(".*")\};$',header,re.M)]


def prior(header):
    keys = literals(header)
    if len(keys)!=981 or words['emit'](keys)!=header:
        raise ValueError('review previous registry literals')
    return keys


def common_names(main):
    # Only the common registry, never user state, localized values, or
    # bodies that the parser skips until a feature is requested.
    oor = words['oor']
    def visit(node):
        if node.tag in (oor+'component-schema',oor+'component-data'):
            yield node.attrib[oor+'package']+'.'+node.attrib[oor+'name'], False
        elif node.tag in ('group','set','node','prop','node-ref'):
            name = node.get(oor+'name')
            if name and name.isascii() and name.isprintable() and len(name)<=128:
                yield name, True
        if any(a in node.attrib for a in ('sst-branch251','sst-sets251','sst-default251','sst-members251',
                                          'sst-fields251','sst-scalars251','sst-factory251')):
            return
        for child in node:
            yield from visit(child)
    yield from visit(ET.parse(main).getroot())


def layout(keys,main):
    # Retain the original insertion order for hash placement. Component
    # identities are already in the schema table and are never added here.
    chosen = dict.fromkeys(keys)
    usage = Counter()
    for name,add in common_names(main):
        if add:
            chosen[name] = None
        usage[name] += 1
    if len(chosen)<=len(keys) or sum((13+2*len(s))&~3 for s in chosen)>65536:
        raise ValueError('review common registry text budget')
    # Keep frequently referenced literals together. Equal frequencies
    # follow the XML walk. Names outside it stay in their previous order.
    original = list(chosen)
    hot = [name for name in usage if name in chosen]
    hot.sort(key=usage.get,reverse=True)
    ordered = hot + [name for name in original if name not in usage]
    position = {name:i for i,name in enumerate(ordered)}
    slots = [None if i is None else position[original[i]] for i in arrange(original)]
    return ordered, slots


def positions(key):
    h = words['hash_code'](key)
    start = h ^ (h >> 16)
    step = (h >> 11) | 1
    return [(start+i*step) & (size-1) for i in range(limit)]


def arrange(keys):
    # Prefer a free first choice. Move a resident only when all choices
    # are full, using the shortest chain leading to an empty slot.
    choices = [positions(k) for k in keys]
    slots = [None]*size
    for i,row in enumerate(choices):
        todo = deque(row)
        parent = dict.fromkeys(row)
        while todo:
            pos = todo.popleft()
            old = slots[pos]
            if old is None:
                break
            for other in choices[old]:
                if other not in parent:
                    parent[other] = pos
                    todo.append(other)
        else:
            raise ValueError(('registry placement exhausted',keys[i]))
        while parent[pos] is not None:
            slots[pos] = slots[parent[pos]]
            pos = parent[pos]
        slots[pos] = i
    for i,row in enumerate(choices):
        for pos in row:
            if slots[pos] is None:
                raise ValueError(('unreachable registry word',keys[i]))
            if slots[pos]==i:
                break
        else:
            raise ValueError(('lost registry word',keys[i]))
    return slots


def bounded(parser):
    for old,new in [('    while (index[slot].tag) {',
                     '    for (unsigned left = %d; left && index[slot].tag; --left) {' % limit),
                    ('        slot = (slot + 1) & mask;',
                     '        slot = (slot + ((hash >> 11) | 1u)) & mask;')]:
        if parser.count(old)!=1:
            raise ValueError('review registry probe')
        parser = parser.replace(old,new)
    return parser


def apply(root,main):
    header = root/'registry-words251.hxx'
    parser = root/'valueparser.cxx'
    keys, slots = layout(prior(header.read_text()),main)
    table = words['emit'](keys,slots)
    code = bounded(parser.read_text())
    header.write_text(table)
    parser.write_text(code)
    print(len(keys),'literal registry keys in',size,'slots')


if __name__=='__main__':
    apply(*map(Path,sys.argv[1:]))
