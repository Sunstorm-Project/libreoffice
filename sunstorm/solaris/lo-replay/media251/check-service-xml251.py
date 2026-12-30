# SPDX-License-Identifier: MPL-2.0
"""Compare two real XML readers and their complete provider dumps."""
from pathlib import Path
from statistics import median
import subprocess
import sys
import xml.etree.ElementTree as ET

for version in ('old', 'new'):
    rows = [list(map(float, line.split())) for line in Path(version+'.stats').read_text().splitlines()]
    assert len(rows) == 20 and all(len(row) == 4 and min(row) > 0 for row in rows)
    print(version, 'allocations requested live CPU_us', *map(median,zip(*rows)))


def check(mode, args, expected):
    output = []
    for version in ('old', 'new'):
        result = subprocess.run(['./'+version, mode, *args], stdout=subprocess.PIPE)
        if result.returncode != expected or not result.stdout:
            raise ValueError((version,mode,result.returncode,args,result.stdout[:160]))
        output.append(result.stdout)
    if output[0] != output[1]:
        raise ValueError((mode,args,output[0][:160],output[1][:160]))
    return output[0]


xml = Path('fixture.rdb').resolve()
registry = Path(sys.argv[1])
base = registry/'services.rdb'
office = registry/'services/services.rdb'

# Keep basename, length and earlier bytes intact. A position, size or
# prefix match alone cannot authorize any precompiled row.
installed = Path('services.rdb').resolve()
for source in (base, office):
    raw = source.read_bytes()
    prefix = [] if source==base else [base.as_uri()]
    urls = [*prefix,installed.as_uri()]
    check('indexed',urls,4)
    installed.write_bytes(raw)
    check('indexed',urls,0)
    for tag in (b'constructor="',b'<implementation name="',b'<service name="',b'<singleton name="',b'uri="'):
        at = raw.rindex(tag)+len(tag)
        installed.write_bytes(raw[:at]+b'Q'+raw[at+1:])
        check('indexed',urls,0)
    for at,status in [(raw.rindex(b'true"'),3),(raw.rindex(b'</component>')+2,5)]:
        installed.write_bytes(raw[:at]+b'Z'+raw[at+1:])
        check('indexed',urls,status)
    installed.write_bytes(raw[:-1]+b' ')
    check('indexed',urls,0)
    installed.unlink()

# A matching prefix must never expose a later service. A reordered registry,
# a changed alias and an extension after the complete suite all use XML order.
for inputs in ([base], [office], [office, base]):
    check('indexed', [f.as_uri() for f in inputs], 0)
ET.register_namespace('', 'http://openoffice.org/2010/uno-components')
# Failures after an exact, installed alias must still reach the parser.
# Preserve the entire earlier registration sequence so the match is live.
for kind in ('service', 'singleton'):
    seed = office.read_bytes()
    tag = b'<' + kind.encode() + b' name="'
    begin = seed.index(tag) + len(tag)
    end = seed.index(b'"', begin)
    for extra in (b' name="duplicate"', b' unexpected="value"'):
        xml.write_bytes(seed[:end+1] + extra + seed[end+1:])
        check('indexed', [base.as_uri(), xml.as_uri()], 3)
    xml.write_bytes(seed[:end-1] + b'\xff' + seed[end:])
    check('indexed', [base.as_uri(), xml.as_uri()], 5)
    xml.write_bytes(seed[:end-1] + 'é'.encode() + seed[end:])
    if seed[begin:end-1] + 'é'.encode() not in check('indexed', [base.as_uri(), xml.as_uri()], 0):
        raise ValueError('Unicode override lost after installed prefix')

# An exact installed URI alone cannot authorize a different component.
for key,value in [('uri','other.so'),('loader','org.test.Loader'),
                  ('environment','other'),('prefix','overridden')]:
    changed = ET.parse(office)
    changed.getroot()[0].set(key,value)
    changed.write(xml,encoding='utf-8')
    if value.encode() not in check('indexed',[base.as_uri(),xml.as_uri()],0):
        raise ValueError(('component override lost',key))

# The desktop can span many non-contiguous runs. Keep its exact position
# but override one group or cross a registry boundary halfway through.
indices = [i for i,c in enumerate(ET.parse(office).getroot())
           if c.attrib['uri'].endswith('/libsofficeapp.so')]
if len(indices)>1:
    middle = indices[len(indices)//2]
    for key,value in [('uri','other.so'),('loader','org.test.Loader'),
                      ('environment','other'),('prefix','overridden')]:
        changed = ET.parse(office)
        changed.getroot()[middle].set(key,value)
        changed.write(xml,encoding='utf-8')
        if value.encode() not in check('indexed',[base.as_uri(),xml.as_uri()],0):
            raise ValueError(('shared library overrode explicit component',key))
    second = Path('second.rdb').resolve()
    first_tree,second_tree = ET.parse(office),ET.parse(office)
    del first_tree.getroot()[middle:]
    del second_tree.getroot()[:middle]
    first_tree.write(xml,encoding='utf-8')
    second_tree.write(second,encoding='utf-8')
    check('indexed',[base.as_uri(),xml.as_uri(),second.as_uri()],0)

for before,after in [(b' uri="', b' uri="other" uri="'),
                     (b' environment="gcc3"', b''),
                     (b' loader="com.sun.star.loader.SharedLibrary"',b'')]:
    xml.write_bytes(office.read_bytes().replace(before,after,1))
    check('indexed',[base.as_uri(),xml.as_uri()],3)

tree = ET.parse(office)
implementation = tree.getroot()[0][0]
implementation.set('constructor', 'override_constructor251')
tree.write(xml, encoding='utf-8')
if b'override_constructor251' not in check('indexed', [base.as_uri(), xml.as_uri()], 0):
    raise ValueError('matching names hid a constructor override')
alias = next(tree.iter('{http://openoffice.org/2010/uno-components}service'))
alias.set('name', 'override.service251')
tree.write(xml, encoding='utf-8')
if b'override.service251' not in check('indexed', [base.as_uri(), xml.as_uri()], 0):
    raise ValueError('changed service missing')


def document(records):
    xml.write_text('<components xmlns="http://openoffice.org/2010/uno-components">'
                   '<component loader="example" environment="gcc3" uri="file:///example.so">'
                   + records + '</component></components>',encoding='utf-8')

document('<implementation name="extension251"><service name="extension.service251"/></implementation>')
for inputs in ([base, xml], [base, office, xml]):
    if b'extension.service251' not in check('indexed', [f.as_uri() for f in inputs], 0):
        raise ValueError('extension missing')

records = []
for i, text in enumerate(['X'*95, 'Y'*96, 'Z'*97, 'a'*513, 'Béta.β', 'abc&amp;xyz',
                          'test.\U0001f600', 'Sun', 'com.sun.star.comp.io.Pump']):
    records.append(f'<implementation constructor="create{i}" name="{text}" single-instance="true">'
                   f'<service name="{text}"/><service name="shared"/><singleton name="entry{i}"/>'
                   '</implementation>')
document(''.join(records))
for mode in ('indexed', 'mutable'):
    check(mode, [xml.as_uri()], 0)
    check(mode, [xml.as_uri(),xml.as_uri()], 3)
    check(mode, [xml.with_suffix('.absent').as_uri()], 4)
for mode in ('indexed', 'mutable'):
    for char in ('A', 'é', 'β', '\U0001f600', '\U0010ffff'):
        results = []
        for name in [char, f'&#x{ord(char):X};', f'&#x{ord(char):x};', f'&#{ord(char)};']:
            document(f'<implementation name="test.{name}"/>')
            results.append(check(mode, [xml.as_uri()], 0))
        assert len(set(results)) == 1 and char.encode() in results[0]
    for bad in ('&#x;', '&#xB;', '&#xD800;', '&#x110000;', '&#xFFFFFFFF;', '&#xzz;', '&#x41'):
        document(f'<implementation name="prefix.{bad}"/>')
        check(mode, [xml.as_uri()], 5)
    document('<implementation name="prefix.bad"/>')
    xml.write_bytes(xml.read_bytes().replace(b'prefix.bad', b'prefix.\xff'))
    check(mode, [xml.as_uri()], 5)
for bad in ['<implementation/>', '<implementation name=""/>', '<implementation name="a" name="b"/>',
            '<implementation name="a"><service/></implementation>',
            '<implementation name="a"><service name=""/></implementation>',
            '<implementation name="a"><singleton name="one" name="two"/></implementation>',
            records[1]*2,records[4]*2]:
    document(bad)
    for mode in ('indexed', 'mutable'):
        check(mode, [xml.as_uri()], 3)
print('Indexed and mutable XML, overrides, provider order, duplicates, invalid and missing files matched')
