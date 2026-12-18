"""Monitor whole-guest disk reads between SS2 UI checkpoints."""
import re,sys,time,subprocess
from pathlib import Path
vm=Path(sys.argv[1])
tag=sys.argv[2]
limit=int(sys.argv[3])
start=time.monotonic()
last=None
quiet=0
with (vm/'disk.tsv').open('a') as f:
    while True:
        s=subprocess.check_output(['python3','mon.py',str(vm),'info blockstats'],text=True)
        values=[int(re.search(r'\b'+k+r'=(\d+)',s)[1]) for k in ['rd_bytes','wr_bytes','rd_operations','wr_operations']]
        print(tag,round(time.time(),2),*values,file=f,flush=True)
        if last is not None and values[0]-last[0]<131072: quiet+=1
        else:quiet=0
        last=values
        if quiet>=2 or time.monotonic()-start>limit: break
        time.sleep(4)
print(tag,'quiet',quiet,'elapsed',round(time.monotonic()-start),values)
subprocess.run(['python3','mouse.py',str(vm),'wait1'],check=True)
time.sleep(1)
