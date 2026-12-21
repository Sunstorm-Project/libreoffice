# SPDX-License-Identifier: MPL-2.0
"""Verify the packaged registry against every unindexed group and emit native cases."""
from pathlib import Path
from xml.etree import ElementTree as ET
from tempfile import TemporaryDirectory
import re
import runpy
import sys

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'schema-groups251.py'))
fields = runpy.run_path(str(here/'filter-fields251.py'))
marker = re.compile(rb' sst-branch251="([1-9][0-9]{0,4})">')
oor = api['oor']
name = oor+'name'
prefix = b'<root xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema">'


def members(original):
    def walk(node, path, indexed):
        for child in node.findall('group'):
            key = path + (child.get(name),)
            use = api['eligible'](child)
            if use:
                yield child, key, indexed
            yield from walk(child, key, indexed or use)
    for component in ET.fromstring(original).findall(oor+'component-schema'):
        key = component.get(oor+'package') + '.' + component.get(name)
        for section in component:
            if section.tag in ('component', 'templates'):
                yield from walk(section, (section.tag, key), False)


def check(old, data):
    if marker.sub(b'>', data) != old:
        raise ValueError('changed registry bytes')
    hits = list(marker.finditer(data))
    for (node, key, nested), match in zip(members(old), hits, strict=True):
        start, size = data.rfind(b'<group ', 0, match.start()), int(match[1])
        stop = match.end() + size
        if start < 0 or size > 65535 or data[stop:stop+8] != b'</group>':
            raise ValueError('bad span')
        group, = ET.fromstring(prefix + marker.sub(b'>', data[start:stop+8]) + b'</root>')
        node.tail = None
        if ET.tostring(node) != ET.tostring(group):
            raise ValueError('different schema fragment')
        yield key, nested, len(node.findall('.//prop')), data[start:stop+8], match.end()-start, size


def audit(before, after, output):
    def inventory(p):
        return {f.relative_to(p) for f in p.rglob('*') if f.is_file()}
    assert inventory(before) == inventory(after)
    changes = api['stage'](before, True)
    cases = []
    for item in sorted(inventory(before)):
        old = (before/item).read_bytes()
        data = (after/item).read_bytes()
        if b'sst-fields251' in data:
            data = fields['restored'](data)
        assert data == changes.get(before/item,old), item
        if before/item not in changes:
            continue
        cases.extend(check(old, data))
        for damaged in (data, marker.sub(b'>',data,1), marker.sub(b' sst-branch251="1">',data,1)):
            try:
                if damaged == data:
                    api['index'](data,True)
                else:
                    list(check(old,damaged))
            except (ValueError, ET.ParseError):
                continue
            raise AssertionError('bad schema accepted')
    # Hold the new group annotations constant for the existing discovery
    # audit. Its reference tree predates only the field offsets.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel in inventory(before):
            dst = root/rel
            dst.parent.mkdir(exist_ok=True, parents=True)
            dst.write_bytes(changes.get(before/rel, (before/rel).read_bytes()))
        runpy.run_path(str(here/'check-filter-fields251.py'))['check'](root, after)
    records = [(part, offset, size, count) for _,_,count,part,offset,size in cases]
    runpy.run_path(str(here/'check-schema-groups251.py'))['reader'](records, True)
    cases = [case[:3] for case in cases]
    keys = [k for k,_,_ in cases]
    # The original unindexed schemas contain 91 eligible component roots,
    # 39 template paths and another 131 eligible component descendants.
    assert len(set(keys)) == len(keys) == 261 and len(changes) == 22
    assert sum(n for _,n,_ in cases) == 126
    assert sum(count for _,n,count in cases if not n) == 1916
    assert all(all(x and not re.search(r'[\s:/]',x) for x in k) for k in keys)
    output.write_text(''.join(' '.join(k)+'\n' for k in keys))
    print('files, total, nested, template paths, distinct properties, marker bytes',
          len(changes),len(keys),sum(n for _,n,_ in cases),
          sum(k[0]=='templates' for k in keys),sum(count for _,n,count in cases if not n),
          sum(len(data)-f.stat().st_size for f,data in changes.items()))


if __name__ == '__main__':
    audit(*map(Path,sys.argv[1:]))
