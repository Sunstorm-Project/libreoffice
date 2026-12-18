"""Compare the first stable screen and the scroll interval for both builds."""
from pathlib import Path
import sys,os
for app in sys.argv[1:]:
    for variant in os.getenv('VARIANTS','hint advised warm drop').split():
        stem='draw-'+variant if app=='draw' else variant+'-scroll-'+app+'-x'
        rows=[list(map(int,l.split())) for l in Path(stem+'.txt').read_text().splitlines()[1:]]
        # Fixed 35-45 guest seconds from first observation. Report spread
        # to flag a window where loading is still taking place.
        interval=[r for r in rows if 35<=r[0]-rows[0][0]<=45]
        assert len(interval)>=7
        early,late=interval[0],interval[-1]
        print(stem,'RSS KiB',min(r[1] for r in interval),max(r[1] for r in interval),
              'heap',late[3],'CPU ms',late[4]+late[5],'faults',late[7],
              'window CPU ms',late[4]+late[5]-early[4]-early[5],
              'window major',late[7]-early[7])
