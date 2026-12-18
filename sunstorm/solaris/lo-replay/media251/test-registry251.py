"""Exercise the shared staging changes on a disposable copy of a keys-demand registry."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import branches251
import formats251 as formats

def other(root):
    result = {}
    for p in root.rglob('*'):
        if not p.is_file():
            continue
        key = p.relative_to(root)
        if p.suffix != '.xcd' or p.parent != root:
            result[key] = p.read_bytes()
            continue
        n = ET.parse(p).getroot()
        for node in n:
            if (node.tag == formats.oor+'component-data'
                    and node.get(formats.oor+'package') == formats.package
                    and node.get(formats.oor+'name') in formats.kinds):
                for child in node:
                    child[:] = []
        result[key] = ET.tostring(n)
    return result

source = Path(sys.argv[1])
with TemporaryDirectory() as tmp:
    root = Path(tmp)/'registry'
    shutil.copytree(source, root)
    branches251.stage(root)
    subprocess.run([sys.executable, '-B', Path(__file__).with_name('verify-branches251.py'),
                    source, root], check=True)
    values, counts = formats.defaults(root)
    untouched = other(root)
    formats.compact(root)
    assert other(root) == untouched
    assert formats.defaults(root)[0] == values
    once = {f: f.read_bytes() for f in root.glob('*.xcd')}
    formats.compact(root)
    assert all(f.read_bytes() == data for f,data in once.items())
    # Simulate a new package definition overriding a field. Never discard it.
    key = next(k for k,c in counts.items() if c > 1)
    extra = ET.Element(formats.oor+'data')
    component = ET.SubElement(extra, formats.oor+'component-data',
        {formats.oor+'name':key[0], formats.oor+'package':formats.package})
    group = ET.SubElement(component, 'node', {formats.oor+'name':formats.kinds[key[0]]})
    node = ET.fromstring(values[key])
    node.set(formats.oor+'mandatory','false')
    node.set('test-marker','different')
    group.append(node)
    (root/'test.xcd').write_bytes(ET.tostring(extra))
    try:
        formats.compact(root)
    except ValueError as error:
        assert 'Conflicting defaults' in str(error)
    else:
        raise AssertionError('Conflicting defaults accepted')
    assert all(f.read_bytes() == data for f,data in once.items())
    print('Unrelated entries and language layers matched, conflicting input rejected')
