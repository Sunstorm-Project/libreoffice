"""Verify the installed font groups against the original registry."""
from pathlib import Path
import runpy
import sys
from xml.etree import ElementTree as ET

api = runpy.run_path(str(Path(__file__).with_name('font-index251.py')))
require = api['require']
index = api['index']
original = api['original']
source, registry = map(Path, sys.argv[1:])
data = (source/original).read_bytes()
files = {p.name: p.read_bytes() for p in registry.glob(index + '*')}
require(not (registry/original).exists(), 'eager set remains')
api['verify'](data, files)
require(files == api['split'](data), 'non-reproducible split')
require(b'font251 %s' in (registry.parent.parent/'program/libconfigmgrlo.so').read_bytes(),
        'reader does not support lazy fonts')
en = index + '.en'
for key in files:
    incomplete = dict(files)
    del incomplete[key]
    try:
        api['verify'](data, incomplete)
    except KeyError:
        continue
    raise ValueError('missing entry accepted ' + key)
for old, new in ((b'Liberation Sans', b'changed'), (b'oor:op="modify"', b'oor:op="replace"'),
                 (b'oor:name="DefaultFonts"', b'oor:name="FontSubstitutions"')):
    corrupt = dict(files)
    corrupt[en] = files[en].replace(old, new, 1)
    require(corrupt[en] != files[en], 'test input missing')
    try:
        api['verify'](data, corrupt)
    except ValueError:
        continue
    raise ValueError('corrupt data accepted')
print('groups', len(files)-1, 'properties', len(ET.fromstring(data).findall('.//prop')),
      'original', len(data), 'index', len(files[index]), 'English', len(files[en]),
      'all', sum(map(len, files.values())), 'negative cases', len(files)+3)
