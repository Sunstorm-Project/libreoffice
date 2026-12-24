# SPDX-License-Identifier: MPL-2.0
"""Compare staged trees with their earlier eager XML and build a native reference."""
from pathlib import Path
import runpy
import sys
from xml.etree import ElementTree as ET

api = runpy.run_path(str(Path(__file__).with_name('demand-trees251.py')))
trees = api['trees']


def verify(before, after, reference):
    targets = api['services']
    changed = {'main.xcd', 'lingucomponent.xcd'}
    expected = {key+'.tree251' for key in targets}
    files = lambda root: {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}
    assert not files(before) & expected and files(after) == files(before) | expected
    for rel in files(before)-changed:
        assert (before/rel).read_bytes() == (after/rel).read_bytes(), rel
    records = {key:[] for key in targets}
    reference.mkdir()
    (reference/'res').mkdir()
    for rel in sorted(changed, key=lambda name: name != 'main.xcd'):
        original = (before/rel).read_bytes()
        header = trees['root_tag'](original)
        keep = []
        for node in ET.fromstring(original):
            key = trees['key'](node)
            if key in targets:
                records[key].append(node)
            else:
                keep.append(node)
        assert trees['xml'](keep) == trees['xml'](ET.parse(after/rel).getroot()), rel
        def extract(m):
            node, = ET.fromstring(header+m[0]+b'</oor:data>')
            return m[0] if trees['key'](node) in targets else b''
        (reference/rel).write_bytes(trees['pattern'].sub(extract,original))
    with (reference/'keys').open('x') as output:
        for key,nodes in sorted(records.items()):
            assert nodes[0].tag == api['schema']
            assert trees['xml'](nodes) == trees['xml'](ET.parse(after/(key+'.tree251')).getroot()), key
            for item in nodes[0].findall('templates/*'):
                print('templates',key,item.attrib[api['name']],file=output)
            print('component',key,file=output)
    print('Verified',len(targets),'schemas and',sum(map(len,records.values()))-len(targets),'data records')


if __name__ == '__main__':
    verify(*map(Path,sys.argv[1:]))
