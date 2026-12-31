# SPDX-License-Identifier: MPL-2.0
"""Count execution during Calc reopen or Draw rectangle release.

Use a fresh disposable guest. Never compare wall time to a non-plugin run.
Require the same saved document, print guides and reload checks as the
unprofiled run. Other guest processes are included in raw counts.
"""
import argparse
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time
from PIL import Image

here=Path(__file__).resolve().parent
docs=runpy.run_path(str(here/'exercise-documents251.py'))


class Profile(docs['Documents']):
    def arm(self,phase):
        if (self.vm/'tags52').exists() or (self.vm/'phase52').read_bytes()!=bytes([0]):
            raise ValueError('expected a new idle execution trace')
        subprocess.run([sys.executable,'-IB',here/'mark-executed251.py',
                        self.vm,phase],check=True)

    def finish(self):
        if (self.vm/'phase52').read_bytes()!=bytes([1]):
            raise ValueError('missing execution profile start')
        with (self.vm/'phase52').open('r+b') as out:
            out.write(bytes([0]))


class ProfileGrid(Profile):
    grid_trace=True

    def before_submit(self,step):
        if step=='reopen':
            self.arm('calc-reopen')

    def first_grid(self):
        self.finish()


def green_pixels(frame):
    # Fixed 8-bit SS2 Draw palette. Keep the thumbnail, page and central
    # fill separate. A thumbnail or selection outline is never a pass.
    def green(box):
        return sum(n for n,color in frame.crop(box).getcolors() if color==(0,153,0))
    return dict(preview=green((75,152,144,260)),page=green((436,177,896,789)),
                interior=green((570,380,680,456)))


class ProfileDraw(Profile):
    def release_drag(self):
        try:
            frame=self.shot('before-release')
            if any(green_pixels(frame).values()):
                raise ValueError('shape already visible before release')
            self.arm('draw-release')
            start=time.monotonic()
        finally:
            self.send('mouse_button 0',0)
        last=None
        with (self.folder/'release.jsonl').open('x') as out:
            while time.monotonic()-start<60:
                self.send('screendump screen.ppm',0)
                with Image.open(self.vm/'screen.ppm') as image:
                    frame=image.convert('RGB')
                state=green_pixels(frame)
                elapsed=time.monotonic()-start
                done=state['interior']==110*76 and state['page']>=20000
                if done:
                    self.finish()
                if state!=last:
                    frame.save(self.folder/f'release-{elapsed:.3f}.png')
                    last=state
                print(json.dumps(dict(elapsed=elapsed,**state)),file=out,flush=True)
                if done:
                    return
                time.sleep(.12)
        raise TimeoutError('rectangle did not paint without additional input')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draw',action='store_true')
    for name in ('vm','output','icons','inventory','receipt','package'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    driver,app=(ProfileDraw,'draw') if args.draw else (ProfileGrid,'calc')
    desk=driver(args.vm,app,args.output,
                execution_reference=args.package/'tree/libreoffice/program/soffice.bin')
    with desk.monitor:
        desk.evidence=docs['tools']['Evidence'](args.output,args.inventory,args.vm,app,args.receipt)
        desk.icons=args.icons
        desk.run_document()
