"""Group completed provider loads by enclosing scheduler task on the same thread."""
import sys
from collections import defaultdict
from pathlib import Path

def report(lines):
    stack=defaultdict(list)
    requests=defaultdict(list)
    for line in lines:
        if not line.startswith("event251 "):
            continue
        marker,stamp,thread,action,name=line.rstrip().split(' ',4)
        tick=int(stamp)
        if name=='[limit]':
            raise ValueError('trace truncated')
        if action=='task':
            stack[thread].append(name)
        elif action=='return':
            stack[thread].pop()
        elif action=='request':
            context=stack[thread][-1] if stack[thread] else '(outside scheduler)'
            requests[thread,name].append((tick,context))
        elif action=='loaded':
            start,context=requests[thread,name].pop()
            yield start,thread,context,name,(tick-start)%2**32
        else:
            raise ValueError(action)
    if any(stack.values()) or any(requests.values()):
        raise ValueError("unfinished task or provider request")

if __name__=='__main__':
    rows=list(report(Path(sys.argv[1]).read_text(errors='replace').splitlines()))
    print('tick_ms','thread','task','implementation','elapsed_ms',sep='\t')
    for row in sorted(rows):
        print(*row,sep='\t')
