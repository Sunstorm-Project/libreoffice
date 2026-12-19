"""Compare cross-extent reads with independent QEMU block-driver reads."""
from pathlib import Path
import runpy
import subprocess
import sys

reader=runpy.run_path(str(Path(__file__).with_name('qcow-read251.py')))
for path in sys.argv[1:]:
    cases={}
    for item in reader['query']('map','--output=json',path):
        key=item['depth'],item['zero']
        cases.setdefault(key,max(0,item['start']-512))
    with reader['open_disk'](path) as disk:
        for key,start in cases.items():
            raw=subprocess.check_output(['qemu-io','-r','-f','qcow2','-c',
                                         f'read -v {start} 2048',path],text=True)
            sample=bytearray()
            for line in raw.splitlines()[:128]:
                address,*data=line.split()
                if int(address.rstrip(':'),16)!=start+len(sample):
                    raise ValueError(line)
                sample.extend(bytes.fromhex(' '.join(data[:16])))
            if len(sample)!=2048 or sample!=disk[start:start+2048]:
                raise ValueError((path,key,start))
    print(path,len(cases),'extent probes matched')
