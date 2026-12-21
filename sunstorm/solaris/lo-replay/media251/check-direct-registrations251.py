"""Verify the staged service registry against the pre-resolution registry."""
from pathlib import Path
import runpy
import sys
import xml.etree.ElementTree as ET

direct = runpy.run_path(str(Path(__file__).with_name('direct-registrations251.py')))
require = direct['require']


def check(control, program):
    registry = 'services/services.rdb'
    original = (control/registry).read_bytes()
    actual = (program/registry).read_bytes()
    require(direct['resolve'](program, original) == actual, 'registration mismatch')
    before, after = map(ET.fromstring, (original, actual))
    moved = []
    for source, target in zip(before, after, strict=True):
        if source.get('uri') != target.get('uri'):
            require(target.get('uri') == direct['prefix']+direct['core'], 'unexpected provider')
            moved.append(source)
        target.set('uri', source.get('uri'))
    require(ET.tostring(before) == ET.tostring(after), 'changed service order or metadata')
    require(len(moved) >= 2, 'expected multiple forwarders')
    uri = moved[0].get('uri')
    ctor = moved[0][0].get('constructor')
    token = (' constructor="'+ctor+'"').encode()
    require(original.count(token) == 1, 'ambiguous fixture')
    legacy = direct['resolve'](program, original.replace(token, b''))
    require(any(c.get('uri') == uri for c in ET.fromstring(legacy)), 'legacy factory moved')
    try:
        direct['resolve'](program, original.replace(token, b' constructor="missing_provider_251"'))
    except ValueError as exc:
        if 'missing_provider_251' not in str(exc):
            raise
    else:
        raise ValueError('unknown constructor accepted')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
