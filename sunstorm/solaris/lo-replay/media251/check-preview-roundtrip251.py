"""Gate the specific 24-page SS2 round trip using one complete Draw log."""
import re
import sys
from pathlib import Path
from collections import Counter

def require(ok, message):
    if not ok:
        raise SystemExit(message)

lines = Path(sys.argv[1]).read_text(errors='replace').splitlines()
def numbers(pattern):
    return [int(m[1]) for line in lines if (m := re.match(pattern, line))]

pages = numbers(r'^preview251 page=(\d+) ')
require(Counter(pages) == Counter(range(1, 48, 2)), 'Expected one render per fixture page')
writes = numbers(r'^disk251 write=(\d+)$')
reads = numbers(r'^disk251 read=(\d+)$')
require(len(writes) == 24 and min(writes) > 0, 'Missing thumbnail writes')
require(len(reads) >= 17 and min(reads) > 0, 'Missing return reads')
require(not any(line.startswith(('disk251 write-failed', 'cache251 compactor-init'))
                for line in lines), 'Failed disk write or unexpected compressor')
first = numbers(r'^range251 first=(\d+) last=\d+ count=24$')
require(first and first[0] == first[-1] == 0 and max(first) >= 18,
        'Missing 24-page outward and return navigation')
normal = numbers(r'^cache251 op=\w+ normal=(\d+) ')
require(normal and max(normal) == 0, 'Offscreen bitmap data retained')
print('Draw disk round trip passed:',len(pages),'renders,',len(writes),'writes,',len(reads),'reads')
