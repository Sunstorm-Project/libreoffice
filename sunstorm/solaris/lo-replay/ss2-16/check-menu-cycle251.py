"""Validate two actual open/close cycles independently of screenshots."""
import re
import sys
from pathlib import Path

def check(trace):
    events = []
    for line in trace.splitlines():
        event = re.fullmatch(rb'menu (managed|released) rows=(\d+)(?: disabled_pixels=(\d+))?',line)
        if event:
            events.append((event[1],int(event[2]),int(event[3] or 0)))
    if len(events)!=4 or [e[0] for e in events]!=[b'managed',b'released']*2:
        raise ValueError(('expected two menu cycles',events))
    if len(set(e[1] for e in events))!=1 or events[0][1]<=0:
        raise ValueError(('menu size changed',events))
    if not events[0][2] or events[0][2]!=events[2][2]:
        raise ValueError(('missing or changed disabled labels',events))
    print('Menu cycles',events)

def check_images(directory):
    # Fixed 1152x900 SS2 desktop, maximized office window. A trace can
    # contain both callbacks even when a capture was taken too early.
    from PIL import Image, ImageChops
    def menu_area(name):
        with Image.open(directory / (name+'.png')) as shot:
            if shot.size != (1152,900):
                raise ValueError(('unexpected framebuffer size', shot.size))
            return shot.convert('RGB').crop((57,78,284,320))
    first=menu_area('first')
    if ImageChops.difference(first,menu_area('repeat')).getbbox():
        raise ValueError('first and repeated Edit menu captures differ')
    if not ImageChops.difference(first,menu_area('edit')).getbbox():
        raise ValueError('menu capture matches the document before Alt+E')

def wait_open(vm, directory):
    from PIL import Image, ImageChops
    import subprocess
    import time
    def region(path):
        with Image.open(path) as im:
            if im.size != (1152,900):
                raise ValueError('unexpected desktop geometry')
            return im.convert('RGB').crop((57,78,284,320))
    doc = region(directory/'edit.png')
    previous = None
    deadline = time.monotonic()+60
    while time.monotonic()<deadline:
        subprocess.run([sys.executable, str(Path(__file__).with_name('mouse.py')),
                        str(vm), 'wait1'], check=True)
        current = region(vm/'screen.ppm')
        # A caret or pointer alone cannot account for this area.
        changed = ImageChops.difference(doc,current).convert('L').histogram()
        if sum(changed[1:]) > 5000 and previous == current.tobytes():
            return
        previous = current.tobytes()
    raise ValueError('Edit menu did not appear and settle')

if __name__=='__main__' and sys.argv[1]=='--wait':
    wait_open(Path(sys.argv[2]),Path(sys.argv[3]))
elif __name__=='__main__':
    serial=Path(sys.argv[1])
    check(serial.read_bytes())
    check_images(serial.parent)
