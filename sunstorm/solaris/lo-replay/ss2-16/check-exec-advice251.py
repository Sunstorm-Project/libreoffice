# SPDX-License-Identifier: MPL-2.0
"""Require one consistent executable advice span across the six launches."""
from pathlib import Path
import runpy
import tempfile

suite = runpy.run_path(str(Path(__file__).with_name('compare-suite251.py')))
apps = suite['apps']
check = suite['policy']['advice_batch']
with tempfile.TemporaryDirectory() as d:
    vm = Path(d)
    logs = []
    for app,(folder,_,_) in apps.items():
        (vm/folder).mkdir()
        for phase in ('open','reopen'):
            log = vm/folder/f'{app}-{phase}.log'
            log.write_bytes(b'')
            logs.append(log)
    assert len(logs) == 6 and check(vm,apps) == 0
    valid = b'execAdvice251 46925566\r\n'
    for log in logs:
        log.write_bytes(valid)
    assert check(vm,apps) == 46925566
    for log in logs:
        for bad in (b'', b'execAdvice251 123', b'execAdvice251 failed',
                    b'execAdvice251 0', valid*2):
            log.write_bytes(bad)
            try:
                check(vm,apps)
            except ValueError:
                continue
            raise AssertionError((log,bad))
        log.write_bytes(valid)
    modules = suite['policy']['module_batch']
    assert modules(vm,apps) == {}
    providers = b'''MADV_RANDOM libfilterconfiglo.so 382524 bytes
MADV_RANDOM /mnt/libreoffice/program/libucpfile1.so 409588 bytes
MADV_RANDOM /mnt/libreoffice/program/libpackage2.so 713204 bytes
'''
    names = {'calc':'libsclo.so','writer':'libswlo.so','draw':'libsdlo.so'}
    for log in logs:
        name = names[log.name.split('-')[0]]
        log.write_bytes(providers+f'MADV_RANDOM {name} 123 bytes\r\n'.encode())
    assert len(modules(vm,apps)) == 6
    for log in logs:
        good = log.read_bytes()
        for bad in (b'', providers, good+good, good+b'module read hint unavailable',
                    good.replace(b'713204',b'0'), good.replace(b'713204',b'12'),
                    good.replace(b'123 bytes',b'124 bytes'), good+b'MADV_RANDOM other.so 1 bytes'):
            log.write_bytes(bad)
            try:
                modules(vm,apps)
            except ValueError:
                continue
            raise AssertionError((log,bad))
        log.write_bytes(good)
    required = suite['policy']['dependencies']
    records = [f'MADV_RANDOM {name} {i+1} bytes\n'.encode() for i,name in enumerate(sorted(required))]
    for include_modules in (False,True):
        for log in logs:
            name = names[log.name.split('-')[0]]
            extra = providers+f'MADV_RANDOM {name} 123 bytes\n'.encode() if include_modules else b''
            log.write_bytes(extra+b''.join(records))
        assert len(modules(vm,apps)) == len(records)+(6 if include_modules else 0)
        for log in logs:
            good = log.read_bytes()
            for bad in [good.replace(r,b'') for r in records]+[good+records[0], good.replace(b' 1 bytes',b' 77 bytes'),
                        good.replace(b''.join(records), b'')]:
                log.write_bytes(bad)
                try:
                    modules(vm,apps)
                except ValueError:
                    continue
                raise AssertionError((log,bad))
            log.write_bytes(good)
