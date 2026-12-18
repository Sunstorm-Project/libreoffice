"""Check the staged desktop payload before attempting a runtime test."""
from pathlib import Path
import sys,os,xml.etree.ElementTree as ET
root=Path(sys.argv[1]).resolve()
program=root/'program'
issues=[]
for path in root.rglob('*'):
 if path.is_symlink():
  if path.readlink().is_absolute() or not path.resolve().is_relative_to(root) or not path.exists():
   issues.append('invalid staged link '+str(path))
for name in ('soffice','soffice.bin','bootstraprc','fundamentalrc','unorc','types.rdb','types/offapi.rdb','services.rdb','services/services.rdb','libgcc3_uno.so','libvcllo.so','libvclplug_genlo.so','libsofficeapp.so','libswlo.so','libsclo.so','libsdlo.so','libxolo.so','libscfiltlo.so','libsw_writerfilterlo.so','libooxlo.so'):
 p=program/name
 if not p.is_file() or p.stat().st_size==0:
  issues.append('missing '+name)
 elif name.startswith('soffice') and not os.access(p,os.X_OK):
  issues.append('not executable '+name)
reg=root/'share/registry'
names=set()
for path in reg.glob('*.xcd'):
 for _,el in ET.iterparse(path,events=('end',)):
  if el.tag=='node':
   names.add(el.get('{http://openoffice.org/2001/registry}name'))
  el.clear()
for name in ['writer8','calc8','draw8','Office Open XML Text','Calc MS Excel 2007 XML']:
 if name not in names:issues.append('missing registry entry '+name)
for issue in issues:print('REVIEW',issue)
if issues:sys.exit(1)
print('Desktop file and registry inventory passed')
