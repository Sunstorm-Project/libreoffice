from pathlib import Path
from collections import Counter
import sys,zipfile,xml.etree.ElementTree as ET
p=Path(sys.argv[1])
last=set()
counts=0
for phase in ['blank','type','scroll','save']:
 f=p/(phase+'.map')
 if not f.exists():continue
 lines=f.read_text().splitlines()
 print(phase,lines[0])
 lib=Counter()
 for l in lines[1:]:
  _,_,k,a,b,c=l.split()
  if '.so' in k:lib[k]+=int(b)
 print(len(lib),'libraries',lib.most_common(8) if not last else sorted(lib.keys()-last))
 last=set(lib)
 if (p/(phase+'.count')).exists() and (p/'log').exists():
  n=int((p/(phase+'.count')).read_text())
  services=[l[7:] for l in (p/'log').read_text(errors='replace').splitlines() if l.startswith('CREATE ')]
  freq=Counter(services[counts:n])
  print('calls',n-counts,len(freq),'distinct',freq.most_common(6))
  (p/(phase+'.services')).write_text(''.join(str(v)+' '+k+'\n' for k,v in freq.most_common()))
  counts=n
if (p/'blank.odt').exists():
 with zipfile.ZipFile(p/'blank.odt') as z:
  assert z.testzip() is None
  doc=ET.fromstring(z.read('content.xml'))
  paras=[''.join(x.itertext()) for x in doc.iter() if x.tag.endswith('}p')]
  print('thumbnail', 'Thumbnails/thumbnail.png' in z.namelist(),len(paras),paras[:2],paras[-2:])
