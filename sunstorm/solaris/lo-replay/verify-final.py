from pathlib import Path
import hashlib,tarfile,zipfile,json,subprocess,sys,xml.etree.ElementTree as ET
if not __debug__:raise RuntimeError("Use assertions")
def need(file,*terms):
 s=Path(file).read_text()
 for term in terms:assert term in s,(file,term)
subprocess.run([sys.executable,'../lo-full/verify-archive.py'],check=True)
subprocess.run([sys.executable,'../lo-full/documents.py','check','saved'],check=True)
assert Path('restage.sha256').read_bytes()==Path('desktop.tar.gz.sha256').read_bytes()
need('package-final.log','ELF count 209','Local UNO package audit passed','Desktop file and registry inventory passed','Verified eight big-endian','ICU SPARC data verified','desktop.tar.gz: OK')
need('target-options.txt','-mcpu=v7','OS=SOLARIS','CPUNAME=SPARC')
need('host-tools.txt','cppumaker','unoidl-write','svidl','icupkg','genbrk','genccode')
need('bridge1.txt','XMain.run=6173','reverse result=7316','status 0')
need('replay-send.txt','desktop.tar.gz: OK')
need('launcher1.txt','status 0','LibreOfficeDev 26.8.5.0.0 bed95d99799e0a4b443f92f450857bdbc593b28c')
for file in ('save1.txt','filters1.txt'):need(file,'status 0')
for name in 'soffice.bin oosplash libvclplug_genlo.so libswlo.so libsclo.so libsdlo.so libgcc3_uno.so'.split():need('setup3.txt','ldd OK '+name)
for n in 'physical-odt-31-36 physical-ods-32-54 physical-odg-33-30'.split():
 meta=json.loads(Path(n+'.meta.json').read_text())
 assert meta['source']=='TCX VRAM plus hardware colormap' and not meta['palette_changed']
 assert Path(n+'.png').read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
for ext,member,words in [('docx','word/document.xml',['Sunstorm Writer 2718','Résumé 123']),('xlsx','xl/worksheets/sheet1.xml',['A1+B1','42'])]:
 with zipfile.ZipFile('roundtrip/sun.'+ext) as z:
  assert z.testzip() is None
  values=list(ET.fromstring(z.read(member)).itertext())
  assert all(w in values for w in words),values
for name,words in [('writer',['Sunstorm Writer 2718','Résumé 123']),('calc',['17','25','42']),('sun',['Sunstorm Draw 3141'])]:
 values=subprocess.check_output(['pdftotext','roundtrip/'+name+'.pdf','-'],text=True).splitlines()
 assert all(w in values for w in words),values
for archive,file in [('build-recipe','recipe.sha256'),('recipe-baseline','../lo-full/recipe-baseline.sha256')]:
 with tarfile.open('../lo-full/'+archive+'.tar.gz') as tf:
  for line in Path(file).read_text().splitlines():
   h,n=line.split('  ',1)
   assert hashlib.sha256(tf.extractfile(n).read()).hexdigest()==h
   if archive=='build-recipe':assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h
print('Verified archive, recipe, baseline, recorded target and host checks, bridge, physical captures and filter outputs')
