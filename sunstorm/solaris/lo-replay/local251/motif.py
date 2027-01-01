#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""One offline Motif source and installed-resource checkpoint. Never boots a guest."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
media = here.parent / 'media251'
ss2 = here.parent / 'ss2-16'


def run(source, package, icons, scratch):
    ui = package / 'share/config/soffice.cfg'
    for path in (source/'include/vcl/weld/Widget.hxx', icons/'icons251.h',
                 icons/'toolbar251.json', package/'program/libvclplug_genlo.so',
                 ui/'cui/ui/charnamepage.ui'):
        if not path.is_file():
            raise FileNotFoundError(path)
    env = dict(os.environ, SST251_UI_SOURCE=str(source), SST251_ADAPTERS_ONLY='1',
               TMPDIR=str(scratch))
    results = {}
    def case(name, script, *args, output=None, requires=(), cwd=media):
        missing = [dep for dep in requires if results[dep]['state'] != 'pass']
        if missing:
            results[name] = dict(state='untested', dependencies=missing)
            return
        print(f'Running {name}', file=sys.stderr, flush=True)
        command = [sys.executable, '-IB', script, *args]
        # Preserve compiler diagnostics in the parent log. Reserve stdout
        # for a single machine-readable report, even when fixtures fail.
        if output:
            with output.open('xb') as stream:
                status = subprocess.run(command, cwd=cwd, env=env, stdout=stream).returncode
        else:
            status = subprocess.run(command, cwd=cwd, env=env, stdout=sys.stderr).returncode
        results[name] = dict(state='fail' if status else 'pass', exit=status)

    adapters = scratch/'owned-adapters251.inc'
    controls = scratch/'controls.jsonl'
    coverage = scratch/'resources.json'
    shutil.copyfile(media/'owned251.hxx', scratch/'owned251.hxx')
    case('adapters', media/'owned251.py', scratch)
    case('controls', ss2/'control_inventory251.py', package, icons/'toolbar251.json', output=controls)
    case('resources', media/'motif-coverage251.py', ui, adapters, output=coverage, requires=('adapters',))
    sweep = scratch/'sweep.json'
    catalog = scratch/'extra-tools251.hxx'
    case('toolbar-catalog', ss2/'toolbar-catalog251.py', package, icons, output=catalog)
    if results['toolbar-catalog']['state']=='pass' and catalog.read_bytes()!=(media/'extra-tools251.hxx').read_bytes():
        results['toolbar-catalog'] = dict(state='fail',reason='installed toolbar catalog mismatch')
    case('toolbar-occurrences', here/'check-toolbar-catalog.py', catalog, controls,
         requires=('toolbar-catalog','controls'))
    case('factories', media/'weld-inventory251.py', cwd=scratch, requires=('adapters',))
    case('routing', ss2/'motif-sweep251.py', ui, scratch, icons/'toolbar251.json',
         source, output=sweep, requires=('factories','controls','resources'))
    case('format-effects', ss2/'check-format251.py', controls, requires=('controls',))
    case('popup-callbacks', ss2/'check-palette251.py', package, source, icons/'toolbar251.json')
    case('tab-buttons', media/'check-tab-buttons251.py', adapters, ui, requires=('adapters',))
    case('canvas-capture', media/'check-canvas-capture251.py')
    case('form-index', media/'check-form-index251.py', scratch, ui, requires=('adapters',))
    case('menu-bindings', media/'check-menu-bindings251.py', source, controls, requires=('controls',))
    for name, args in (
            ('form', ()), ('assistant', ()), ('form-contract', ()), ('interim-forms', (source,)), ('nested-panels', (ui,)),
            ('tree-selection', (source, ui, media)), ('tree-cells', ()),
            ('tool-host', ()), ('cascade', (ui,)), ('scroll-input', ()),
            ('window-origin', ()), ('native-paint', ()), ('notebook-layout', ()), ('selector-demand', ()), ('panel-layout', ()), ('panel-events', ()),
            ('icon-upload', (icons, '--all-tools'))):
        case(name, media/f'check-{name}251.py', *args)
    case('combo-options', media/'check-combo-options251.py', source)
    case('metric-display', media/'check-metric-display251.py')
    case('text-color-effects', ss2/'check-text-color251.py')
    case('draw-effects', ss2/'check-draw-effects251.py', controls, requires=('controls',))
    case('navigation-strip', here/'check-strip.py')
    case('scroll-lifetime', here/'check-scroll.py')
    case('private-media', ss2/'check-private-media251.py')
    case('caret-clipping', here/'check-clip.py')
    case('view-controls', ss2/'check-views251.py', controls, requires=('controls',))
    case('submenu-bindings', ss2/'check-cascades251.py', controls, requires=('controls',))
    case('popover-lifetime', here/'check-popover.py')
    case('setup-acks', ss2/'check-install-ufs251.py')
    report = dict(scope='host only', source=str(source), package=str(package),
                  icons=str(icons), checks=results, live_controls_verified=0)
    if results['controls']['state']=='pass':
        occurrences = Counter()
        with controls.open() as stream:
            for line in stream:
                row = json.loads(line)
                occurrences[row['app']+'/'+row['area']] += 1
        report['inventory'] = dict(occurrences)
        report['inventory_sha256'] = hashlib.sha256(controls.read_bytes()).hexdigest()
    if results['routing']['state']=='pass':
        review = json.loads(sweep.read_text())
        report['toolbar_routes'] = review['toolbars']['counts']
        report['toolbar_specialised'] = review['toolbars']['specialised']
        report['factory_count'] = len(review['factories'])
        report['override_count'] = len(review['overrides'])
    if results['resources']['state']=='pass':
        report['static_review'] = json.loads(coverage.read_text())
    if results['adapters']['state']=='pass':
        report['adapters_sha256'] = hashlib.sha256(adapters.read_bytes()).hexdigest()
    print(json.dumps(report, indent=2))
    return int(any(row['state']!='pass' for row in results.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source','package','icons'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='sst-motif-') as folder:
        sys.exit(run(args.source.resolve(), args.package.resolve(), args.icons.resolve(),
                     Path(folder).resolve()))
