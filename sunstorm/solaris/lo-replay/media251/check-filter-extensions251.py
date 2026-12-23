# SPDX-License-Identifier: MPL-2.0
"""Extract extension ordering inputs from the SS2 registry for check-filter-entry251."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

types = {}
rows = []
for path in sorted(Path(sys.argv[1]).glob('*.xcd')):
    for text in re.findall(r'<node [^>]*sst-fields251=.*?</node>', path.read_text(), re.S):
        if '"Extensions"' not in text:
            continue
        root = ET.fromstring('<root xmlns:oor="urn:oor" xmlns:xs="urn:xs" '
                             'xmlns:xsi="urn:xsi">' + text + '</root>')[0]
        name = root.attrib['{urn:oor}name']
        if name in types:
            raise ValueError(name)
        types[name] = len(types)
        fields = {k.attrib['{urn:oor}name']: k.findtext('value', '') for k in root}
        for key in fields['Extensions'].split():
            rows.append((key, types[name], int(fields.get('Preferred') in ('true','1'))))
if len(types) != 185 or len(rows) != 266 or len({e.lower() for e, _, _ in rows}) != 188:
    raise ValueError(('review registry', len(types), len(rows)))
for row in rows:
    print(*row)
