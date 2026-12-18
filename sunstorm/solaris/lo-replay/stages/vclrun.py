from pathlib import Path
import sys,tempfile,struct,secrets,re
sys.path.insert(0,'research/system-harness')
from client import Harness
base=Path(__file__).parent
n=sys.argv[1]
assert n.isdigit() and 40<=int(n)<=99
root=base/n
root.mkdir()
(root/'profile/user').mkdir(parents=True)
d='/export/lo-5c320583649d22'
out=d+'/stage'+n
h=Harness.from_file('research/system-harness/connection.local.json')
h.channel('admin').sock.settimeout(50)
read=h.terminal_read
buf=bytearray()
seen=set()
def collect(offset=0):
 r=read(offset)
 buf.extend(r['bytes'])
 for k in re.findall(rb'SHOT_([a-z]+)\.',buf):
  if k in seen:continue
  seen.add(k)
  name=k.decode()
  print(name,flush=True)
  try:
   if name in ('blank','type','scroll','third'):
    try:h.channel('screen').sock.settimeout(45);print(h.snapshot(root/(name+'.png')),flush=True)
    except Exception as e:print('snapshot error',e,flush=True)
   file='result'+str(['blank','type','scroll','save','again','third'].index(name)+1)
   h.download(out+'/'+file,root/file)
   print((root/file).read_text().splitlines()[0],flush=True)
   h.download(out+'/'+name+'.map',root/(name+'.map'))
   print((root/(name+'.map')).read_text().splitlines()[0],flush=True)
  except Exception as e:print(e,flush=True)
 return r
try:
 assert h.shell('mkdir -m 700 '+out)['status']==0
 h.upload(str(base/'../../lo-full/canonical-tag.gz'),out+'/canonical-tag.gz',mode=0o600)
 h.upload(str(base/'xmain'),d+'/libreoffice/program/live'+n,mode=0o700)
 for f in ['keys'  ,'map','blank.odt','vclrun.sh','trace.gz','stream.gz','vcl8.gz','main.xcd.gz','impress.xcd.gz']:
  h.upload(str(base/("repeat" if f=="keys" else f)),out+'/'+f,mode=0o700)
 with tempfile.NamedTemporaryFile() as f:
  f.write(b'\xff\xff')
  for field in [b'',n.encode(),b'MIT-MAGIC-COOKIE-1',secrets.token_bytes(16)]:
   f.write(struct.pack('>H',len(field))+field)
  f.flush()
  h.upload(f.name,d+'/auth'+n,mode=0o600)
 h.terminal_read=collect
 result=h.shell(f'(cd {d} && /bin/ksh stage{n}/vclrun.sh {n})',timeout=4800)
 print(result,flush=True)
 for name in ['profile/user/registrymodifications.xcu','log','timeline','save.odt','again.odt','third.odt']+['result'+str(i) for i in range(1,7)]:
  if not (root/name).exists():
   try:h.download(out+'/'+name,root/name)
   except Exception as e:print(name,e,flush=True)
finally:h.close()
