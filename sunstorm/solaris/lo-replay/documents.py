"""Create minimal ODF fixtures or inspect saved copies on the build host."""
from pathlib import Path
import sys,zipfile,xml.etree.ElementTree as ET
from decimal import Decimal
ns={k:'urn:oasis:names:tc:opendocument:xmlns:'+v+':1.0' for k,v in [('office','office'),('text','text'),('table','table'),('draw','drawing'),('svg','svg-compatible'),('manifest','manifest'),('of','of')]}
attrs=' '.join('xmlns:%s="%s"'%kv for kv in ns.items())
def q(name):
 k,n=name.split(':')
 return '{'+ns[k]+'}'+n
cases={
'odt':('text','<text:p>Sunstorm Writer 2718</text:p><text:p>Résumé 123</text:p>'),
'ods':('spreadsheet','<table:table table:name="Sunstorm"><table:table-column table:number-columns-repeated="3"/><table:table-row>'+''.join('<table:table-cell office:value-type="float" office:value="%s"%s><text:p>%s</text:p></table:table-cell>'%(v,f,v) for v,f in [(17,''),(25,''),(42,' table:formula="of:=[.A1]+[.B1]"')])+'</table:table-row></table:table>'),
'odg':('drawing','<draw:page draw:name="Sunstorm"><draw:rect svg:x="2cm" svg:y="2cm" svg:width="7cm" svg:height="3cm"><text:p>Sunstorm Draw 3141</text:p></draw:rect></draw:page>')}
def create(path,kind,body):
 mime='application/vnd.oasis.opendocument.'+kind
 manifest='<manifest:manifest '+attrs+' manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="'+mime+'"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>'
 xml=f'<office:document-content {attrs} office:version="1.2"><office:body><office:{kind}>{body}</office:{kind}></office:body></office:document-content>'
 with zipfile.ZipFile(path,'x') as z:
  for name,data in [('mimetype',mime),('META-INF/manifest.xml',manifest),('content.xml',xml)]:
   z.writestr(zipfile.ZipInfo(name),data)
def check(path,kind):
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  assert z.read('mimetype').decode()=='application/vnd.oasis.opendocument.'+kind
  ET.fromstring(z.read('META-INF/manifest.xml'))
  root=ET.fromstring(z.read('content.xml')).find('office:body/office:'+kind,ns)
  assert root is not None
  if kind=='text':
   lines=[''.join(p.itertext()) for p in root.findall('.//text:p',ns)]
   assert lines[:2]==['Sunstorm Writer 2718','Résumé 123'],lines
  elif kind=='spreadsheet':
   table=root.find('table:table',ns)
   assert table.get(q('table:name'))=='Sunstorm'
   cells=table.findall('table:table-row/table:table-cell',ns)
   assert [Decimal(c.get(q('office:value'))) for c in cells[:3]]==[17,25,42]
   formula=cells[2].get(q('table:formula'),'')
   assert 'A1' in formula and 'B1' in formula and '+' in formula,formula
  else:
   rect=root.find('draw:page/draw:rect',ns)
   assert rect is not None and 'Sunstorm Draw 3141' in ''.join(rect.itertext())
 print('Verified',path)
if not __debug__:raise SystemExit('Assertions required')
mode,d=sys.argv[1:]
if mode not in ['create','check']:raise SystemExit('use create or check')
folder=Path(d)
if mode=='create':folder.mkdir()
for ext,(kind,body) in cases.items():
 p=folder/('sun.'+ext)
 if mode=='create':create(p,kind,body)
 check(p,kind)
