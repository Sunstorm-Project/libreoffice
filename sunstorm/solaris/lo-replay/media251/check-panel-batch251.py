# SPDX-License-Identifier: MPL-2.0
"""Replay display generation, object routing and the permitted SDK import on the host."""
import copy
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'panel-batch251.py'))
stage = runpy.run_path(str(here/'stage-integrated251.py'))
image,contract = stage['audit']['Image'],stage['motif_contract']
root,listing,display,original,assets = map(lambda p:Path(p).resolve(strict=True),sys.argv[1:])
name = ops['plugin']
baseline = root/'inputs508/native'/name
assert ops['digest'](baseline)==ops['old']
assert ops['digest'](assets/'icons251.h')==ops['icons']
assert (assets/'toolbar251.hxx').read_bytes()==(here/'toolbar251.hxx').read_bytes()
paths = ops['inventory'](listing)
with tempfile.TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    subprocess.run([sys.executable,'-IB',here/'native-gen251.py','--display',display],
                   cwd=tmp,check=True)
    expected = runpy.run_path(str(here/'display-colors251.py'))['transform'](original.read_text())
    assert (tmp/'native-saldisp.cxx').read_text()==expected
    assert len(list(tmp.iterdir()))==1
    for bad in (paths[:-1], paths+[paths[0]], [p.with_name('fill-widget251.o')
                if p.name=='fresh.o' else p for p in paths]):
        f = tmp/'list'
        f.write_text('\n'.join(map(str,bad)))
        try:
            ops['inventory'](f)
        except ValueError:
            continue
        raise AssertionError('accepted bad object list')
sdk = [root/'toolchain/openwin/lib',root/'toolchain/dt/lib']
old = image(root/'inputs508/runtime/fonts/shared'/name)
panel = image(baseline)
contract(old,panel,sdk)
trial = copy.copy(panel)
trial.refs = (panel.refs - stage['panel_removed']) | {'XFreeColors','XChangeWindowAttributes','XtCreateWidget','XtGetValues','XmCreateSeparator','XmListAddItemsUnselected'}
previous = panel.defs | stage['measurement_api']
trial.defs = previous | {'sst251_canvas_capture_v1'}
contract(panel,trial,sdk)
contract(old,trial,sdk)
for extra,dirs in [(set(),[]),(set(),sdk[:1]),({'XUnexpected251'},sdk),({'_ZNK4Menu11GetItemTextEt'},sdk)]:
    trial.refs = (panel.refs - stage['panel_removed']) | {'XFreeColors','XChangeWindowAttributes','XtCreateWidget','XtGetValues','XmCreateSeparator','XmListAddItemsUnselected'} | extra
    try:
        contract(old,trial,dirs)
    except ValueError as error:
        assert 'unexpected Motif imports' in str(error)
    else:
        raise AssertionError('accepted wrong plugin dependency')
print('Matched generated X11 source, 33-object list, icon assets and 508 baseline. Checked simulated SDK import.')

def names(symbols):
    return b''.join(n.encode('ascii')+b'\0' for n in sorted(symbols))

nested = copy.copy(trial)
nested.defs = (trial.defs-stage['flat_commands']) | stage['nested_commands']
nested.refs = (panel.refs-stage['panel_removed']) | stage['toolbar_imports']
contract(panel,nested,sdk)
contract(old,nested,sdk)
for exports in (panel.defs,previous,trial.defs,nested.defs):
    for requests in (panel.defs,previous,trial.defs,nested.defs):
        try:
            stage['verify_motif_pair'](exports,names(requests),True)
        except ValueError:
            assert exports!=requests
        else:
            assert exports==requests
prior=(nested.defs-stage['current_forms']) | stage['previous_forms']
for exports,requests in ((prior,nested.defs),(nested.defs,prior),
                         (nested.defs|prior,nested.defs),(nested.defs,nested.defs|prior)):
    try:
        stage['verify_motif_pair'](exports,names(requests),True)
    except ValueError as error:
        assert 'mixed Motif' in str(error)
    else:
        raise AssertionError('accepted different Motif form generations')
bad=copy.copy(trial)
bad.refs=(panel.refs-stage["panel_removed"])|stage["toolbar_imports"]
bad.defs=trial.defs|{'sst251_unexpected'}
try:
    contract(panel,bad,sdk)
except ValueError as e:
    assert 'unexpected Motif export change' in str(e)
else:
    raise AssertionError('accepted extra Motif export')
