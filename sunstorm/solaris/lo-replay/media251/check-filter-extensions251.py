# SPDX-License-Identifier: MPL-2.0
"""Extract extension ordering inputs from the SS2 registry for check-filter-entry251."""
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET

plain = runpy.run_path(str(Path(__file__).with_name('filter-fields251.py')))['plain']
types = {}
rows = []
for path in sorted(Path(sys.argv[1]).glob('*.xcd')):
    for text in re.findall(r'<node [^>]*sst-fields251=.*?</node>', plain(path.read_bytes()).decode(), re.S):
        if '"Extensions"' not in text:
            continue
        root = ET.fromstring('<root xmlns:oor="urn:oor" xmlns:xs="urn:xs" '
                             'xmlns:xsi="urn:xsi">' + text + '</root>')[0]
        name = root.attrib['{urn:oor}name']
        if name in types:
            raise ValueError(name)
        types[name] = len(types)
        fields = {k.attrib['{urn:oor}name']: k.findtext('value', '') for k in root}
        value = root.find("prop[@{urn:oor}name='Extensions']/value")
        separator = value.get('{urn:oor}separator') if value is not None else None
        for key in fields['Extensions'].split(separator):
            rows.append((key, types[name], int(fields.get('Preferred') in ('true','1'))))
if len(types) != 185 or len(rows) != 269 or len({e.lower() for e, _, _ in rows}) != 189:
    raise ValueError(('review registry', len(types), len(rows)))
for row in rows:
    print(*row)
