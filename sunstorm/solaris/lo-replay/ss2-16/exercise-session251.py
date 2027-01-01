# SPDX-License-Identifier: MPL-2.0
"""Run a fixed functional regression group on one already mounted SS2 desktop.

Each case runs once. A failed child needs a fresh, verified desktop. Keep cold starts, service profiles, crash isolation
and layout timing outside these warm functional runs. Every child verifies
its own backing disk and runs the normal editor and archive checks.
"""
import argparse
from hashlib import sha256
import runpy
import json
from pathlib import Path
import subprocess
import sys
import time

here = Path(__file__).resolve().parent
extensions = dict(writer='odt', calc='ods', draw='odg')


def plan(app):
    if app=='writer':
        yield 'return-scroll', 'writer-return', ['--scroll','--park','page']
    yield 'popup', 'palette', [app]
    # Exercise the active native controls before longer formatting groups.
    if app == 'writer':
        yield 'character', 'font-effects', ['--reset']
        yield 'large', 'large-writer', []
    if app in ('writer','calc'):
        yield 'selectors', 'toolbar-choice', [app]
    yield 'save', 'query-save', [app, 'save']
    yield 'discard', 'query-save', [app, 'discard']
    yield 'document', 'documents', [app, '--toolbar-keys']
    yield 'files','file-io',[app]
    yield 'history','history',[app]
    if app == 'draw':
        yield 'shape-menu','history',[app,'--edit-menu']
        yield 'effects', 'draw-effects', []
        yield 'layers', 'draw-order', []
        for bar in ('toolbar','drawingobjectbar'):
            yield 'paint-'+bar, 'draw-paint', [bar]
    else:
        yield 'clipboard', 'clipboard', ['--app',app]
        yield 'clipboard-menu', 'clipboard', ['--app',app,'--edit-menu']
        yield 'format', 'format', [app]
        yield 'reverse', 'reverse', [app]
        yield 'drag', 'format-menu', [app, '--gesture', 'drag', '--effects']
        yield 'mnemonic', 'format-menu', [app, '--gesture', 'mnemonic']
    if app=='writer':
        yield 'font-choices','font-choices',[]
    yield 'headings','headings',[app]
    yield 'cascades','cascades',[app]
    yield 'views','views',[app]
    # Last only. This leaves an unsaved document on workspace Three.
    yield 'front-panel', 'front-panel', [app,'--workspace-three','--choosers']


def verify_format(folder,app,case):
    # Do not grant a whole group on the strength of the actions reached
    # before an inadvertently shortened loop. Reconcile both passes.
    menu=runpy.run_path(str(here/'exercise-format-menu251.py'))
    fmt=menu['fmt']
    toolbar=case=='format'
    commands=fmt['plan'](app) if toolbar else menu['plan'](app,case=='drag')
    extension='.'+extensions[app]
    data=(folder/('saved'+extension)).read_bytes()
    digest=sha256(data).hexdigest()
    rows=fmt['effects'](app,data,commands=commands,
                        extra=None if toolbar else menu['MenuFormatting'].extra_properties)
    detail=json.loads((folder/'format.json').read_text())
    if (detail['app']!=app or detail['sha256']!=digest or
            detail['effects']!={str(i):effects for i,effects in rows.items()}):
        raise ValueError('different saved formatting evidence')
    events=[json.loads(line) for line in (folder/'observations.jsonl').read_text().splitlines()]
    if app=='calc' and case=='drag':
        menu['verify_numbers'](folder,{i:(None,'drag-'+commands[i]+'-'+str(301+i))
                                       for i in rows},commands)
    source=f'modules/s{app}/'+('toolbar/'+fmt['bars'][app]+'.xml' if toolbar else 'menubar/menubar.xml')
    if len(events)!=len(rows):
        raise ValueError('incomplete formatting sequence')
    for event,(i,seen) in zip(events,rows.items()):
        cmd=commands[i]
        target=cmd if toolbar else menu['alias'].get(cmd,cmd)
        name=('' if toolbar else case+'-')+cmd+'-'+str(301+i)
        if (seen!=[cmd] or event['case']!=name or event['command']!='.uno:'+target or
                event['app']!=app or event['package']!=detail['package'] or
                event['control'].rsplit('#',1)[0]!=source or event['outcome']!='effect' or
                event['observed']!=cmd or event['expected']!=cmd or
                any(event['artifacts'].get(stage+extension)!=digest for stage in ('saved','returned'))):
            raise ValueError(('unverified formatting event',name))
        if not toolbar and any(name+suffix+'.png' not in event['artifacts']
                               for suffix in ('-parent','-cascade')):
            raise ValueError(('missing submenu frames',name))
        if cmd=='NumberFormatStandard' and name+'-general.png' not in event['artifacts']:
            raise ValueError('unverified General setup')


def verify(folder, app, case):
    # Child exit status covers the semantic assertions. Require the
    # corresponding artifacts too. Individual credit stays in the ledger.
    ext = '.' + extensions[app]
    if case=='front-panel':
        restored=json.loads((folder/'front-panel.json').read_text())
        if (restored['app']!=app or restored['restored']!=
            {'writer':'two paragraphs','calc':'21 and formula 42','draw':'rectangle'}[app]):
            raise ValueError('wrong restored document')
        for name in ('drawer','launched','minimized','restored'):
            if not (folder/(name+'.png')).stat().st_size:
                raise ValueError('missing CDE evidence: '+name)
        log=folder.parent/'choosers/observations.jsonl'
        events=[json.loads(line) for line in log.read_text().splitlines()]
        expected=[]
        for i in ('1','2'):
            for verb in ('open','save','save-as'):
                name=verb+i
                if verb=='save-as':
                    expected.append((name+'-open','effect'))
                expected.extend(((name,'effect'),(name+'-cancel','cancelled')))
        inventory=folder.parent.parent/'controls.jsonl'
        entries=[json.loads(line) for line in inventory.read_text().splitlines()]
        source=f'modules/s{app}/menubar/menubar.xml'
        button,=[r['control'] for r in entries if r['control'].rsplit('#',1)[0]==
                 'fps/ui/explorerfiledialog.ui' and r['kind']=='GtkButton' and r['detail']=='cancel']
        command=runpy.run_path(str(here/'exercise-chooser251.py'))['commands'][app]
        for key,cmd in [('open',command),('save','.uno:Save'),('save-as','.uno:SaveAs')]:
            name='file-'+key
            expected.extend(((name,'effect'),(name+'-cancel','cancelled')))
            item,=[r for r in entries if r['control'].rsplit('#',1)[0]==source and
                   r['parents']==['.uno:PickList'] and r['command']==cmd]
            action,cancel=events[len(expected)-2:len(expected)]
            verb='Open' if key=='open' else 'Save'
            if (action['control']!=item['control'] or action['command']!=cmd or
                    action['observed']!=verb+' chooser with Cancel' or action['expected']!=action['observed'] or
                    name+'-menu.png' not in action['artifacts'] or
                    cancel['control']!=button or
                    cancel['expected']!=cancel['observed'] or cancel['observed']!='untitled '+restored['restored']):
                raise ValueError('unverified File menu command or cancellation')
        if ([(e['case'],e['outcome']) for e in events]!=expected or
            any(e['app']!=app or e['package']!=restored['package'] for e in events)):
            raise ValueError('missing or inconsistent Open/Save chooser evidence')
        return
    if case=='return-scroll':
        timing = json.loads((folder/'timing.json').read_text())
        if not timing['scroll'] or timing['pointer']!='page' or not timing['observations']:
            raise ValueError('missing scroll and Return evidence')
        runpy.run_path(str(here/'exercise-documents251.py'))['verify'](
            'writer',(folder/'saved.odt').read_bytes())
        return
    if case=='large':
        detail = json.loads((folder/'large-writer.json').read_text())
        if (detail['paragraphs']!=1106 or not detail['observation_seconds'] or
                detail['saved']!=sha256((folder/'saved.odt').read_bytes()).hexdigest()):
            raise ValueError('missing or inconsistent large Writer evidence')
    elif not (folder/'observations.jsonl').read_text().strip():
        raise ValueError('missing control evidence')
    if case in ('clipboard','clipboard-menu','shape-menu'):
        events=[json.loads(s) for s in (folder/'observations.jsonl').read_text().splitlines()]
        source=f'modules/s{app}/'+('toolbar/standardbar.xml' if case=='clipboard' else 'menubar/menubar.xml')
        def need(name,cmd,want):
            matches=[e for e in events if e['case']==name]
            if len(matches)!=1:
                raise ValueError(('missing or duplicated exercise',name))
            e=matches[0]
            if (e['app']!=app or e['command']!='.uno:'+cmd or e['outcome']!='effect'
                    or e['observed']!=want or e['expected']!=want or
                    e['control'].rsplit('#',1)[0]!=source):
                raise ValueError(('unverified action',name))
        if case=='shape-menu':
            for i in (1,2):
                need('rectangle'+str(i)+'-all','SelectAll','eight selection handles')
        elif case=='clipboard-menu':
            if app=='calc':
                need('data-area','SelectAll','selected A1:A2')
            need('all','SelectAll','selected entire fixture')
        if app=='calc':
            for start,end in ((2,3),(3,2)):
                for cmd in ('Cut','Paste'):
                    need(f'move-A{start}-'+cmd.lower(),cmd,'42 in A'+str(end))
            runpy.run_path(str(here/'exercise-clipboard251.py'))['Clipboard'].verify_saved(
                app,(folder/'saved.ods').read_bytes())
    if case in ('format','drag','mnemonic'):
        verify_format(folder,app,case)
    if case=='files':
        result=json.loads((folder/'files.json').read_text())
        events=[json.loads(s) for s in (folder/'observations.jsonl').read_text().splitlines()]
        routes=['draw-insert'] if app=='draw' else []
        routes+=['choose-save','choose-save-accept','choose-open','choose-open-accept']
        saved=(folder/('saved'+ext)).read_bytes()
        if (result['app']!=app or result['sha256']!=sha256(saved).hexdigest()
                or result['content']!=runpy.run_path(str(here/'exercise-documents251.py'))['verify'](app,saved)
                or [e['case'] for e in events]!=routes
                or any(e['outcome']!='effect' or e['package']!=result['package'] or
                       e['app']!=app for e in events)):
            raise ValueError('incomplete file chooser round trip')
        inventory=folder.parent.parent/'controls.jsonl'
        records=map(json.loads,inventory.read_text().splitlines())
        buttons=[e['control'] for e in records if e['control'].rsplit('#',1)[0]=='fps/ui/explorerfiledialog.ui'
                 and e['kind']=='GtkButton' and e['detail']=='open']
        for event,name in zip(events[-3::2],('saved','returned')):
            if (buttons!=[event['control']] or
                    event['artifacts'].get(name+ext)!=result['sha256']):
                raise ValueError('unverified dialog button archive')
    if case=='font-choices':
        events=[json.loads(s) for s in (folder/'observations.jsonl').read_text().splitlines()]
        expected=[(name+'-'+str(cycle),'cancelled') for cycle in (1,2)
                  for name in ('cbWestStyle','cbWestSize','cbWestLanguage')]
        if (app!='writer' or [(e['case'],e['outcome']) for e in events]!=
                [('font','effect')]+expected+[('font-cancel','cancelled'),('save','effect')] or
                any(e['case']+'-restored.png' not in e['artifacts'] for e in events[1:7])):
            raise ValueError('incomplete font choice cancellations')
    if case=='views':
        tool=runpy.run_path(str(here/'exercise-views251.py'))
        inventory=folder.parent.parent/'controls.jsonl'
        entries=list(map(json.loads,inventory.read_text().splitlines()))
        controls=tool['audit'](folder,app,entries)
        events=list(map(json.loads,(folder/'observations.jsonl').read_text().splitlines()))
        views=[e for e in events if e['case'].startswith('view-')]
        if len(views)!=len(controls):
            raise ValueError('incomplete View actions')
        for event,(cmd,entry) in zip(views,controls.items()):
            if (event['case']!='view-'+cmd or event['command']!=entry['command'] or
                    event['control']!=entry['control'] or event['app']!=app or
                    event['outcome']!='effect' or event['observed']!=event['expected'] or
                    set(event['frames'])!={cmd+'-before.png',cmd+'-hidden.png'} or
                    set(event['artifacts'])!=set(tool['artifacts'](cmd))):
                raise ValueError(('unverified View action',cmd))
        strip=tool['navigation']['results'](folder,app,entries)
        nav=[e for e in events if e['case'].startswith('strip-')]
        if len(nav)!=len(strip):
            raise ValueError('incomplete navigation strip observations')
        for event,(row,outcome,expected,before,after,proof) in zip(nav,strip):
            if (event['control']!=row['control'] or event['case']!='strip-'+row['detail'] or
                    event['app']!=app or event['outcome']!=outcome or event['expected']!=expected or
                    event['observed']!=expected or set(event['frames'])!={before,after} or
                    set(event.get('artifacts',{}))!=set(proof)):
                raise ValueError(('unverified navigation action',row['detail']))
    if case=='cascades':
        tool=runpy.run_path(str(here/'exercise-cascades251.py'))
        inventory=folder.parent.parent/'controls.jsonl'
        entries=list(map(json.loads,inventory.read_text().splitlines()))
        results=tool['audit'](folder,app,entries)
        if results!=json.loads((folder/'cascades.json').read_text()) or any('error' in r for r in results):
            raise ValueError('unverified submenu rendering')
        expected=[(r['control'],r['case']) for r in results if 'control' in r]
        events=list(map(json.loads,(folder/'observations.jsonl').read_text().splitlines()))
        menus=[e for e in events if e['case'].startswith('scan-')]
        if ([(e['control'],e['case']) for e in menus]!=expected
            or any(e['outcome']!='effect' or e['app']!=app or
                   e['expected']!=e['observed'] or
                   e['case']+'.png' not in e['frames'] or
                   not {'menus.trace','cascades.json'}<=e['artifacts'].keys() for e in menus)):
            raise ValueError('missing or inconsistent submenu evidence')
    if case=='headings':
        commands=runpy.run_path(str(here/'exercise-headings251.py'))['commands'](app)
        events=[json.loads(s) for s in (folder/'observations.jsonl').read_text().splitlines()]
        inventory=folder.parent.parent/'controls.jsonl'
        probe=runpy.run_path(str(here/'menu-observations251.py'))
        survey=probe['survey'](map(json.loads,inventory.read_text().splitlines()),app,
                               (folder/'menus.trace').read_bytes(),commands)
        if survey['missing'] or json.loads((folder/'menus.json').read_text())!=survey:
            raise ValueError('inconsistent private menu inventory')
        actions=['.uno:BasicShapes.rectangle'] if app=='draw' else []
        if ([(e['command'],e['outcome']) for e in events]!=[(c,'effect') for c in commands+actions+['.uno:Save']]
                or any(e['app']!=app for e in events)
                or any(e['case']+'-restored.png' not in e['artifacts'] for e in events[:len(commands)])):
            raise ValueError('missing main menu effects or restoration')
    if case == 'discard':
        if not (folder/('discard'+ext)).stat().st_size:
            raise ValueError('missing discarded fixture')
        return
    source = 'save' if case == 'save' else 'saved'
    data = (folder/(source+ext)).read_bytes()
    if not data or data != (folder/('returned'+ext)).read_bytes():
        raise ValueError('changed or missing returned document')


def run(vm, app, output, icons, inventory, receipt, fixture=None):
    cases = list(plan(app))
    identity = json.loads(json.dumps(dict(app=app,cases=cases,
        receipt=sha256(receipt.read_bytes()).hexdigest(),
        inventory=sha256(inventory.read_bytes()).hexdigest())))
    start_at=0
    record=output/'session.jsonl'
    if output.exists():
        saved=json.loads((output/'plan.json').read_text())
        previous=saved.pop('vm')
        if saved!=identity:
            raise ValueError('case plan or installation changed between desktops')
        entries=[json.loads(line) for line in record.read_text().splitlines()]
        terminals=[r for r in entries if 'returned' in r or 'error' in r]
        starts=[r for r in entries if 'started' in r]
        start_at=len(terminals)
        if (not 0<start_at<len(cases) or not entries[-1].get('continue_clean')
            or [r['case'] for r in starts]!=[c[0] for c in cases[:start_at]]
            or [r['case'] for r in terminals]!=[r['case'] for r in starts]
            or previous==str(vm) or any(r['vm']==str(vm) for r in starts)
            or Path(starts[-1]['vm']).exists()):
            raise ValueError('refusing repeated case or stale guest')
    else:
        output.mkdir()
        (output/'plan.json').write_text(json.dumps(dict(identity,vm=str(vm)))+'\n')
    with record.open('a' if start_at else 'x') as log:
        for index,(case,script,options) in enumerate(cases[start_at:],start_at):
            folder = output/case
            command = [sys.executable, '-IBu', here/('exercise-'+script+'251.py'),
                       vm, *options, folder, icons, inventory, receipt]
            if case=='front-panel':
                command.insert(-3,receipt.parent/'package/tree')
            start = time.monotonic()
            print(json.dumps(dict(case=case, started=time.time(), vm=str(vm))), file=log, flush=True)
            print(app, case, flush=True)
            try:
                # Document-only checks have no control events. Validate the
                # same installation and backing disk before sending input.
                if index==start_at or case in ('return-scroll','large'):
                    evidence=runpy.run_path(str(here/'control-results251.py'))['Evidence']
                    proof=evidence(folder,inventory,vm,app,receipt)
                    print(json.dumps(dict(case=case,package=proof.package,inventory=proof.inventory)),
                          file=log,flush=True)
                if case in ('return-scroll','large'):
                    command = command[:3] + [vm,folder,icons,*options]
                    if case=='large':
                        if fixture is None:
                            raise ValueError('missing heavy Writer fixture')
                        command.append(fixture)
                with (output/(case+'.log')).open('xb') as stream:
                    child=subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
                if child.returncode:
                    more=index+1<len(cases)
                    print(json.dumps(dict(case=case,seconds=time.monotonic()-start,
                        error=f'{script} exited {child.returncode}',continue_clean=more)),
                        file=log,flush=True)
                    # The parent retains the failure even if all later cases pass.
                    raise SystemExit(75 if more else 1)
                verify(folder, app, case)
            except Exception as error:
                print(json.dumps(dict(case=case, seconds=time.monotonic()-start,
                                      error=str(error))), file=log, flush=True)
                raise
            print(json.dumps(dict(case=case, seconds=time.monotonic()-start,
                                  returned=True)), file=log, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm', type=Path)
    parser.add_argument('app', choices=extensions)
    for name in ('output', 'icons', 'inventory', 'receipt'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--fixture',type=Path)
    run(**vars(parser.parse_args()))
