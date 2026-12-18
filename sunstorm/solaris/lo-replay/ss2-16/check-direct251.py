"""Response IDs from VCL vclenum.hxx and default choices from layout.cxx."""
from pathlib import Path
import sys
rows=Path(sys.argv[1]).read_bytes().decode('ascii','replace').splitlines()
events=[r for r in rows if r.startswith(('direct251 ','weld251 ','dialog251 '))]
print(*events,sep='\n')
assert [r for r in events if r.startswith('direct251 ')]==[
    'direct251 Default No result=3','direct251 Default Cancel result=0',
    'direct251 Close result=7','direct251 Cancel result=0','direct251 Error result=1',
    'direct251 Override Yes result=2','direct251 Async OK result=1','direct251 Async Escape result=3']
assert [r for r in events if r.startswith('dialog251 async prompt response=')]==[
    'dialog251 async prompt response=1','dialog251 async prompt response=3']
assert events.count('weld251 direct materialized VCL')==2
assert [r for r in events if r.startswith('weld251 native response=')]==[
    'weld251 native response='+str(v) for v in (3,0,7,0,1,2,0,2)]
