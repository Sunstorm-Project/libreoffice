"""Run after report-live.py for all Writer experiments."""
import csv
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile

def checkpoints(run):
    folder = Path(str(run))
    log = folder.with_suffix('.txt').read_text().replace(chr(92)+'n', chr(10))
    cpu = [60*int(m)+int(s) for m,s in re.findall(
        r'(\d+):(\d+) /export/\S+/program/live'+str(run), log)]
    ends = [int(n) for n in re.findall(r'sample ([1-9]\d*) rss', log)]
    samples = [line.split() for line in (folder/'timeline').read_text().splitlines()
               if line.startswith('sample ')]
    with (folder/'heap.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==len(cpu)==len(ends)==6
    last, elapsed = -1, 0
    for i,(row,end,t) in enumerate(zip(rows,ends,cpu)):
        window = [s for s in samples if last<int(s[1])<=end]
        assert window and row['misses']=='0'
        if i>=3:
            with ZipFile(folder/(row['stage']+'.odt')) as doc:
                assert doc.testzip() is None and 'Thumbnails/thumbnail.png' not in doc.namelist()
                paragraphs = [''.join(p.itertext()) for p in ElementTree.fromstring(
                    doc.read('content.xml')).iter() if p.tag.endswith('}p')]
                assert paragraphs == ['first'+'x'*(i-3),'second'], paragraphs
        yield dict(run=run,**row,cpu_seconds=t-elapsed,
                   max_sample_heap_KiB=max(int(s[11]) for s in window),
                   max_sample_rss_KiB=max(int(s[3]) for s in window))
        last, elapsed = end,t

if __name__=='__main__':
    rows = [row for run in (46,47,48,49) for row in checkpoints(run)]
    with Path('paired.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    profile = Path('49/profile/user/registrymodifications.xcu')
    settings = ElementTree.parse(profile)
    ns = '{http://openoffice.org/2001/registry}'
    for prop in ['RecentDocsThumbnail','GenerateThumbnail']:
        assert [p.findtext('value') for p in settings.iter('prop') if p.get(ns+'name')==prop]==['false']
    assert 'stage49/blank.odt' in profile.read_text()
    from collections import Counter
    def services(n):
        return Counter(l for l in Path(str(n),'log').read_text().splitlines() if l.startswith('CREATE '))
    assert services(48)==services(49)
