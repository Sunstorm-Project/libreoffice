# SPDX-License-Identifier: MPL-2.0
"""Count execution from Calc reopen submission through the first complete grid.

Use a fresh disposable guest. Never compare wall time to a non-plugin run.
Require the same saved document, print guides and reload checks as the
unprofiled run. Other guest processes are included in raw counts.
"""
import argparse
from pathlib import Path
import runpy
import subprocess
import sys

here=Path(__file__).resolve().parent
docs=runpy.run_path(str(here/'exercise-documents251.py'))


class ProfileGrid(docs['Documents']):
    grid_trace=True

    def before_submit(self,step):
        if step=='reopen':
            if (self.vm/'tags52').exists() or (self.vm/'phase52').read_bytes()!=bytes([0]):
                raise ValueError('expected a new idle execution trace')
            subprocess.run([sys.executable,'-IB',here/'mark-executed251.py',
                            self.vm,'calc-reopen'],check=True)

    def first_grid(self):
        if (self.vm/'phase52').read_bytes()!=bytes([1]):
            raise ValueError('missing Calc profile start')
        with (self.vm/'phase52').open('r+b') as out:
            out.write(bytes([0]))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('vm','output','icons','inventory','receipt','package'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=ProfileGrid(args.vm,'calc',args.output,
                     execution_reference=args.package/'tree/libreoffice/program/soffice.bin')
    with desk.monitor:
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,'calc',args.receipt)
        desk.icons=args.icons
        desk.run_document()
