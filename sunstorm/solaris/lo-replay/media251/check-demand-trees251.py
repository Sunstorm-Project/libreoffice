"""Verify the full staged registry and reject changed or conflicting layers."""
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

api = runpy.run_path(str(Path(__file__).with_name('demand-trees251.py')))
key = api['trees']['key']
xml = api['trees']['xml']
ns = api['ns']


def locate(node, parts):
    for part in parts:
        node, = [child for child in node if child.get(ns+'name') == part]
    return node


def components(root, target):
    # A complete component can cross module files only if its replacements
    # are disjoint. Main retains its original row order in all cases.
    records = []
    for path in sorted(root.glob('*.xcd'), key=lambda p: (p.name != 'main.xcd', p)):
        records.extend(n for n in ET.parse(path).getroot() if key(n) == target)
    return records


def verify(before, after):
    new = {Path(k+'.tree251') for k in api['deferred']}
    new.update(Path(api['filename'](p)) for p in api['branches'])

    def paths(root):
        return {f.relative_to(root) for f in root.rglob('*') if f.is_file()}

    assert paths(after) == paths(before) | new and not paths(before) & new
    for rel in paths(before):
        if rel.suffix != '.xcd':
            assert (before/rel).read_bytes() == (after/rel).read_bytes()
            continue
        # Put the four detached sets back in place, then compare every
        # retained node in the file, including order, values and attributes.
        tree = ET.parse(after/rel).getroot()
        original = ET.parse(before/rel).getroot()
        if rel == Path('main.xcd'):
            for path in api['branches']:
                branch = ET.parse(after/api['filename'](path)).getroot()
                assert key(branch) == path[0]
                defaults = locate(branch, path[1:])
                matches = []
                for record in tree:
                    if key(record) != path[0] or record.tag != api['data']:
                        continue
                    if not any(n.get(ns+'name') == path[1] for n in record):
                        continue
                    matches.append(locate(record, path[1:]))
                empty, = matches
                assert not len(empty)
                empty.extend(defaults)
        assert xml(tree) == xml(x for x in original if key(x) not in api['deferred']), rel
    for target in sorted(api['deferred']):
        original = components(before, target)
        assert original and original[0].tag == api['schema']
        restored = ET.parse(after/(target+'.tree251')).getroot()
        assert xml(original) == xml(restored), target
    print('Verified', len(new), 'independent files, including all replacement values and order')


def reject(case, root):
    try:
        api['plan'](root)
    except ValueError:
        return
    raise AssertionError('accepted '+case)


def main(before, after):
    verify(before, after)
    reject('second split', after)
    with TemporaryDirectory() as scratch:
        root = Path(scratch)/'registry'
        shutil.copytree(before, root)
        path = root/'main.xcd'
        original = path.read_bytes()
        for old, new in [
                (b'oor:name="COLOR_SCHEME_LIBREOFFICE_DARK" oor:op="replace"',
                 b'oor:name="COLOR_SCHEME_LIBREOFFICE_DARK" oor:op="modify"'),
                (b'oor:name="Migration"', b'oor:name="MigrationChanged"'),
                (b'oor:name="Setup"', b'oor:name="Setup" oor:component="org.openoffice.Office.Addons"')]:
            assert old in original
            path.write_bytes(original.replace(old, new))
            reject(str(old), root)
            path.write_bytes(original)
        extra = root/'duplicate.xcd'
        extra.write_bytes((root/'calc.xcd').read_bytes())
        reject('duplicate module replacement', root)
        extra.unlink()
        extra = root/'res/overrides.xcd'
        extra.write_bytes((root/'calc.xcd').read_bytes())
        reject('localized registration', root)
        extra.unlink()
        path = root/'org.openoffice.Office.Addons.tree251'
        path.write_bytes(b'')
        reject('file already present', root)
    print('Rejected seven invalid inputs')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
