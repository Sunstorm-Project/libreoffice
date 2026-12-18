"""Require the two native async results and inspect the actual saved sheet."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import sys
import runpy
base=Path(__file__).resolve().parent.parent
prefix=sys.argv[1]
doc=base/'ss2-ui32'/(prefix+'strip-calc.ods')
runpy.run_path(str(base/'media251/verify-saved.py'))['verify'](doc.read_bytes(),'.ods')
with ZipFile(doc) as z:
    root=ET.fromstring(z.read('content.xml'))
table='{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
names=[node.get(table+'name') for node in root.iter(table+'table')]
print('sheet names',names)
if names!=['Budget']: raise SystemExit('Unexpected sheet name')
lines=(base/'ss2-ui64'/(prefix+'rename.log')).read_text().splitlines()
def outcome(response):
    return ['dialog251 async Motif',f'dialog251 async response={response}']
warning=['dialog251 body=deferred kind=1','dialog251 Motif response=1']
if lines!=outcome(1)+warning+outcome(0)+outcome(0)+outcome(1):
    raise SystemExit(f'Expected native Cancel and OK, received {lines}')
