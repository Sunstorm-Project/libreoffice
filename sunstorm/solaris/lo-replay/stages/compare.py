from pathlib import Path
import collections,csv,re,zipfile,xml.etree.ElementTree as ET
phases=['blank','type','scroll','save']
with open('profiles.csv','w') as output:
 w=csv.writer(output);w.writerow(['run','phase','rss_KiB','anonymous_KiB','heap_KiB','executable_file_KiB','cumulative_cpu_s','factory_calls','first_seen_implementations'])
 for n in [42,44,45]:
  root=Path(str(n))
  s=Path(str(n)+'.txt').read_text().replace('\\n','\n')
  if 'child=' not in s:continue
  assert "'status': 0" in s
  if n==45:assert 'stage45/libi18nlangtag.so: OK' in s and '/stage45/libi18nlangtag.so' in s
  with zipfile.ZipFile(root/'blank.odt') as z:
   assert z.testzip() is None
   ps=[''.join(x.itertext()).lower() for x in ET.fromstring(z.read('content.xml')).iter() if x.tag.endswith('}p')]
   assert ps==['first','second'] and ('Thumbnails/thumbnail.png' in z.namelist())==(n==42)
  log=[l[7:] for l in (root/'log').read_text(errors='replace').splitlines() if l.startswith('CREATE ')]
  seen=set();i=0
  for name in phases:
   part=s.split('BEGIN '+name+'\n')[1].split('SHOT_'+name+'.')[0]
   rss,anon,heap,exe=map(int,re.search(r'sample 0 rss (\d+) anon (\d+) .*?heap (\d+) .*?exec (\d+)',part).groups())
   m,sec=map(int,re.search(r'(\d+):(\d+) /export/[^\n]+soffice.bin',part).groups())
   calls=new=''
   if n!=42:
    end=int((root/(name+'.count')).read_text())
    freq=collections.Counter(log[i:end])
    calls=end-i;new=len(freq.keys()-seen)
    i=end;seen.update(freq)
   w.writerow([n,name,rss,anon,heap,exe,m*60+sec,calls,new])
