import sys,time
from pathlib import Path
sys.path.insert(0,'research/system-harness')
from client import Harness
h=Harness.from_file('research/system-harness/connection.local.json')
h.channel('admin').sock.settimeout(45)
r=Path(__file__).parent/'41'
try:
 end=h.terminal_open()['end']
 start=max(0,end-2400)
 data=b''
 while start<end:
  x=h.terminal_read(start)
  if start==x['next']:break
  data+=x['bytes'];start=x['next']
 data=data.decode(errors='replace').split('BEGIN blank')[-1]
 print(data[-620:])
 if 'child=' in data and 'SST_DONE_' in data:
  (r/'end.txt').write_text(data)
  for name in ['save.map','timeline','blank.odt','log']:
   h.download('/export/lo-5c320583649d22/stage41/'+name,r/name)
finally:h.close()
