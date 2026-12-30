# SPDX-License-Identifier: MPL-2.0
"""Exercise the combined host transfer against archived SPARC editor transitions."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
batch = runpy.run_path(str(here/'editor-batch251.py'))
root = Path(sys.argv[1]).resolve(strict=True)
candidate = Path(sys.argv[2]).resolve(strict=True)
digest = batch['digest']
with tempfile.TemporaryDirectory(dir=root) as tmp:
    inputs = Path(tmp)/'inputs'
    export = Path(tmp)/'editors'
    inputs.mkdir()
    # Check the transfer against the independently staged suite, including
    # both visibility variants and all three regenerated placed libraries.
    for group in ('engine','desktop'):
        subprocess.run(['cp','-cR',root/'inputs508'/group,inputs],check=True)
    lines = []
    for key in (*batch['desktops'],*batch['engines']):
        dst = export/key
        dst.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['cp','-c',candidate/key,dst],check=True)
        lines.append(f'{digest(dst)}  {key}\n')
    manifest = export/'SHA256SUMS'
    manifest.write_text(''.join(lines[:-1]))
    try:
        batch['verify'](export,inputs,False)
    except ValueError as error:
        assert str(error)=='incomplete editor transfer'
    else:
        raise AssertionError('accepted missing visible link receipt')
    manifest.write_text(''.join(lines))
    batch['install'](export,inputs,root/'build508/tree/libreoffice/program')
    for key in (*batch['desktops'],*batch['engines'],*batch['placed']):
        assert digest(inputs/key)==digest(candidate/key),key
    try:
        batch['verify'](export,inputs,False)
    except ValueError as error:
        assert error.args[0][0]=='editor transfer'
    else:
        raise AssertionError('accepted stale transfer')
    print('Matched eleven staged SPARC binaries, unchanged placement peers and the desktop class ABI')
