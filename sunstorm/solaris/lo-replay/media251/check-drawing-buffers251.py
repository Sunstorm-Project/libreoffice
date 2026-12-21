"""Check all SS2 cache defaults while preserving unrelated registry content."""
from pathlib import Path
import runpy
import sys
import xml.etree.ElementTree as ET
from xml.parsers.expat import ExpatError

patch = runpy.run_path(str(Path(__file__).resolve().parents[1]/'cache-budget.py'))['defaults']
registry = Path('tree/libreoffice/share/registry/main.xcd')


def defaults(data):
    return patch(data.decode('utf-8'), staged=True).encode('utf-8')


def reject(data, name):
    try:
        defaults(data)
    except (ValueError, ExpatError):
        return
    raise ValueError('accepted invalid registry for '+name)


if len(sys.argv) < 3:
    raise ValueError('Supply a previous package and at least one new package')
old = (Path(sys.argv[1])/registry).read_bytes()
expected = old
# Independent expected XML for the packed registry, including fixed-disk
# padding when starting from the original large-memory configuration.
for name, kind, before, after in (
    ('GlyphsCacheSize', 'long', '20000000', '262144'),
    ('TextRunsCacheSize', 'long', '100000', '24576'),
    ('GraphicMemoryLimit', 'int', '300000000', '1048576'),
    ('PaintBuffer', 'boolean', 'true', 'false'),
    ('OverlayBuffer', 'boolean', 'true', 'false'),
    ('DrawingEngine', 'int', '200', '2'),
    ('Writer', 'int', '20', '2'),
):
    ole = name in ('DrawingEngine', 'Writer')
    key = 'OLE_Objects' if ole else name
    start = (f'<group oor:name="{name}">' if ole else '').encode()
    start += f'<prop oor:name="{key}" oor:type="xs:{kind}" oor:nillable="false"><value>'.encode()
    field = start + before.encode() + b'</value>'
    replacement = start + after.encode() + b'</value>'
    if old.count(field) == 0 and old.count(replacement) == 1:
        field = replacement
    if old.count(field) != 1:
        raise ValueError(name)
    reject(old.replace(field, start+b'999</value>'), name)
    reject(old.replace(start, start.replace(b'oor:name=', b'oor:other=')), name)
    reject(old.replace(field, field+b'<value>3</value>'), name)
    reject(old.replace(field, field+b'</prop>'+field[field.index(b'<prop '):]), name)
    expected = expected.replace(field, replacement)
    if not ole and kind != 'boolean':
        expected += b' '*(len(field)-len(replacement))

override = (b'<oor:component-data oor:name="Common" oor:package="org.openoffice.Office">'
            b'<node oor:name="Drawinglayer"><prop oor:name="PaintBuffer" oor:type="xs:boolean"'
            b' oor:nillable="false"><value>true</value></prop></node></oor:component-data>')


def with_override(data):
    return data.replace(b'</oor:data>', override+b'</oor:data>')


if (defaults(old) != expected or defaults(expected) != expected
        or defaults(with_override(old)) != with_override(expected) or override not in with_override(old)):
    raise ValueError('unexpected registry delta or override change')
reject(old+old, 'duplicate registry')
for folder in sys.argv[2:]:
    data = (Path(folder)/registry).read_bytes()
    ET.fromstring(data)
    if data != expected:
        raise ValueError(f'Unexpected registry change in {folder}')
    print(folder, 'seven cache defaults, registry overrides and reapplication checked')
