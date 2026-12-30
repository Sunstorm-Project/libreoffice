# SPDX-License-Identifier: MPL-2.0
"""Rebuild every changed schema from the previous package and exercise the live provider."""
from pathlib import Path
from xml.etree import ElementTree as ET
import runpy
import shutil
import subprocess
import sys
import tempfile

check = runpy.run_path(str(Path(__file__).with_name('check-schema-scalars251.py')))
api = check['api']
oor = api['oor']
name = api['name']


def paths(node, path):
    for child in node.findall('group'):
        key = (*path, child.get(name))
        if 'sst-sets251' in child.attrib:
            assert child.find('.//set') is not None
            yield ' '.join(key)
        yield from paths(child, key)


def verify(before, after):
    check['audit'](after)
    keys = []
    for path in sorted(after.iterdir()):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        old = (before/path.name).read_bytes()
        if b'sst-sets251' not in raw:
            assert raw == old, path
            continue
        plain = check['members'].sub(check['expand'], check['run'].sub(
            check['expand'], check['branch'].sub(b'', raw)))
        if path.suffix != '.xcd' or path.name == 'main.xcd':
            assert api['index'](plain, True, True, True) == old, path
        else:
            assert plain == old, path
        for schema in ET.fromstring(raw).findall(oor+'component-schema'):
            component = schema.get(oor+'package') + '.' + schema.get(name)
            for section in schema:
                if section.tag in ('component', 'templates'):
                    keys.extend(paths(section, (section.tag, component)))
    assert len(keys) == len(set(keys)) == 107
    return keys


if __name__ == '__main__':
    before, after, exe = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp)/'paths'
        listing.write_text(''.join(key+'\n' for key in verify(before, after)))
        for label, root in (('prior', before), ('trial', after)):
            link = Path(tmp)/label
            link.symlink_to(root.resolve(), target_is_directory=True)
            subprocess.run([exe, '--sets-unused', link], check=True)
        overlay = Path(tmp)/'overlay'
        (overlay/'res').mkdir(parents=True)
        (overlay/'res/test.xcd').write_text("""<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office" oor:name="Common">
<node oor:name="History"><prop oor:name="PickListSize"><value>43</value></prop></node>
</oor:component-data></oor:data>""")
        subprocess.run([exe, '--sets', before, after, listing, overlay], check=True)
        # Force a failure after valid scalars and a valid set in the same group.
        broken = Path(tmp)/'broken'
        shutil.copytree(after, broken)
        path = broken/'main.xcd'
        raw = path.read_bytes()
        key = b'<set oor:name="List" oor:node-type="HistoryType">'
        assert raw.count(key) == 1
        path.write_bytes(raw.replace(key, key.replace(b'name', b'xxxx')))
        subprocess.run([exe, '--sets-invalid', broken], check=True)
