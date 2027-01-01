# SPDX-License-Identifier: MPL-2.0
"""Exercise the integrated driver's real writes and immutable APFS comparisons."""
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace as NS
from unittest.mock import patch

ops = runpy.run_path(str(Path(__file__).with_name('suite-stage251.py')))
stage, program, audit = (ops[k] for k in ('stage','program','audit'))
exe = 'soffice.bin'
key = program/exe


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


def check_ss2_profile():
    policy=runpy.run_path(str(Path(__file__).with_name('motif-profile251.py')))
    template='<oor:items xmlns:oor="http://openoffice.org/2001/registry"></oor:items>'
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'lean-profile.xcu'
        path.write_text(template)
        policy['create'](path)
        combined=path.read_text()
        setting=policy['stationary']
        assert combined.count(setting)==1
        assert policy['ss2_defaults'](combined.replace(setting,''))==combined
        assert 'SetDocumentProperties' in combined and 'WarnGenericVCL' in combined
        for mode in ('0','1','2'):
            reject(lambda:policy['ss2_defaults'](combined.replace('<value>1','<value>'+mode)))
        reject(lambda:policy['ss2_defaults'](template+template))


check_ss2_profile()


def check_service_trees():
    keys = runpy.run_path(str(Path(__file__).with_name('demand-trees251.py')))['services']
    detect = stage['service_trees251']
    compact = sorted(key.removeprefix('org.openoffice.').encode('ascii') for key in keys)
    assert len(compact) == 13
    assert not detect(b'org.openoffice.Office.Writer', keys)
    assert detect(b'\0'.join(key.encode('ascii') for key in keys), keys)
    assert detect(b''.join(compact), keys)
    for key in compact:
        reject(lambda:detect(b''.join(k for k in compact if k != key), keys))


def names(prior, order, current, target, *, cache):
    assert (current/exe).read_bytes()==b'plain' and cache
    target.write_bytes(b'order')


def spelling(old, runs, path):
    assert old.b==b'plain' and runs==b'plain' and path.read_bytes()==b'order'
    return NS(b=b'named')


def bind(out, old, new):
    assert (out/key).read_bytes()==old
    return [(exe,new)]


def scripts(path):
    return {
        'resident-stage251.py':dict(main=exe,Executable=lambda b:NS(b=b),
            prepare=lambda *a,**kw:{exe:b'resident'},verify=lambda root:None,
            targets=lambda image:()),
        'direct-sdk251.py':dict(prepare=lambda out,sdk:bind(out,b'resident',b'direct'),
            resident_clients=lambda out:bind(out,b'direct',b'private')),
        'resident-calls251.py':dict(prepare=lambda root:bind(root.parents[1],b'private',b'calls')),
        'resident-probes251.py':dict(
            place=lambda root,image,order,probe:NS(b=b'plain' if order is None else b'named'),
            streams=lambda root,image:(root/exe).read_bytes()),
        'desktop-names251.py':dict(rebind=names,place=spelling),
        'desktop-lookups251.py':dict(prepare=lambda out,sdk:bind(out,b'named',b'lookups')[0][1]),
        'self-calls251.py':dict(prepare=lambda out,sdk:bind(out,b'lookups',b'preclass')),
        'shared-classes251.py':dict(prepare=lambda out,*args:bind(out,b'preclass',b'shared')),
        'local-classes251.py':dict(prepare=lambda out,sdk:bind(out,b'shared',b'final')),
    }[Path(path).name]


def check_build_pairs():
    providers = runpy.run_path(str(Path(__file__).with_name('provider-stage251.py')))
    check = providers['check_pair']
    reviewed = providers['reviewed']
    for desktop,bundle in reviewed.items():
        check(desktop,bundle)
        reject(lambda:check(desktop,'0'*64))
        for index in range(len(desktop)):
            damaged = desktop[:index]+('0'*64,)+desktop[index+1:]
            reject(lambda:check(damaged,bundle))
        for other in reviewed:
            if other==desktop:
                continue
            # Different UI kits may share byte-identical provider builds.
            if reviewed[other] == bundle:
                check(other,bundle)
            else:
                reject(lambda:check(other,bundle))
            for index,value in enumerate(other):
                mixed = desktop[:index]+(value,)+desktop[index+1:]
                if reviewed.get(mixed) == bundle:
                    check(mixed,bundle)
                else:
                    reject(lambda:check(mixed,bundle))


check_service_trees()
check_build_pairs()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    args = NS(direct_registrations=True,private_tables=True,relative_runs=True,resident_core=True,
              class_runtime=True,shared_streams=True,constant_xml=True,feature_tables=True,metadata_slots=True,
              script_runs=True,model_flags=True,direct_sdk=True,self_calls=True,desktop_name_order=root/'previous',
              desktop_probe_reference=None,desktop_addresses=False,bound_layout=False,
              support_index=False,service_bindings=False,desktop_lookups=True,shared_classes=True,
              local_classes=True,desktop_records=True,service_reads=True,sdk=[])
    capture = ops['Capture'](root,None,args.desktop_name_order,[])
    checked = []
    with patch.object(runpy,'run_path',scripts), \
         patch.dict(audit,check=lambda tree,sdk:checked.append(tree.parent.name)), \
         patch.dict(stage,check_canvas_pair=lambda root,current:None):
        for name,hook in [('ordinary',None),('batch',capture)]:
            out = root/name
            (out/program).mkdir(parents=True)
            (out/key).write_bytes(b'original')
            paths = {key:ops['digest'](out/key)}
            if hook:
                reject(lambda:capture('shared',out,paths))
            stage['link_desktop'](args,out,paths,hook)
            assert (out/key).read_bytes()==b'final' and paths[key]==ops['digest'](out/key)
        assert checked==list(capture.tags)
        reject(lambda:capture('shared',out,paths))
        for tag in capture.tags:
            package = root/tag
            assert (package/'tree'/key).read_bytes()==tag.encode()
            audit['manifest'](package)
        (root/'shared/tree'/key).write_bytes(b'changed')
        reject(lambda:audit['manifest'](root/'shared'))
    print('ordinary and captured assembly, comparison order, private writes and tamper detection passed')
