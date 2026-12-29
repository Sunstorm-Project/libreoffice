# SPDX-License-Identifier: MPL-2.0
"""Compare the retained graph and repeated queries on one decoded registry."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
program, previous = map(Path, sys.argv[1:])
names = runpy.run_path(str(here/'check-query-bases251.py'))['binary_names'](program)
keys = ['uno::XInterface', *sorted(names.keys()-{'uno::XInterface'})]
ids = {key: i for i, key in enumerate(keys)}
data = []
for key in keys:
    full = 'com.sun.star.' + key.replace('::', '.')
    data.append(' '.join([full, str(len(names[key])), *(str(ids[k]) for k in names[key])]))
with tempfile.TemporaryDirectory() as tmp:
    for tag, folder in [('previous', previous), ('current', here.parent)]:
        if not (folder/'query-bases251.hxx').is_file():
            raise ValueError(folder)
        exe = Path(tmp)/tag
        print(tag, flush=True)
        subprocess.run(['c++', '-O2', '-std=c++20', '-I'+str(folder),
                        *(['-DSST251_RUNS'] if 'lookupRun(' in (folder/'query-bases251.hxx').read_text() else []),
                        here/'bench-query-bases251.cxx', '-o', exe], check=True)
        subprocess.run([exe], input='\n'.join(data)+'\n', text=True, check=True)
