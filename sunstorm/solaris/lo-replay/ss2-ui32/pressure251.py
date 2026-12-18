"""Report office process counters at first idle and last idle before exit."""
from pathlib import Path
import sys,os
from itertools import groupby
for app in sys.argv[1:]:
    for prefix in os.getenv('PRESSURE_PREFIXES',',commands-').split(','):
        path=Path(prefix+'strip-'+app+'-test.txt')
        rows=[list(map(int,x.split())) for x in path.read_text().splitlines()[1:]]
        # Detect sustained intervals with no major faults and <2% CPU.
        idle=[]
        for _,group in groupby(rows,key=lambda x:x[-1]):
            run=list(group)
            if run[-1][0]-run[0][0]>=10 and sum(run[-1][4:6])-sum(run[0][4:6])<20*(run[-1][0]-run[0][0]):
                idle.append(run)
        print(path,'stable intervals',[(g[0][0]-rows[0][0],g[-1][0]-rows[0][0]) for g in idle])
        assert len(idle)>=2
        for name,row in [('opened',idle[0][0]),('saved',idle[-1][0]),('last',rows[-1])]:
            print(name,'heap KiB',row[3],'CPU ms',sum(row[4:6]),'major',row[-1])
