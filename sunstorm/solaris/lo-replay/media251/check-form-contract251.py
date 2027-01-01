# SPDX-License-Identifier: MPL-2.0
"""Check the actual stage policy against partial and mixed form exports."""
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
stage = runpy.run_path(str(here/'stage-integrated251.py'))
check = stage['verify_motif_pair']
current = stage['nested_api'] | stage['measurement_api'] | stage['capture_api']
prior = (current - stage['current_forms']) | stage['previous_forms']
assert stage['current_forms'] == {'sst251_form_v33', 'sst251_begin_form_v33'}
assert stage['previous_forms'] == {'sst251_form_v32', 'sst251_begin_form_v32'}
for name in stage['current_forms']:
    for file, token in [('owned251.hxx', 'dlsym(plugin(),"'+name+'")'),
                        ('native-form251.inc', ' '+name+'(')]:
        if token not in (here/file).read_text():
            raise ValueError((file,token))
variants = [current,prior,prior|current]
for name in stage['current_forms']:
    variants.extend([current-{name}, (current-{name})|{name.replace('v33','v32')}])
for exports in variants:
    for requests in variants:
        blob = b''.join(n.encode('ascii')+bytes(1) for n in sorted(requests))
        try:
            check(exports,blob,True)
        except ValueError as error:
            if exports==requests==current or 'mixed Motif' not in str(error):
                raise
        else:
            if exports!=current or requests!=current:
                raise AssertionError(('unmatched form interfaces accepted',exports,requests))

interfaces = ('sst251_ui_v2','sst251_ui_v3','sst251_ui_v4')
sets = [{name for bit,name in enumerate(interfaces) if mask & (1<<bit)} for mask in range(8)]
for forms,version in ((current,'sst251_ui_v4'),(prior,'sst251_ui_v2')):
    for exported in sets:
        for requested in sets:
            payload = b''.join(n.encode('ascii')+bytes(1) for n in requested)
            try:
                stage['verify_toolbar_pair'](forms|exported,payload)
            except ValueError:
                assert exported != {version} or requested != {version}
            else:
                assert exported == requested == {version}
