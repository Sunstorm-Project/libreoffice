# SPDX-License-Identifier: MPL-2.0
"""Check type-layout staging against the original, prepared and installed providers."""
from pathlib import Path
import runpy
import shutil
import sys
import tempfile

here = Path(__file__).resolve().parent
load = runpy.run_path(str(here/'stage-integrated251.py'))['type_layout251']
before, built, after = map(Path, sys.argv[1:])
files = ('types.rdb', 'types/offapi.rdb')
entries = load(before, built)
for name in files:
    if ((after/name).read_bytes() != entries[name] or
            (before/name).read_bytes() == entries[name]):
        raise ValueError(name)
if (before/'types/oovbaapi.rdb').read_bytes() != (after/'types/oovbaapi.rdb').read_bytes():
    raise ValueError('third provider changed')
with tempfile.TemporaryDirectory() as tmp:
    original, candidate = (Path(tmp)/s for s in ('source', 'candidate'))
    for root in (original, candidate):
        (root/'types').mkdir(parents=True)
    for name in files:
        shutil.copyfile(before/name, original/name)
        shutil.copyfile(built/name, candidate/name)
    for name in ('input.sha256', 'output.sha256'):
        shutil.copyfile(built/name, candidate/name)
    for bad in (candidate/'input.sha256', candidate/'output.sha256',
                *(root/file for root in (candidate, original) for file in files)):
        saved = bad.read_bytes()
        bad.write_bytes(saved[:-1])
        try:
            load(original, candidate)
        except ValueError as error:
            if 'different type layout' not in str(error):
                raise
        else:
            raise ValueError('accepted changed input: '+str(bad))
        bad.write_bytes(saved)
    if load(original, candidate) != entries:
        raise ValueError('retry mismatch')
print('Two type providers changed, third preserved, six changes rejected and retry matched')
