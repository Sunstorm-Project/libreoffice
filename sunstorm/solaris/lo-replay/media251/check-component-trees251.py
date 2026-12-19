"""Exercise the module package transformation on a copy of an assembled registry."""
import argparse
from pathlib import Path
import runpy
import shutil
import tempfile
from xml.etree import ElementTree as ET

api = runpy.run_path(str(Path(__file__).with_name('component-trees251.py')))
ns = api['ns']


def check(original, staged):
    expected = {name+'.tree251' for name in api['sources']}
    if {p.name for p in staged.glob('*.tree251')} != expected:
        raise ValueError('missing or extra tree')
    for name, source in api['sources'].items():
        nodes = [n for n in ET.parse(original/source).getroot()
                 if n.tag == api['schema'] and api['key'](n) == name]
        if len(nodes) != 1:
            raise ValueError(name)
        for file in api['overlays'].get(name, []):
            nodes.extend(n for n in ET.parse(original/file).getroot()
                         if n.tag == api['data'] and api['key'](n) == name)
        if name in api['optional']:
            if (staged/(name+'.optional')).exists():
                raise ValueError('duplicate component data')
            nodes.append(ET.parse(original/(name+'.optional')).getroot())
        actual = ET.parse(staged/(name+'.tree251')).getroot()
        if api['xml'](nodes) != api['xml'](actual):
            raise ValueError(name)
    for source in original.rglob('*.xcd'):
        other = [n for n in ET.parse(source).getroot() if api['key'](n) not in api['sources']]
        if api['xml'](other) != api['xml'](ET.parse(staged/source.relative_to(original)).getroot()):
            raise ValueError(source)


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('registry', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)/'source'
        shutil.copytree(args.registry, base, symlinks=False)
        dest = Path(tmp)/'staged'
        api['stage'](base, dest)
        check(base, dest)
        reject(api['stage'], dest, Path(tmp)/'again')
        tree = dest/'org.openoffice.Office.Writer.tree251'
        original = tree.read_bytes()
        tree.unlink()
        reject(check, base, dest)
        tree.write_bytes(original)
        other = base/'res/extra.xcd'
        other.write_text(f'<oor:data xmlns:oor="{ns[1:-1]}"><oor:component-data '
                         'oor:name="Writer" oor:package="org.openoffice.Office">'
                         '<node oor:name="Extra"/></oor:component-data></oor:data>')
        reject(api['stage'], base, Path(tmp)/'localized')
        other.unlink()
        source = base/'main.xcd'
        raw = source.read_bytes()
        source.write_bytes(raw.replace(b'</oor:data>',
            b'<node-ref oor:component="org.openoffice.Office.Writer"/></oor:data>'))
        reject(api['stage'], base, Path(tmp)/'reference')
        source.write_bytes(raw)
        (base/'org.openoffice.Office.Calc.optional').unlink()
        reject(api['stage'], base, Path(tmp)/'missing')
        print('Full reconstruction and negative package cases passed')


if __name__ == '__main__':
    main()
