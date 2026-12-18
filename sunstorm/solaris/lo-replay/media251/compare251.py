"""Compare cumulative virtual CD read requests at shared first-file reads."""
import subprocess,sys,csv,os
from pathlib import Path
marks='libvclplug_genlo.so libconfigmgrlo.so libi18npoollo.so libswlo.so libxmlsecurity.so libsoftokn3.so libswuilo.so libwriterfilterlo.so'.split()
marks+='libfilterconfiglo.so libpackage2.so libsclo.so libscuilo.so libscfiltlo.so libscdlo.so libscnlo.so libchart2lo.so libxmlfalo.so libxmlfdlo.so'.split()
def scan(args):
    rows={}
    counts={}
    os.environ['READMAP_COUNTS']='1'
    text=subprocess.check_output([sys.executable,Path(__file__).with_name('readmap.py'),*args,*marks],text=True)
    for line in text.splitlines():
        if line.startswith('counts '):
            _,key,*values=line.split()
            counts[key]=tuple(map(int,values))
        elif line.startswith('first '):
            _,key,_,total,_,strings,_,code=line.split()
            rows[key]=(int(total),int(strings),int(code),*counts[key])
    if not rows: raise ValueError('No milestones. Check the device id and trace.')
    return rows
if len(sys.argv)!=7:raise SystemExit('compare251.py ISO TRACE CD_ID ISO TRACE CD_ID')
a,b=scan(sys.argv[1:4]),scan(sys.argv[4:7])
out=csv.writer(sys.stdout)
out.writerow(['first_read','a_KiB','b_KiB','reduction_pct','a_dynstr_KiB','b_dynstr_KiB','a_text_KiB','b_text_KiB','a_cd_ops','b_cd_ops','a_other_ops','b_other_ops','a_other_KiB','b_other_KiB'])
for key,x in a.items():
    if key not in b:continue
    y=b[key]
    out.writerow([key,x[0],y[0],round(100*(1-y[0]/x[0]),1) if x[0] else '',*sum(zip(x[1:],y[1:]),())])
