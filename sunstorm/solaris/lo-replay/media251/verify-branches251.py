"""Compare the original registry with all defaults reconstructed from the split."""
from collections import Counter
from pathlib import Path
from sys import argv
import xml.etree.ElementTree as ET
from branches251 import filename, groups, ns, trees, placeholder

def signature(n):
    return (n.tag, tuple(sorted(n.attrib.items())), n.text, tuple(map(signature, n)))

def roots(file):
    return list(ET.parse(file).getroot())

def key(n):
    return n.get(ns+'package','') + '.' + n.get(ns+'name','')

before, after = map(Path, argv[1:])
original = roots(before/'main.xcd')
remaining = roots(after/'main.xcd')
moved = [n for n in original if n.tag == ns+'component-data' and len(n)
         and key(n) in (*groups, *trees)]
assert Counter(map(key, moved)) == Counter([*groups, *trees])
assert list(map(signature, remaining)) == [signature(n) for n in original if n not in moved]
for n in moved:
    k = key(n)
    if k in trees:
        combined = ET.parse(after/(k+'.optional')).getroot()
    else:
        parts = [ET.parse(after/filename(k,path)).getroot() for path in groups[k]]
        combined = parts[0]
        for part in parts[1:]:
            assert part.attrib == combined.attrib
            target = combined
            if '/' in groups[k][0]:
                assert len(part) == 1 and part[0].attrib == combined[0].attrib
                target, part = combined[0], part[0]
            target.extend(part)
    assert signature(combined) == signature(n), k
print('Verified', len(moved), 'components and', len(remaining), 'unchanged registry entries')

for overlay in (before/'res').glob('*.xcd'):
    expected = [signature(n) for n in roots(overlay) if not placeholder(n)]
    assert expected == list(map(signature, roots(after/'res'/overlay.name))), overlay
