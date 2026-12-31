# SPDX-License-Identifier: MPL-2.0
"""Recheck the complete six-case Save Document matrix on one SS2 installation."""
import argparse
from contextlib import redirect_stdout
from pathlib import Path
import runpy
from tempfile import TemporaryFile

from PIL import Image

here=Path(__file__).resolve().parent
query=runpy.run_path(str(here/'exercise-query-save251.py'))
ledger=runpy.run_path(str(here/'control-results251.py'))
docs=query['docs']


def verify(inventory,package,folders):
    logs=[folder/'observations.jsonl' for folder in folders]
    manifest=package/'SHA256SUMS'
    # Identical Cancel screenshots can precede different final buttons.
    # Validate duplicates within each run. The combined ledger still
    # deduplicates identical observations across runs for coverage.
    for log in logs:
        with TemporaryFile(mode='w+') as stream,redirect_stdout(stream):
            ledger['report'](inventory,manifest,[log])
    buttons={r['control']:r['detail'] for r in ledger['rows'](inventory)
             if r['control'].rsplit('#',1)[0]==query['source']}
    pending={(app,action) for app in docs['exts'] for action in ('save','discard')}
    for log in logs:
        events=[e for e in ledger['rows'](log) if e['control'] in buttons]
        if len(events)!=3:
            raise ValueError(('wrong response count',log))
        app=events[0]['app']
        action=buttons[events[-1]['control']]
        if (app,action) not in pending:
            raise ValueError(('duplicate or unexpected case',app,action))
        pending.remove((app,action))
        desk=object.__new__(query['Query'])
        desk.app=app
        ext=docs['exts'][app]
        blank=package/'tree'/('blank.'+ext)
        if ledger['digest'](blank)+'  '+blank.name not in manifest.read_text().splitlines():
            raise ValueError('unverified blank document')
        desk.blank=blank.read_bytes()
        desk.expected={'writer':'two paragraphs','draw':'rectangle','calc':'21 and formula 42'}[app]
        for event,case in zip(events,('cancel1','cancel2',action),strict=True):
            cancel=case.startswith('cancel')
            button='cancel' if cancel else action
            if (event['case']!=case or event['app']!=app or buttons[event['control']]!=button
                    or event['outcome']!=('cancelled' if cancel else 'effect')):
                raise ValueError(('unexpected dialog result',log,case))
            for suffix,group in [('prompt','frames'),('target','artifacts')]:
                name=case+'-'+suffix+'.png'
                if name not in event[group]:
                    raise ValueError(('missing frame',name))
                with Image.open(log.parent/name) as frame:
                    query['locate'](frame.convert('RGB'))
            if cancel:
                with Image.open(log.parent/(case+'-retained.png')) as frame:
                    if desk.show_content(frame.convert('RGB'))!=desk.expected:
                        raise ValueError(('lost edit',app,case))
        names=[action+'.'+ext]
        if action=='save':
            names.append('returned.'+ext)
        if not set(names).issubset(events[-1]['artifacts']):
            raise ValueError(('unbound document evidence',app,action))
        data=(log.parent/names[0]).read_bytes()
        desk.verify_return(action,data)
        if action=='save':
            if data!=(log.parent/('returned.'+ext)).read_bytes():
                raise ValueError(('archive changed',app))
            paint=log.parent/'reopen-paint.png'
            with Image.open(paint if paint.exists() else log.parent/'reopen-ready.png') as frame:
                if desk.show_content(frame.convert('RGB'))!=desk.expected:
                    raise ValueError(('lost edit on reopen',app))
        print(app,'cancel twice then',action,'verified')
    if pending:
        raise ValueError(('untested dialog combinations',sorted(pending)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory',type=Path)
    parser.add_argument('package',type=Path)
    parser.add_argument('folders',nargs=6,type=Path)
    verify(**vars(parser.parse_args()))
