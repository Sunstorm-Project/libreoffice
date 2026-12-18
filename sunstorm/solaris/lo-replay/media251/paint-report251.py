"""Read the complete serial capture of one SS2 painting experiment.
Pass the ordered workload names after the log, including repeat runs.
Nested libc allocations are reported twice, so do not sum byte counts.
"""
from collections import Counter
from pathlib import Path
import re
import sys

def report(log, workloads):
    captures = re.split(rb'^begin [0-7]+ [^\r\n]+\.vmstat\r?$', log, flags=re.M)
    if len(captures) != len(workloads)+1:
        raise ValueError('Expected one completed vmstat transfer per workload')
    for name, capture in zip(workloads, captures):
        large = []
        paths = Counter()
        for raw in capture.splitlines():
            if raw.startswith(b'large '):
                _, _, _, _, size, caller, *_ = raw.split()
                large.append((int(size),caller.split(b'+')[0]))
            elif raw.startswith(b'paint251 '):
                paths[raw.split()[1].decode('ascii')] += 1
        if not large or not paths:
            raise ValueError('Missing allocation or paint trace for '+name)
        biggest, library = max(large)
        print(name,'max_bytes',biggest,library.decode('ascii'),
              'paired',paths['paired'],'whole',paths['whole'],
              'pixman_over_1MiB',sum(n>1048576 and lib.startswith(b'libpixman')
                                     for n,lib in large))

if __name__ == '__main__':
    report(Path(sys.argv[1]).read_bytes(),sys.argv[2:])
