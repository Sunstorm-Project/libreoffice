# SPDX-License-Identifier: MPL-2.0
"""Run a fixed functional regression group on one already mounted SS2 desktop.

No boot, retry or reset. Keep cold starts, service profiles, crash isolation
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
    if app == 'draw':
        yield 'layers', 'draw-order', []
        for bar in ('toolbar','drawingobjectbar'):
            yield 'paint-'+bar, 'draw-paint', [bar]
    else:
        yield 'format', 'format', [app]
        yield 'reverse', 'reverse', [app]
        yield 'drag', 'format-menu', [app, '--gesture', 'drag', '--effects']
        yield 'mnemonic', 'format-menu', [app, '--gesture', 'mnemonic']


def verify(folder, app, case):
    # Child exit status covers the semantic assertions. Require the
    # corresponding artifacts too. Individual credit stays in the ledger.
    ext = '.' + extensions[app]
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
    output.mkdir()
    (output/'plan.json').write_text(json.dumps(dict(app=app, cases=cases, vm=str(vm)))+'\n')
    with (output/'session.jsonl').open('x') as log:
        for case, script, options in cases:
            folder = output/case
            command = [sys.executable, '-IBu', here/('exercise-'+script+'251.py'),
                       vm, *options, folder, icons, inventory, receipt]
            start = time.monotonic()
            print(json.dumps(dict(case=case, started=time.time())), file=log, flush=True)
            print(app, case, flush=True)
            try:
                # Document-only checks have no control events. Validate the
                # same installation and backing disk before sending input.
                if case in ('return-scroll','large'):
                    evidence=runpy.run_path(str(here/'control-results251.py'))['Evidence']
                    proof=evidence(folder,inventory,vm,app,receipt)
                    print(json.dumps(dict(case=case,package=proof.package,inventory=proof.inventory)),
                          file=log,flush=True)
                    command = command[:3] + [vm,folder,icons,*options]
                    if case=='large':
                        if fixture is None:
                            raise ValueError('missing heavy Writer fixture')
                        command.append(fixture)
                with (output/(case+'.log')).open('xb') as stream:
                    subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True)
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
