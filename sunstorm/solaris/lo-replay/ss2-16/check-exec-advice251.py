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
