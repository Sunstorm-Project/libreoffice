# SPDX-License-Identifier: MPL-2.0
"""Check startup batch transfer and failure handling with a small file fixture."""
from pathlib import Path
import runpy
import tempfile

batch = runpy.run_path(str(Path(__file__).with_name('startup-batch251.py')))
digest = batch['digest']


def write(file, data):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_bytes(data)


def reject(fn, *args):
    try:
        fn(*args)
    except (AssertionError,ValueError,RuntimeError):
        return
    raise AssertionError('unexpected acceptance')


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    inputs = root/'inputs508'
    target = root/'fresh'
    out = root/'batch'
    for folder, keys in batch['coverage']().items():
        manifest = []
        for key in sorted(keys):
            if key not in batch['additions']:
                write(inputs/key,b'prior '+key.name.encode())
            src = out/folder/key
            write(src,b'changed '+key.name.encode())
            manifest.append(f'{digest(src)}  {key}\n')
        write(out/folder/'SHA256SUMS',''.join(manifest).encode())
    for rel in batch['private']['targets']:
        key = Path('libraries' if rel.name=='libsstcalendar.so' else 'native')/rel.name
        write(inputs/key,b'changed '+rel.name.encode())
    write(inputs/'runtime/registry/baseline/libuno_cppuhelpergcc3.so.3',b'helper')
    write(inputs/'runtime/services/shared/libucpfile1.so',b'file')
    write(inputs/'other',b'preserve')
    files = {p.relative_to(root):digest(p) for p in inputs.rglob('*') if p.is_file()}
    index = root/'inputs508.sha256'
    write(index,''.join(f'{h}  {k}\n' for k,h in sorted(files.items())).encode())
    write(index,index.read_bytes()+b'0'*64+b'  toolchain/dt/lib/libXm.so.3\n')
    batch['uno']['prior'][index.name] = digest(index)
    assert batch['uno']['package_inputs'](index)=={p.relative_to('inputs508'):h for p,h in files.items()}
    stage = batch['stage']
    assert batch['coverage']()['types']=={Path('registry/types/offapi.rdb'),
                                           Path('registry/output.sha256')}
    candidate = out/'types/registry/types/offapi.rdb'
    old = candidate.read_bytes()
    write(candidate,old+b'corrupt')
    reject(stage,out,inputs,target)
    assert not target.exists()
    write(candidate,old)
    second = out/'documents/changes/SHA256SUMS'
    good = second.read_bytes()
    write(second,good.split(b'\n',1)[1])
    reject(stage,out,inputs,target)
    assert not target.exists()
    write(second,good)
    write(inputs/'other',b'drift')
    reject(stage,out,inputs,target)
    assert not target.exists()
    write(inputs/'other',b'preserve')
    sums = out/'providers/SHA256SUMS'
    original = sums.read_bytes()
    control = out/'providers/runtime/private/control/libsstcalendar.so'
    data = control.read_bytes()
    before = digest(control)
    write(control,b'wrong calendar')
    write(sums,original.replace(before.encode(),digest(control).encode()))
    reject(stage,out,inputs,target)
    assert not target.exists()
    write(control,data)
    write(sums,original)
    stage(out,inputs,target)
    reject(stage,out,inputs,target)
    assert all(digest(root/p)==h for p,h in files.items())
    assert (target/'other').read_bytes()==b'preserve'
    assert sum(digest(target/p.relative_to('inputs508'))!=h for p,h in files.items())==33
    assert all((target/key).is_file() for key in batch['additions'])
    print('verified isolated transfer of 33 replacements and 18 additions and rejection of incomplete, stale and duplicate staging')
