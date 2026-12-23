# SPDX-License-Identifier: MPL-2.0
"""Check the factory-only package delta against the plain Setup layers."""
from pathlib import Path
import re
import runpy
import sys
from xml.etree import ElementTree as ET

oor = '{http://openoffice.org/2001/registry}'
name = oor+'name'
marker = re.compile(rb' sst-factory251="([1-9][0-9]{0,4})">')


def check(original, indexed):
    if marker.sub(b'>', indexed) != original:
        raise ValueError('changed content outside factory index')
    expected = []
    for component in ET.fromstring(original):
        if (component.tag == oor+'component-data' and component.get(name) == 'Setup'
                and component.get(oor+'package') == 'org.openoffice'):
            expected.extend(component.findall(f"node[@{name}='Office']/node[@{name}='Factories']/node"))
    for item, match in zip(expected, marker.finditer(indexed), strict=True):
        start = indexed.rfind(b'<node ', 0, match.start())
        end = match.end()+int(match[1])
        if start < 0 or indexed[end:end+7] != b'</node>':
            raise ValueError('incorrect factory span')
        node = ET.fromstring(b'<root xmlns:oor="http://openoffice.org/2001/registry">'
                             + indexed[start:end+7] + b'</root>')[0]
        del node.attrib['sst-factory251']
        item.tail = None
        if ET.tostring(item) != ET.tostring(node):
            raise ValueError('wrong factory or property order')
    return [item.attrib[name] for item in expected]


def test(before, after):
    index = runpy.run_path(str(Path(__file__).with_name('filter-records251.py')))['index']
    def inventory(root):
        return sorted(p.relative_to(root) for p in root.rglob('*.xcd'))
    if inventory(before) != inventory(after):
        raise ValueError('different registry inventories')
    factories = []
    for path in inventory(before):
        plain, packaged = ((root/path).read_bytes() for root in (before, after))
        names = check(plain, packaged)
        if not names:
            continue
        factories.extend(names)
        for damaged in (plain, marker.sub(b' sst-factory251="1">', packaged, count=1)):
            try:
                check(plain, damaged)
            except ValueError:
                continue
            raise ValueError(('accepted damaged factory index', path))
        try:
            index(packaged, factories=True)
        except ValueError:
            continue
        raise ValueError(('accepted duplicate index', path))
    if len(factories) != 21 or len(set(factories)) != 21:
        raise ValueError(('review factory coverage', factories))
    print('21 factory spans, complete XML, ordering and negative checks passed')


if __name__ == '__main__':
    test(*map(Path, sys.argv[1:]))
