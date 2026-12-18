from collections import Counter
from pathlib import Path
import sys,csv
d=Path(sys.argv[1])
calls=Counter()
for l in (d/'log').read_text().splitlines():
 if not l.startswith('XIO '): continue
 _,phase,op,draw,x,y,w,h,depth,stride,lib,offset=l.split()
 calls[(int(phase),op,draw,x,y,int(w),int(h),depth,stride,lib,offset)]+=1
assert calls
with (d/'xio.csv').open('w') as f:
 out=csv.writer(f)
 out.writerow('phase operation drawable x y width height depth stride library offset calls'.split())
 for k,n in calls.most_common():out.writerow((*k,n))
for phase in range(1,7):
 for op in 'GP':
  group=[(k,n) for k,n in calls.items() if k[:2]==(phase,op)]
  print(phase,op,sum(n for k,n in group),sum(n for k,n in group if k[5:7]==(1152,900)),round(sum(k[5]*k[6]*n for k,n in group)/2**20,1))
