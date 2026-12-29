# SPDX-License-Identifier: MPL-2.0
"""Drive the real input and block sampling scripts against a host monitor fixture."""
from pathlib import Path
import os
import runpy
import sys
import tempfile
from unittest.mock import patch
from PIL import Image

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import frame_clock251 as frames


class Monitor:
    def __init__(self):
        self.reply = b'(qemu) '
        self.inputs = []
        self.sample = False

    def __enter__(self):
        return self

    def __exit__(self,*args):
        pass

    def settimeout(self,n):
        assert n > 0

    def connect(self,path):
        assert path == str(vm/'monitor')

    def recv(self,size):
        out,self.reply = self.reply[:size],self.reply[size:]
        return out

    def sendall(self,command):
        fields = command.decode().strip().split()
        self.reply = b''
        if fields[0] == 'screendump':
            (image if self.sample or self.inputs or fields[1]=='screen.ppm' else blank).save(vm/fields[1])
        elif fields[0] == 'sendkey':
            self.inputs.append(fields[1])
        else:
            self.sample = True
            assert fields == ['info','blockstats']
            self.reply = b'hd: rd_bytes=4096 wr_bytes=0 rd_operations=1 wr_operations=0\r\n'
        self.reply += b'(qemu) '


def run(name,*args,clock=''):
    monitor = Monitor()
    with patch.dict(os.environ,SST251_FRAME_PATH=str(clock)), patch('socket.socket',return_value=monitor), \
            patch.object(sys,'argv',[name,str(vm),*map(str,args)]):
        runpy.run_path(str(here/name))
    return monitor.inputs


def reject(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(args)


with tempfile.TemporaryDirectory() as folder:
    vm = Path(folder)
    (vm/'test-mode.txt').write_text('disk_bytes_per_second=4194304\n')
    blank = Image.new('RGB',(1152,900),'black')
    image = Image.new('RGB',(1152,900),'white')
    assert not frames.coverage(vm)
    for phase,script,args,inputs in [('first','keys.py',('21\n','0.1'),['2','1','ret']),
                                     ('save','mouse.py',('sendkey ctrl-s','wait0.1'),['ctrl-s'])]:
        path = vm/'results'/f'calc-{phase}.clock'
        path.parent.mkdir(exist_ok=True)
        assert run(script,*args,clock=path)==inputs
        assert run('symbol-io251.py',path.stem,0,path)==[]
        assert not (vm/'clock251.ppm').exists()
        image.save(path.with_suffix('.png'))
        assert frames.bound(path)>0
        reject(frames.coverage,vm)
    assert run('keys.py','a',0)==['a']
    assert run('mouse.py','sendkey ret','wait0')==['ret']
    assert (vm/'symbol-io.tsv').read_text().count(' 4096 0 1 0 0 0 0 0') == 2
    h=frames.digest(path.with_suffix('.png'))
    sample=f'final_key_ns 100 {h}\n200 300 {h}\n400 500 {h}\n'
    path.write_text(sample)
    assert frames.bound(path) is None
    sample = sample.replace(h,'1'*64,1)
    for p in frames.paths(vm):
        p.parent.mkdir(exist_ok=True)
        p.write_text(sample)
    assert frames.coverage(vm)
    assert frames.bound(path)==2e-7
    path.write_text(sample.replace(h,'0'*64,1))
    assert frames.bound(path) is None
    for bad in ('',sample.replace('400','250'),sample.replace(h,'bad'),sample.split('400')[0]):
        path.write_text(bad)
        reject(frames.bound,path)
    print('Frame timing, unchanged input, disk counters, incomplete and malformed evidence passed')
    for name,(a,b) in frames.caret_frames.items():
        target=vm/(name+'.clock')
        other='0'*64
        rows=f'final_key_ns 100 {other}\n200 300 {a}\n400 500 {a}\n600 700 {b}\n800 900 {b}\n'
        target.write_text(rows)
        with patch.object(frames,'digest',return_value=b):
            assert frames.bound(target)==6e-7
            assert frames.bound(target,caret=True)==2e-7
            target.write_text(rows.replace(other,a))
            assert frames.bound(target,caret=True) is None
            target.write_text(rows.replace(a,other,1))
            assert frames.bound(target,caret=True)==6e-7
            assert frames.bound(target,caret=True,sustained=True)==4e-7
            target.write_text(rows.replace(b,other,1))
            assert frames.bound(target,caret=True)==2e-7
            assert frames.bound(target,caret=True,sustained=True) is None
            target.write_text(rows.replace(a,other,1).replace(b,other,1))
            assert frames.bound(target,caret=True) is None
            assert frames.bound(target,caret=True,sustained=True) is None
            target.write_text(f'final_key_ns 100 {other}\n200 300 {a}\n400 500 {b}\n')
            assert frames.bound(target,caret=True,sustained=True) is None
            target.write_text(rows.replace(other,a))
            assert frames.bound(target,caret=True,sustained=True) is None
            path=vm/'calc-save.clock'
            path.write_text(rows)
            assert frames.bound(path,caret=True)==6e-7
        with patch.object(frames,'digest',return_value='1'*64):
            target.write_text(rows)
            assert frames.bound(target,caret=True) is None
    print('Verified strict and alternate caret timings for all pinned pairs')
