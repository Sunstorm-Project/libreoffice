from pathlib import Path
from collections import Counter
from zipfile import ZipFile
import csv,sys,xml.etree.ElementTree as ET
p=Path(sys.argv[1])
phases='blank type scroll save again third'.split()
lives=[];highs=[]
with (p/'heap.csv').open('w') as f:
 w=csv.writer(f)
 w.writerow(['stage','estimated_live_bytes','interval_snapshot_bytes','largest_request_bytes','resident_heap_KiB','rss_KiB','misses'])
 for i,phase in enumerate(phases,1):
  file=p/f'result{i}'
  if not file.exists():break
  data=file.read_text().splitlines()
  now,peak,count,miss,big=map(int,data[0].split()[1:])
  a=Counter();b=Counter()
  for l in data[1:]:
   kind,size,blocks,lib,offset=l.split()
   (a if kind=='L' else b)[(lib,offset)]+=int(size)
  assert sum(a.values())==now and sum(b.values())==peak
  lives.append(a);highs.append(b)
  m=p/(phase+'.map')
  rss=heap=None
  if m.exists():
   fields=m.read_text().splitlines()[0].split()
   heap,rss=map(int,(fields[11],fields[3]))
  w.writerow([phase,now,peak,big,heap,rss,miss])
  print(phase,round(now/2**20,2),round(peak/2**20,2),big,heap,rss,miss)
  odt=p/(phase+'.odt')
  if odt.exists():
   with ZipFile(odt) as z:
    assert z.testzip() is None
    ps=[''.join(x.itertext()) for x in ET.fromstring(z.read('content.xml')).iter() if x.tag.endswith('}p')]
    print('document',ps,'preview','Thumbnails/thumbnail.png' in z.namelist())
def modules(a):
 out=Counter()
 for (lib,off),n in a.items():out[lib]+=n
 return out
if not lives:sys.exit()
for name,d in [('modules',list(map(modules,lives))),('sites',lives),('peaks',highs)]:
 with (p/(name+'.csv')).open('w') as f:
  w=csv.writer(f);w.writerow(['library','offset']+phases[:len(d)])
  for key in sorted(set().union(*d),key=lambda k:(-max(v[k] for v in d),k)):
   w.writerow([*(key if type(key)==tuple else (key,'')),*[v[key] for v in d]])
print('blank',modules(lives[0]).most_common(10))
if len(lives)>=4:
 print('save growth',(modules(lives[3])-modules(lives[2])).most_common(6))
 print('save transient',(highs[3]-lives[3]).most_common(6))
