# SPDX-License-Identifier: MPL-2.0
"""Drive the setup serial handshake without an emulator, disk or shell commands."""
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory
from unittest.mock import patch

setup = runpy.run_path(str(Path(__file__).with_name('install-ufs251.py')))
steps = setup['steps']
with TemporaryDirectory() as d:
    guest = Path(d)
    mode = guest/'test-mode.txt'
    serial = guest/'serial.log'
    mode.write_text('ram_MiB=64\nrole=ui-development\n')
    token = '0123abcd'
    def send(vm,line):
        assert vm==guest
        if line=='\n':
            assert not sent or stop=='stale'
            return
        i = 0 if stop=="stale" else len(sent)
        sent.append(line)
        if line=='halt\n':
            assert i==len(steps) and stop in (None,'panel')
            return
        marker = f'lo{token}{i}'
        expected = steps[i][1]
        if stop=='panel' and steps[i][0]=='applications':
            expected='/bin/ksh /mnt/cde251/open.sh --install-panel'
        if i==0:
            assert line==f'echo {marker}ok >/dev/cua/a\n'
        elif steps is setup['editor_steps']:
            assert line==f'/bin/ksh /export/home/lo37/session251.sh {steps[i][0]} {marker}\n'
        else:
            assert line == setup['command'](expected,marker)
        assert len(line)<256 and re.fullmatch(r'[a-zA-Z0-9 ./&|!>;\-]+\n',line)
        with serial.open('a') as out:
            out.write('font setup output\r\n')
            if stop=='stale':
                out.write('other'+marker+'ok\r\n')
            else:
                out.write(marker+('err' if stop==i else 'ok')+'\r\n')

    with patch('secrets.token_hex',return_value=token),patch('time.monotonic',side_effect=range(0,100000,1000)):
        for stop in [None,'panel',*range(len(steps)),'stale']:
            sent = []
            serial.write_text(f'lo{token}0ok\r\n')
            try:
                setup['install'](guest,send,panel=stop=='panel')
            except TimeoutError:
                assert stop=='stale' and len(sent)==2
            except RuntimeError as exc:
                assert type(stop) is int and steps[stop][0] in str(exc) and len(sent)==stop+1
            else:
                assert stop in (None,'panel') and sent[-1]=='halt\n'
        sent=[]
        try:
            setup['editor'](guest,send)
        except ValueError:
            assert not sent
        else:
            raise AssertionError('editor mount accepted an uncapped guest')
        mode.write_text('ram_MiB=64\nrole=ui-development\ndisk_bytes_per_second=4194304\n')
        steps=setup['editor_steps']
        assert [key for key,_,_ in steps]==['terminal','pointer','mount','office']
        for stop in [None,*range(len(steps)),'stale']:
            sent=[]
            serial.write_text(f'lo{token}0ok\r\n')
            try:
                setup['editor'](guest,send)
            except TimeoutError:
                assert stop=='stale' and len(sent)==2
            except RuntimeError as exc:
                assert type(stop) is int and steps[stop][0] in str(exc) and len(sent)==stop+1
            else:
                assert stop is None and len(sent)==len(steps)
        mode.write_text('ram_MiB=64\nrole=ui-development\n')
    # The initial shell probe can arrive in pieces after startup output.
    with patch('secrets.token_hex',return_value=token):
        serial.write_bytes(b'partial')
        def delayed(vm, line):
            if line=='\n':
                return
            assert line==f'echo lo{token}0ok >/dev/cua/a\n'
            with serial.open('ab') as out:
                out.write(b'\r\nlo0123ab')
        def complete(seconds):
            with serial.open('ab') as out:
                out.write(b'cd0ok\r\n')
        with patch('time.sleep',side_effect=complete):
            setup['acknowledged'](guest,delayed,steps[:1])

    with patch('secrets.token_hex',side_effect=['12345678','abcdef12']), \
            patch('time.monotonic',side_effect=range(0,100000,1000)):
        probes=[]
        def dropped(vm,line):
            if line=='\n':
                return
            probes.append(line)
            with serial.open('ab') as out:
                out.write(b'lo12345670ok\r\n' if len(probes)==1 else
                          b'lo123456780ok\r\nloabcdef120ok\r\n')
        setup['acknowledged'](guest,dropped,steps[:1])
        assert probes==['echo lo123456780ok >/dev/cua/a\n','echo loabcdef120ok >/dev/cua/a\n']
    for invalid in ('phase52','text-profile251.json','reads.trace','qualification'):
        sent = []
        flag = guest/invalid
        if invalid=='qualification':
            mode.write_text('ram_MiB=16\nrole=qualification\ndisk_bytes_per_second=4194304\n')
        else:
            flag.touch()
        try:
            setup['install'](guest,send,panel=True)
        except ValueError:
            assert not sent
        else:
            raise AssertionError('guest role accepted')
        if flag.exists():
            flag.unlink()
print('Setup sequence, failure at every stage, stale markers and guest-role guards passed')
