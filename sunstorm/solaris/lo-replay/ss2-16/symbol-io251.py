"""Track both swap/system disk and read-only CD independently."""
import socket, sys, time, re
from pathlib import Path
vm=Path(sys.argv[1])
tag=sys.argv[2]
limit=int(sys.argv[3])
clock = Path(sys.argv[4]) if len(sys.argv)==5 else None
if clock:
    import frame_clock251
    if not clock.is_file() or clock.stem!=tag:
        raise ValueError(('missing or mismatched frame clock',clock,tag))

def prompt(sock):
    data=b''
    while not data.endswith(b'(qemu) '):
        part=sock.recv(8192)
        if not part: raise EOFError
        data+=part
    return data
def sample():
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(12)
        sock.connect(str(vm/'monitor'))
        prompt(sock)
        sock.sendall(b'info blockstats\n')
        raw=prompt(sock)
        if clock:
            frame_clock251.observe(sock,vm,clock)
    counts=[]
    ufs=(vm/'test-mode.txt').read_text().find('disk_bytes_per_second=4194304')>=0
    for label in [b'hd',b'cd']:
        row=re.search(rb'(?m)^'+label+rb': ([^\r\n]+)', raw)
        if ufs and label==b'cd':
            if row: raise ValueError("expected UFS without CD")
            counts.extend([0]*4)
            continue
        if not row: raise ValueError(raw[-550:])
        counts.extend(int(re.search(rb'\b'+field+rb'=(\d+)',row[1])[1]) for field in
                      [b'rd_bytes',b'wr_bytes',b'rd_operations',b'wr_operations'])
    return counts
start=time.monotonic()
last=None
quiet=0
with (vm/'symbol-io.tsv').open('a') as output:
    while True:
        counters=sample()
        print(tag,round(time.time(),2),*counters,file=output,flush=True)
        if limit==0:break
        read=counters[0]+counters[4]
        quiet=quiet+1 if last is not None and 0<=read-last<131072 else 0
        last=read
        if quiet>=4:break
        if time.monotonic()-start>limit:raise SystemExit('still paging at '+tag)
        time.sleep(4)
print(tag,round(time.monotonic()-start),*counters)
