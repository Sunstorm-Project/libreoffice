"""Optional Solaris package variant without advanced schema descriptions."""
from pathlib import Path
import re, sys, xml.etree.ElementTree as ET
total = count = 0
for path in Path(sys.argv[1]).glob("*.xcd"):
    raw = path.read_bytes()
    root = ET.fromstring(raw)
    for schema in root.findall("{http://openoffice.org/2001/registry}component-schema"):
        for parent in schema.iter():
            for info in parent.findall("info"):
                assert not len(info) and not info.attrib, path
                parent.remove(info)
                count += 1
    out = re.sub(rb'<info/>|<info>.*?</info>', b'', raw, flags=re.S)
    def model(e):
        return e.tag, e.attrib, (e.text or '').strip(), (e.tail or '').strip(), list(map(model, e))
    assert model(root)==model(ET.fromstring(out)), path
    if out!=raw:
        total += len(raw)-len(out)
        path.write_bytes(out)
print(count,'descriptions removed, bytes saved',total)
