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
            if key not in batch['doc']['locale_paths']:
                write(inputs/key,b'prior '+key.name.encode())
            src = out/folder/key
            write(src,b'changed '+key.name.encode())
            manifest.append(f'{digest(src)}  {key}\n')
        write(out/folder/'SHA256SUMS',''.join(manifest).encode())
    write(inputs/'runtime/registry/baseline/libuno_cppuhelpergcc3.so.3',b'helper')
    write(inputs/'runtime/services/shared/libucpfile1.so',b'file')
    write(inputs/'other',b'preserve')
    files = {p.relative_to(root):digest(p) for p in inputs.rglob('*') if p.is_file()}
    index = root/'inputs508.sha256'
    write(index,''.join(f'{h}  {k}\n' for k,h in sorted(files.items())).encode())
    batch['uno']['prior'][index.name] = digest(index)
    stage = batch['stage']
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
    stage(out,inputs,target)
    reject(stage,out,inputs,target)
    assert all(digest(root/p)==h for p,h in files.items())
    assert (target/'other').read_bytes()==b'preserve'
    assert sum(digest(target/p.relative_to('inputs508'))!=h for p,h in files.items())==25
    assert all((target/key).is_file() for key in batch['doc']['locale_paths'])
    print('verified isolated transfer of 25 replacements and eight locale links and rejection of incomplete, stale and duplicate staging')
