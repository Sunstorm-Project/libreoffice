# SPDX-License-Identifier: MPL-2.0
"""Join a verified control-results ledger to an actual editor frame.
Never count a presented icon as a click or a successful action.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy
import sys

from PIL import Image

here=Path(__file__).resolve().parent
ledger=runpy.run_path(str(here/'control-results251.py'))
live=runpy.run_path(str(here/'live-toolbar251.py'))


def reconcile(app,inventory,manifest,report,frame,icons):
    package=ledger['digest'](manifest)
    catalogue=ledger['digest'](inventory)
    capture=ledger['digest'](frame)
    bound=False
    installed={}
    for item,row in zip(ledger['rows'](inventory),ledger['rows'](report),strict=True):
        events=row.pop('observations')
        if item!=row:
            raise ValueError('ledger differs from installed inventory')
        for event in events:
            if (event['package']!=package or event['inventory']!=catalogue
                    or event['control']!=item['control'] or event['command']!=item['command']
                    or item['app'] not in (event['app'],'shared')):
                raise ValueError('observation belongs to a different build or control')
            if event['app']==app and event['frames'].get(frame.name)==capture:
                bound=True
        if item['app']==app and item['area']=='toolbar' and item['detail']=='native':
            key=item['control'].rsplit('#',1)[0],item['command']
            if key in installed:
                raise ValueError(('ambiguous toolbar occurrence',key))
            installed[key]=item,events
    if not bound:
        raise ValueError('frame not recorded for this editor and package')
    with Image.open(frame) as image:
        found=list(live['locate'](image,icons,app))
    keys=[(r['source'],r['command']) for r in found]
    if len(keys)!=len(installed) or set(keys)!=installed.keys():
        raise ValueError('compiled and installed toolbar occurrences differ')
    points=Counter(tuple(p) for r in found for p in r['centers'])
    for k,r in zip(keys,found):
        item,events=installed[k]
        pts=r['centers']
        identified=len(pts)==1 and points[tuple(pts[0])]==1
        yield dict(app=app,control=item['control'],command=item['command'],
                   center=pts[0] if identified else None,
                   outcomes=dict(Counter(e['outcome'] for e in events)),
                   cases=[e['case'] for e in events],capture=capture,package=package)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app',choices=('writer','calc','draw'))
    for name in ('inventory','manifest','report','frame','icons'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    records=list(reconcile(**vars(args)))
    for item in records:
        print(json.dumps(item))
    print(args.app,'installed native',len(records),'located',sum(bool(r['center']) for r in records),
          'with recorded effects',sum('effect' in r['outcomes'] for r in records),
          'with unresolved or past failures',sum(bool({'failed','blocked'} & r['outcomes'].keys())
                                                for r in records),file=sys.stderr)
    if not records or any(not r['center'] for r in records):
        sys.exit('incomplete toolbar frame')
