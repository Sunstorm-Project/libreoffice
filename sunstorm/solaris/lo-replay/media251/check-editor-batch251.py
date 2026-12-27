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
digest = batch['digest']
with tempfile.TemporaryDirectory(dir=root) as tmp:
    inputs = Path(tmp)/'inputs'
    export = Path(tmp)/'editors'
    inputs.mkdir()
    # The last Calc link change was 491 -> 492. Use the 506 desktop as
    # control. Both result pairs must reproduce the real archived 508 files.
    subprocess.run(['cp','-cR',root/'inputs491/engine',inputs],check=True)
    subprocess.run(['cp','-cR',root/'inputs506/desktop',inputs],check=True)
    lines = []
    for key in (*batch['desktops'],*batch['engines']):
        dst = export/key
        dst.parent.mkdir(parents=True)
        subprocess.run(['cp','-c',root/'inputs508'/key,dst],check=True)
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
    for key in (*batch['desktops'],*batch['engines'],batch['placed']):
        assert digest(inputs/key)==digest(root/'inputs508'/key),key
    try:
        batch['verify'](export,inputs,False)
    except ValueError as error:
        assert error.args[0][0]=='editor transfer'
    else:
        raise AssertionError('accepted stale transfer')
    print('Matched five archived SPARC binaries, unchanged placement peers and the desktop class ABI')
