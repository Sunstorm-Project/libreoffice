# SPDX-License-Identifier: MPL-2.0
"""Compare a 349 registry with the packaged index and exercise rejection paths."""
from collections import Counter
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET

api = runpy.run_path(str(Path(__file__).with_name('filter-fields251.py')))
marker = re.compile(rb' sst-fields251="([^"]+)">')
name = '{http://openoffice.org/2001/registry}name'


def reject(function, data):
    try:
        function(data)
    except (ValueError, ET.ParseError):
        return
    raise ValueError('accepted invalid registry')


def check(before, after):
    files = lambda d: {p.relative_to(d) for p in d.rglob('*') if p.is_file()}
    assert files(before) == files(after)
    counts = Counter()
    extra = 0
    for rel in sorted(files(before)):
        src = (before/rel).read_bytes()
        out = (after/rel).read_bytes()
        if b'sst-record251' not in src:
            assert out == src
            continue
        counts['files'] += 1
        extra += len(out)-len(src)
        assert api['restored'](out) == src
        items = [x for x in ET.fromstring(src).iter('node') if 'sst-record251' in x.attrib]
        for match, item in zip(marker.finditer(out), items, strict=True):
            size, *fields = match[1].split(b':')
            packed = out.startswith(b'|sst251|',match.end())
            if packed:
                counts['packed'] += 1
                assert int(size) < int(item.attrib['sst-record251'])
            else:
                assert int(size) == int(item.attrib['sst-record251'])
            body = out[match.end():match.end()+int(size)]
            assert out[match.end()+len(body):].startswith(b'</node>')
            props = {p.get(name): p.find('value') for p in item}
            if not fields:
                assert set(props) == {'UIName'}
                counts['labels'] += 1
                continue
            if 'Flags' in props:
                names = ['Type', 'FilterService', 'DocumentService', 'Flags']
                counts['filters'] += 1
            else:
                names = ['PreferredFilter', 'DetectService', 'URLPattern',
                         'Extensions', 'Preferred', 'ClipboardFormat']
                counts['types'] += 1
            for key, field in zip(names, fields, strict=True):
                value = props.get(key)
                if value is None:
                    assert field == b'0,0'
                    counts['defaults'] += 1
                    continue
                delimiter = b';' if value.get('{http://openoffice.org/2001/registry}separator') else b','
                offset, length = map(int, field.split(delimiter))
                assert 0 < offset <= offset+length <= len(body)
                assert body[offset:offset+length].decode() == (value.text or '')
                if packed:
                    code = 'R' if delimiter==b';' else 'ABCDEFGHIJ'[
                        names.index(key)+(4 if len(names)==6 else 0)]
                    assert body[offset-2:offset]==b'|'+code.encode()
                    assert body[offset+length:offset+length+1]==b'|'
                else:
                    assert body[offset+length:].startswith(b'</value></prop>')
                counts['values'] += 1
        reject(api['restored'], marker.sub(b' sst-fields251="1:65535,1">', out, count=1))
        reject(api['encode'], out)
        reject(api['encode'], src.replace(b'sst-record251="', b'sst-record251="1', 1))
    assert (counts['files'], counts['filters'], counts['types'], counts['labels']) == (10,243,185,238)
    assert counts['values'] + counts['defaults'] == 2082
    assert counts['packed'] in (0,428)
    if counts['packed']:
        trial = (after/'writer.xcd').read_bytes()
        magic = api['pack']['magic']
        begin = trial.index(magic)+len(magic)
        for bad in (b'?', b'Z', b'x'):
            reject(api['restored'],trial[:begin]+bad+trial[begin+1:])
        reject(api['restored'],trial[:begin-1]+b'!'+trial[begin:])
        reject(api['pack']['expand'],magic+b'aextra|')
        reject(api['pack']['expand'],magic+b'r|')
        reject(api['pack']['expand'],magic+b'Atext')
        print('Seven malformed token and header cases rejected')
    print(dict(counts), extra, 'byte difference, 30 invalid inputs rejected')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
