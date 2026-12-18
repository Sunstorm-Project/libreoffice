"""Separate repeated Solaris grep dumps using the process directory as identity."""
from pathlib import Path
import re
import sys
source,prefix=sys.argv[1:3]
root=Path(__file__).resolve().parent.parent/'ss2-ui64'
groups={}
seen=set()
current=None
for line in Path(source).read_bytes().splitlines():
    header=re.fullmatch(rb'begin 600 (writer|calc|draw)-test.txt',line)
    if header:
        current=header[1].decode()
        if current in groups: raise ValueError('use one run per app per overlay')
        groups[current]={}
    trace=re.fullmatch(rb'(?:(lo251\.\d+)/log:)?((?:dialog|weld)251 .*)',line)
    if current and trace:
        groups[current].setdefault(trace[1],[]).append(trace[2].decode())
first=None
for app in sys.argv[3:]:
    logs=groups[app]
    if None in logs:
        assert not seen and not first and len(logs)==1
        first=events=logs[None]
    else:
        fresh=set(logs)-seen
        if first:
            # The first grep omitted its filename. Require both logs to match
            # if their responses are indistinguishable.
            matches={key for key in fresh if logs[key]==first}
            assert matches
            fresh.remove(next(iter(matches)))
            first=None
        assert len(fresh)==1, fresh
        events=logs[fresh.pop()]
        seen.update(logs)
    path=root/(prefix+app+'.trace')
    path.write_text(''.join(event+'\n' for event in events))
    print(app,events)
