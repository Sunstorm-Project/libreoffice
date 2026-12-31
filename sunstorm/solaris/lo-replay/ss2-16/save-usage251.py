# SPDX-License-Identifier: MPL-2.0
"""Bracket a single Writer save with its one-second watch251 process samples."""
from pathlib import Path
import json
import re
import sys


def usage(folder):
    data = (folder/'sample-serial.log').read_bytes().replace(b'\r',b'')
    markers = list(map(int,re.findall(rb'(?m)^watch251 (\d+)$',data)))
    _,table = data.split(b'epoch rssKiB virtKiB brkKiB userMs sysMs minor major\n')
    table,tail = table.split(b'samplerend\n')
    rows = [tuple(map(int,line.split())) for line in table.strip().splitlines()]
    if not rows or any(len(row)!=8 for row in rows) or markers!=list(range(1,len(rows)+1)):
        raise ValueError('incomplete or multiple process samples')
    if any(a[0]>=b[0] or any(x>y for x,y in zip(a[4:],b[4:])) for a,b in zip(rows,rows[1:])):
        raise ValueError('process counters reset')
    samples = [json.loads(line) for line in (folder/'save-disk.jsonl').read_text().splitlines()]
    if (samples[0]['stage']!='before' or samples[-1]['stage']!='page-visible'
            or not any(s['stage']=='saving' for s in samples)
            or any(a['watch']>b['watch'] for a,b in zip(samples,samples[1:]))):
        raise ValueError('incomplete save window')
    start,end = samples[0]['watch'],samples[-1]['watch']
    if not 1<=start<end-1<len(rows)-1:
        raise ValueError('unbracketed save')
    for name,i,j in [('inside',start+1,end),('nearest prior',start,end),('outside',start,end+1)]:
        diff = [b-a for a,b in zip(rows[i-1],rows[j-1])]
        print(name,i,j,dict(seconds=diff[0],user_ms=diff[4],system_ms=diff[5],
                            minor=diff[6],major=diff[7],peak_rss_KiB=max(r[1] for r in rows[i-1:j])))


if __name__=='__main__':
    usage(Path(sys.argv[1]))
