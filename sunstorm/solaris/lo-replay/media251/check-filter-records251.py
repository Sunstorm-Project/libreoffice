"""Verify packaged record slices and layer order against unindexed registry files."""
from collections import Counter
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET

ops = runpy.run_path(str(Path(__file__).with_name('filter-records251.py')))
marker = re.compile(rb' sst-record251="([1-9][0-9]{0,4})">')
oor = '{http://openoffice.org/2001/registry}'
name = oor+'name'


def check(original, indexed):
    if marker.sub(b'>', indexed) != original:
        raise ValueError('unexpected change to XML')
    entries = []
    for hit in marker.finditer(indexed):
        pos = indexed.rfind(b'<node ', 0, hit.start())
        end = hit.end()+int(hit[1])
        if pos < 0 or indexed[end:end+7] != b'</node>':
            raise ValueError('wrong span')
        part = indexed[pos:end+7]
        record = ET.fromstring(b'<root xmlns:oor="http://openoffice.org/2001/registry">'
                               +part+b'</root>')[0]
        del record.attrib['sst-record251']
        entries.append(ET.tostring(record))
    expected = []
    keys = []
    for component in ET.fromstring(original):
        if (component.tag == oor+'component-data'
                and component.get(oor+'package') == 'org.openoffice.TypeDetection'
                and component.get(name) in ('Filter','Types')):
            for item in component.findall('node/node'):
                item.tail = None
                expected.append(ET.tostring(item))
                keys.append((component.get(name),item.get(name),item.get(oor+'op','modify')))
    if expected != entries:
        raise ValueError('different record order or content')
    return keys


def test(before, after):
    files = sorted(p.relative_to(before) for p in before.rglob('*.xcd'))
    if files != sorted(p.relative_to(after) for p in after.rglob('*.xcd')):
        raise ValueError('different XCD inventory')
    count = Counter()
    for path in files:
        original = (before/path).read_bytes()
        indexed = (after/path).read_bytes()
        if b'sst-fields251' in indexed:
            indexed = runpy.run_path(str(Path(__file__).with_name('filter-fields251.py')))['restored'](indexed)
        keys = check(original,indexed)
        count.update(keys)
        if keys:
            damaged = marker.sub(b' sst-record251="1">', indexed, count=1)
            for wrong in (damaged, original, indexed.replace(b'</prop>', b'x</prop>', 1)):
                try:
                    check(original,wrong)
                except (ValueError,ET.ParseError):
                    continue
                raise ValueError(('undetected mutation',path))
    if not count or any(v != 1 or (kind,key,'replace') not in count
                        for (kind,key,op),v in count.items()):
        raise ValueError('unexpected filter record layering')
    print(Counter((k,op) for k,_,op in count))


if __name__ == '__main__':
    test(*map(Path,sys.argv[1:]))
