"""Check the registry delta against the previous staged package."""
from pathlib import Path
import runpy
import sys
import xml.etree.ElementTree as ET

defaults = runpy.run_path(str(Path(__file__).resolve().parents[1]/'drawing-buffers.py'))['defaults']
registry = Path('tree/libreoffice/share/registry/main.xcd')
old = (Path(sys.argv[1])/registry).read_bytes()
expected = old
for name in ('PaintBuffer', 'OverlayBuffer'):
    start = f'<prop oor:name="{name}" oor:type="xs:boolean" oor:nillable="false">'.encode()
    if old.count(start + b'<value>true</value>') != 1:
        raise ValueError(name)
    expected = expected.replace(start + b'<value>true', start + b'<value>false')
    for invalid in (old.replace(start, b''), old + start, old.replace(start + b'<value>true', start + b'<value>invalid')):
        try:
            defaults(invalid.decode())
        except ValueError:
            continue
        raise ValueError(f'Accepted invalid schema for {name}')
if defaults(expected.decode()).encode() != expected:
    raise ValueError('Defaults changed on second pass')
if len(sys.argv) < 3:
    raise ValueError('Supply a previous package and at least one new package')
for folder in sys.argv[2:]:
    data = (Path(folder)/registry).read_bytes()
    ET.fromstring(data)
    if data != expected:
        raise ValueError(f'Unexpected registry change in {folder}')
    print(folder, 'only global paint and overlay defaults changed')
