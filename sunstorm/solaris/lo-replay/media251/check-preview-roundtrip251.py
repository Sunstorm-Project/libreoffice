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
packed = sys.argv[2:] == ['--runs']
if packed or sys.argv[2:] == ['--indexed']:
    operations = [line for line in lines if line.startswith(('disk251 ', 'indexed251 '))]
    require(len(operations) == 2*(len(writes)+len(reads)), 'Missing compact disk restores')
    sizes = set()
    records = Counter()
    for op,index in zip(operations[::2],operations[1::2]):
        event = re.fullmatch(r'disk251 (?:write|read)=([0-9]+)', op)
        compact = re.fullmatch(r'indexed251 colors=([0-9]+) bytes=([0-9]+)', index)
        require(event and compact, 'Unexpected preview operation order')
        colors,size = map(int,compact.groups())
        data = int(event[1])
        require(0 < colors <= 256, 'Bad color count')
        if packed:
            length = data-4*colors
            require(92 <= length <= 1024 and length%2 == 0, 'Unexpected run storage')
            require(32 <= size-data <= 64, 'Unexpected preview metadata')
            sizes.add(size-data)
            records[size] += 1
        else:
            require(data == 95*123+4*colors, 'Incorrect palette or pixel length')
            require(95*123+1024 <= size <= 16384, 'Unexpected resident preview size')
            sizes.add(size)
    require(len(sizes)==1,'Inconsistent index storage')
    peaks = numbers(r'^cache251 op=[a-z]+ normal=0 precious=([0-9]+) ')
    require(peaks and max(peaks)>0, 'Missing retained bitmap data')
    if packed:
        # Account for variable-sized additions and retirements individually.
        live = Counter()
        previous = 0
        for value in peaks:
            change = value-previous
            previous = value
            if change>0:
                live[change] += 1
                records[change] -= 1
                require(records[change]>=0, 'Unrecorded preview added')
            elif change<0:
                live[-change] -= 1
                require(live[-change]>=0, 'Unrecorded preview removed')
            require(sum(live.values())<=9, 'Oversized preview window')
        require(not any(records.values()), 'Unaccounted preview operations')
    else:
        size = sizes.pop()
        require(all(n % size == 0 for n in peaks) and max(peaks) <= 9*size,
                'Unexpected retained bitmap data')
    print('Indexed preview bytes',sum(writes),'written,',sum(reads),'read, peak',max(peaks))
elif sys.argv[2:]:
    raise SystemExit('Expected LOG [--indexed|--runs]')
print('Draw disk round trip passed:',len(pages),'renders,',len(writes),'writes,',len(reads),'reads')
