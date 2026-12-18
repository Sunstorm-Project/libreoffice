"""Observe this guest via its private monitor. No keyboard events."""
from pathlib import Path
from PIL import Image
from datetime import datetime
import socket,sys,time
vm=Path(sys.argv[1])
assert 'ram_MiB=16' in (vm/'test-mode.txt').read_text()
def snap():
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(10)
        s.connect(str(vm/'monitor'))
        s.recv(8192)
        s.sendall(b'screendump checkpoint.ppm\n')
        buf=b''
        while not buf.endswith(b'(qemu) '):
            data=s.recv(65536)
            if not data: raise RuntimeError('monitor closed')
            buf+=data
    time.sleep(0.6)
    return Image.open(vm/'checkpoint.ppm').convert('RGB')
start=time.monotonic()
for i in range(150):
    im=snap()
    n=(vm/'dep.log').stat().st_size
    white=sum(v for v,c in im.crop((300,300,800,740)).getcolors(1024) if min(c)>246)
    edges=sum(v for v,c in im.crop((10,129,1100,130)).getcolors(1024) if max(c)<80)
    print(datetime.now().isoformat(timespec='seconds'),round(time.monotonic()-start),n,white,edges,flush=True)
    if white>202000 and edges>450:
        im.save(vm/'candidate.png')
        break
    time.sleep(6)
else: raise SystemExit('no complete Writer page captured')
