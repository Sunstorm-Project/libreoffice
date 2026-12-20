"""Compare complete media and independently expand XCU replacement defaults."""
from pathlib import Path
import runpy
import sys
from xml.etree import ElementTree as ET

ns = '{http://openoffice.org/2001/registry}'
name = ns+'name'
package = 'org.openoffice.TypeDetection'
registry = Path('libreoffice/share/registry')


def require(ok, where):
    if not ok:
        raise ValueError(where)


def expand(path, templates):
    root = ET.parse(path).getroot()
    count = 0
    for part in root:
        if part.tag != ns+'component-data' or part.get(ns+'package') != package:
            continue
        for group in part.findall('node'):
            key = part.get(name), group.get(name)
            if key not in templates:
                continue
            for entry in group.findall('node'):
                if entry.get(ns+'op') != 'replace':
                    continue
                present = {p.get(name) for p in entry}
                for field, default in templates[key].items():
                    if field not in present:
                        prop = ET.SubElement(entry, 'prop', {name: field})
                        prop.append(default)
                entry[:] = sorted(entry, key=lambda p: p.get(name))
                count += 1
    return ET.tostring(root), count


def check(before, after):
    def hashes(path):
        return dict(reversed(line.split(None, 1)) for line in
                    (path.parent/'SHA256SUMS').read_text().splitlines())
    old, new = hashes(before), hashes(after)
    require(old.keys() == new.keys(), 'inventory')
    templates = {}
    for part in ET.parse(before/registry/'main.xcd').getroot():
        if (part.tag == ns+'component-schema' and part.get(ns+'package') == package
                and part.get(name) in ('Filter', 'Types')):
            group, = part.findall('templates/group')
            collection, = part.findall('component/set')
            templates[part.get(name), collection.get(name)] = {
                p.get(name): p.find('value') for p in group.findall('prop')
                if p.find('value') is not None}
    require(len(templates) == 2, 'templates')
    ops = runpy.run_path(str(Path(__file__).with_name('filter-defaults251.py')))
    expected = ops['stage'](before/registry)
    changed = {Path(k) for k in old if old[k] != new[k]}
    require(changed == {p.relative_to(before) for p in expected}, changed)
    count = saved = 0
    for rel in changed:
        raw = (after/rel).read_bytes()
        require(raw == expected[before/rel], rel)
        expanded, entries = expand(before/rel, templates)
        require((expanded, entries) == expand(after/rel, templates), rel)
        saved += (before/rel).stat().st_size - len(raw)
        count += entries
    print(len(changed), 'files', count, 'replacement entries', saved, 'bytes saved')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
