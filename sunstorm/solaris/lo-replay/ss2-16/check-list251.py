"""Validate Calc source selection, callbacks, formula and both range definitions."""
from pathlib import Path
import runpy,sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile
base=Path(__file__).resolve().parent.parent
prefix=sys.argv[1]
doc=base/'ss2-ui32'/(prefix+'-strip-calc.ods')
runpy.run_path(str(base/'media251/verify-saved.py'))['verify'](doc.read_bytes(),'.ods')
with ZipFile(doc) as z:
    root=ET.fromstring(z.read('content.xml'))
t='{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
ranges={n.get(t+'name'):n.get(t+'cell-range-address') for n in root.iter(t+'named-range')}
assert ranges=={'first':'$Sheet1.$A$1:.$A$2','second':'$Sheet1.$A$1'},ranges
lines=(base/'ss2-ui64'/(prefix+'.log')).read_text().splitlines()
expected=['async Motif','list row=1 count=2','async response=0','dispatch custom=0',
          'async Motif','list row=1 count=2','list row=0 count=2','async response=10',
          'async Motif','async response=1','dispatch custom=1']
assert lines==['dialog251 '+s for s in expected],lines
print('Three native source forms, row navigation, Cancel, Help request, OK and saved ranges verified')
