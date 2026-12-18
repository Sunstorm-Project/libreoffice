"""Collapse identical TypeDetection defaults in a fixed, assembled registry."""
from collections import Counter
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

oor = '{http://openoffice.org/2001/registry}'
package = 'org.openoffice.TypeDetection'
kinds = {'Filter': 'Filters', 'Types': 'Types'}

def defaults(root):
    values, counts = {}, Counter()
    for p in sorted(root.glob('*.xcd')):
        for branch in ET.parse(p).getroot():
            kind = branch.get(oor+'name')
            if (branch.tag != oor+'component-data' or branch.get(oor+'package') != package
                    or kind not in kinds or not len(branch)):
                continue
            if len(branch) != 1 or branch[0].attrib != {oor+'name': kinds[kind]}:
                raise ValueError(f'Unexpected format group in {p}')
            for item in branch[0]:
                key = (kind, item.attrib[oor+'name'])
                if item.tag != 'node' or item.get(oor+'op') != 'replace':
                    raise ValueError(f'Layered format update {key}')
                value = ET.tostring(item)
                if values.setdefault(key, value) != value:
                    raise ValueError(f'Conflicting defaults for {key}')
                counts[key] += 1
    return values, counts

def compact(root):
    original, counts = defaults(root)
    remaining = counts.copy()
    updates = {}
    # Keep the first complete definition in package order. Only byte-identical
    # replacements inside these two components are candidates for removal.
    seen = {}
    for p in sorted(root.glob('*.xcd')):
        raw = p.read_bytes()
        def branch(m):
            head = m[0].split(b'>',1)[0]
            if b'oor:package="org.openoffice.TypeDetection"' not in head:
                return m[0]
            kind = next((k for k in kinds if b'oor:name="'+k.encode()+b'"' in head), None)
            if not kind:
                return m[0]
            def item(match):
                part = match[0]
                name = ET.fromstring(b'<r xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'+part+b'</r>')[0].attrib[oor+'name']
                key = (kind, name)
                if key not in seen:
                    seen[key] = part
                    return part
                if seen[key] != part:
                    raise ValueError(f'Nonidentical encoding for {key}')
                remaining[key] -= 1
                return b''
            return re.sub(rb'<node oor:name="[^"]+" oor:op="replace"[^>]*>.*?</node>',item,m[0],flags=re.S)
        out = re.sub(rb'<oor:component-data\b[^>]*?(?:/>|>.*?</oor:component-data>)',branch,raw,flags=re.S)
        if out != raw:
            ET.fromstring(out)
            updates[p] = out
    if not original or set(remaining.values()) != {1}:
        raise ValueError('Unexpected format encoding')
    saved = sum(p.stat().st_size-len(out) for p,out in updates.items())
    for p,out in updates.items():
        p.write_bytes(out)
    if defaults(root) != (original, remaining):
        raise ValueError('Format registry mismatch')
    print(len(original),'unique defaults,',sum(counts.values())-len(original),'duplicates,',saved,'bytes removed')

if __name__ == '__main__':
    compact(Path(sys.argv[1]))
