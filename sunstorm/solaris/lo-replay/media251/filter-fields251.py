# SPDX-License-Identifier: MPL-2.0
"""Index standard TypeDetection fields and verify the installed value layout."""
from pathlib import Path
import re
import runpy
import xml.etree.ElementTree as ET

oor = '{http://openoffice.org/2001/registry}'
keys = {
    'Filter': ('Type', 'FilterService', 'DocumentService', 'Flags'),
    'Types': ('PreferredFilter', 'DetectService', 'URLPattern', 'Extensions',
              'Preferred', 'ClipboardFormat'),
}
optional = {
    'Filter': {'UIName', 'UIComponent', 'UserData', 'FileFormatVersion',
               'ExportExtension', 'TemplateName'},
    'Types': {'UIName', 'MediaType'},
}
record = re.compile(rb' sst-record251="([1-9][0-9]{0,4})">')
field = re.compile(rb' sst-fields251="([1-9][0-9]{0,4})((?::[0-9]+[,;][0-9]+)*)">')
prop = re.compile(
    rb'<prop oor:name="([A-Za-z]+)"(?:/>|><value( xml:lang="en-US"| oor:separator="[,;]")?>'
    rb'([^<>&\r\n\t]*)</value></prop>)')


def offsets(kind, item, body):
    actual = {}
    cursor = 0
    for child in item:
        match = prop.match(body, cursor)
        if not match:
            raise ValueError(('unsupported packaged property', item.attrib, body[cursor:cursor+64]))
        cursor = match.end()
        name = match[1].decode()
        if (name in actual or name != child.get(oor+'name')
                or name not in keys[kind] and name not in optional[kind]):
            raise ValueError(('unexpected property', kind, name))
        attr = match[2]
        if attr is not None and not (
                (name == 'UIName' and attr == b' xml:lang="en-US"') or
                (name == 'UserData' and attr == b' oor:separator=","')
                or (name == 'Extensions' and attr == b' oor:separator=";"')):
            raise ValueError(('unexpected attribute', name, attr))
        value = match[3]
        if value is None:
            actual[name] = b'0,0'
            continue
        if value.decode() != (child[0].text or ''):
            raise ValueError('different decoded XML')
        if name == 'Preferred' and value not in (b'true', b'false'):
            raise ValueError('noncanonical boolean')
        if name == 'FileFormatVersion' and not re.fullmatch(rb'[0-9]{1,6}', value):
            raise ValueError('noncanonical version')
        if name in ('Flags', 'Extensions', 'URLPattern') and not attr and (
                b'  ' in value or value.strip(b' ') != value):
            raise ValueError('noncanonical list')
        actual[name] = b'%d%s%d' % (match.start(3), b';' if attr else b',', len(value))
    if cursor != len(body):
        raise ValueError('trailing record data')
    if item.get(oor+'op', 'modify') == 'modify':
        if set(actual) != {'UIName'}:
            raise ValueError('expected a label-only packaged overlay')
        return b''
    if item.get(oor+'op') != 'replace':
        raise ValueError('unexpected operation')
    return b''.join(b':'+actual.get(key, b'0,0') for key in keys[kind])


def encode(raw):
    if b'sst-fields251' in raw:
        raise ValueError('already indexed')
    rows = [(group.get(oor+'name'), item) for group in ET.fromstring(raw)
            for item in group.findall('node/node[@sst-record251]')]
    result = bytearray()
    last = 0
    for hit, (kind, item) in zip(record.finditer(raw), rows, strict=True):
        end = hit.end()+int(hit[1])
        if raw[end:end+7] != b'</node>' or item.get('sst-record251') != hit[1].decode():
            raise ValueError('record span mismatch')
        result += raw[last:hit.start()]
        result += b' sst-fields251="'+hit[1]+offsets(kind, item, raw[hit.end():end])+b'">'
        last = hit.end()
    result += raw[last:]
    return bytes(result)


pack = runpy.run_path(str(Path(__file__).with_name('filter-pack251.py')))
formats = {'field':field, 'prop':prop, 'keys':keys}


def plain(raw):
    if b'">|sst251|' in raw:
        return pack['convert'](raw, formats, True)
    return raw


def restored(raw):
    raw = plain(raw)
    original = field.sub(rb' sst-record251="\1">', raw)
    if encode(original) != raw:
        raise ValueError('inconsistent field index')
    return original


def stage(root, packed=False):
    changes = {}
    for f in sorted(Path(root).rglob('*.xcd')):
        raw = f.read_bytes()
        if b'sst-record251' in raw:
            output = encode(raw)
            if packed:
                output = pack['convert'](output, formats)
            if restored(output) != raw:
                raise ValueError(f)
            changes[f] = output
    if not changes:
        raise ValueError('no filter data')
    return changes


def verify_packed(root):
    """Enforce the paired compact package and reader in the integrated build."""
    counts = {0:0, 4:0, 6:0}
    for path in root.rglob('*.xcd'):
        data = path.read_bytes()
        if b'sst-fields251' not in data:
            continue
        restored(data)
        for match in field.finditer(data):
            n = match[2].count(b':')
            if n not in counts or data.startswith(pack['magic'],match.end())!=bool(n):
                raise ValueError(('incorrect packed record',path))
            counts[n] += 1
    if counts!={0:238,4:243,6:185}:
        raise ValueError(('unexpected packed filter inventory',counts))
