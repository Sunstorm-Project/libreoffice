from pathlib import Path
import collections as co, tarfile, struct, re,xml.etree.ElementTree as ET,csv
root=Path('..')
g={}; defs={}; refs={}; sizes={}; impl={}
with tarfile.open(root/'desktop.tar.gz','r|gz') as t:
 for m in t:
  if not m.isfile():continue
  k=m.name.split('/')[-1]
  if k=='services.rdb':
   for c in ET.fromstring(t.extractfile(m).read()):
    for i in c:
     if i.get('name'):impl[i.get('name')]=c.get('uri','').split('/')[-1]
  if '.so' not in k and k!='soffice.bin':continue
  x=t.extractfile(m).read()
  if x[:4]!=b'\x7fELF':continue
  pos=struct.unpack_from('>I',x,32)[0];sz,n=struct.unpack_from('>HH',x,46)
  sec=[struct.unpack_from('>10I',x,pos+i*sz) for i in range(n)]
  g[k]=set();defs[k]=set();refs[k]=set();sizes[k]=len(x)
  for s in sec:
   if s[1] not in (6,11):continue
   start=sec[s[6]][4]
   def string(i):return x[start+i:x.index(b'\0',start+i)].decode('latin1')
   for j in range(s[4],s[4]+s[5],s[9]):
    if s[1]==6:
     typ,off=struct.unpack_from('>II',x,j)
     if typ==1:g[k].add(string(off))
    else:
     off,_,_,info,other,idx=struct.unpack_from('>IIIBBH',x,j)
     if off and info>>4 in (1,2):(defs if idx else refs)[k].add(string(off))
def closure(roots,trim=False):
 seen=set();todo=list(roots)
 while todo:
  k=todo.pop()
  if k in seen or k not in g:continue
  seen.add(k)
  todo.extend(i for i in g[k] if i in g and (not trim or refs[k]&defs[i]))
 return seen
def maps(f):
 a=co.Counter();b=co.Counter()
 for line in f.read_text().splitlines()[1:]:
  _,_,k,v,w,_=line.split()
  a[k]+=int(v);b[k]+=int(w)
 return a,b
a,b=maps(Path('41/blank.map'))
active=set(a)&set(g)
for roots in [['soffice.bin'],['soffice.bin','libswlo.so','libvclplug_genlo.so']]:
 full=closure(roots);trim=closure(roots,True)
 print(roots,len(full),len(trim),sorted(full-trim),sum(a[k]+b[k] for k in full-trim))
base=full
print('mapped packaged',len(active),'extra',len(active-base),'extra KiB',sum(a[k]+b[k] for k in active-base))
print(sorted(active-base))
with open('deps.csv','w') as fp:
 w=csv.writer(fp);w.writerow(['binary','disk_bytes','baseline_graph','blank_anon_KiB','blank_file_KiB','needed_by','no_direct_symbol_match_from'])
 for k in sorted(g):
  parents=sorted(p for p in g if k in g[p])
  w.writerow([k,sizes[k],int(k in base),a[k],b[k],' '.join(parents),' '.join(p for p in parents if not refs[p]&defs[k])])
for p in sorted(Path('44').glob('*.count')):
 print(p,p.read_text().strip())
if Path('44/log').exists():
 calls=[l[7:] for l in Path('44/log').read_text(errors='replace').splitlines() if l.startswith('CREATE ')]
 i=0;seen=set()
 for phase in ['blank','type','scroll','save']:
  n=int(Path('44/'+phase+'.count').read_text());cnt=co.Counter(calls[i:n]);i=n
  print(phase,n,len(cnt),'new',len(cnt.keys()-seen))
  with open(phase+'.csv','w') as fp:
   w=csv.writer(fp);w.writerow(['calls','implementation','library','first_observed'])
   for name,v in cnt.most_common():w.writerow([v,name,impl.get(name,''),int(name not in seen)])
  seen.update(cnt)
