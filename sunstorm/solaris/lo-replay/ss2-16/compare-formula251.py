"""Compare function hint rendering and captured process counters in paired GX runs."""
from pathlib import Path
from PIL import Image,ImageChops
import re,sys
a,b,*options=sys.argv[1:]
assert options in ([],['--both-deferred'])
shots=Path('../ss2-ui64')
for tag in [a,b]:
    log=(shots/(tag+'.log')).read_text().splitlines()
    events=[re.fullmatch(r'formula251 names=(\d+) signatures=(\d+)',line) for line in log]
    rows=[tuple(map(int,m.groups())) for m in events if m]
    assert len(rows)==3 and len(set(rows))==1,rows
    names,sigs=rows[0]
    assert names>0 and (sigs>0 if tag==a and not options else sigs==0)
    if tag==a:
        count=names
    else:
        assert names==count
    if sigs:
        assert len(log)==3
    else:
        assert len(log)==5 and log[2]==log[4]=='formula251 signature generated count=1'
    samples=[list(map(int,row.split())) for row in (Path('../ss2-ui32')/(tag+'-strip-calc-test.txt')).read_text().splitlines()[1:]]
    print(tag,names,sigs,'peak heap KiB',max(x[3] for x in samples),'peak RSS KiB',max(x[1] for x in samples),'CPU ms',sum(samples[-1][4:6]),'major',samples[-1][7])
for step in ('simple','name1','hint1','result1','name2','hint2','result2','saved'):
    left,right=[Image.open(shots/(tag+'-'+step+'.png')).convert('RGB') for tag in (a,b)]
    delta=ImageChops.difference(left,right)
    print(step,delta.getbbox())
    if step.startswith(('hint','name')):
        # Compare the popup region separately from the blinking caret.
        area=(84,180,460,305)
        assert delta.crop(area).getbbox() is None
