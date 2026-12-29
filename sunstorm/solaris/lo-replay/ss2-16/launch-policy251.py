# SPDX-License-Identifier: MPL-2.0
"""Check the actual first office switch reported by the guest after exit."""
from pathlib import Path
from hashlib import sha256
import re
import sys


def read(log):
    lines = log.read_bytes().splitlines()
    found = [i for i,line in enumerate(lines) if line.startswith(b'launch251')]
    if not found:
        return None
    if len(found)!=1:
        raise ValueError((log,'multiple launch records'))
    pos = found[0]
    match = re.fullmatch(rb'launch251 (--nologo|--norestore) (fresh|initialize|reuse) (ods|odt|odg) ([1-9][0-9]*)',lines[pos])
    if not match:
        raise ValueError((log,'invalid launch record'))
    flag, profile, ext, _ = [item.decode('ascii') for item in match.groups()]
    watches = [i for i,line in enumerate(lines) if line.startswith(b'watch251 ')]
    if not watches or watches[-1]>=pos or not any(line.startswith(b'begin ') and line.endswith(b'.vmstat')
                                                  for line in lines[pos+1:]):
        raise ValueError((log,'launch record outside completed sample'))
    return ('normal' if flag=='--nologo' else 'norestore',profile,ext)


def advice(log):
    lines = [line for line in log.read_bytes().splitlines() if line.startswith(b'execAdvice251')]
    if not lines:
        return 0
    if len(lines) != 1 or not re.fullmatch(rb'execAdvice251 [1-9][0-9]*', lines[0]):
        raise ValueError((log, 'invalid executable advice record'))
    return int(lines[0].split()[1])


def advice_batch(vm, apps):
    spans = {advice(vm/folder/f'{app}-{phase}.log') for app,(folder,_,_) in apps.items()
             for phase in ('open','reopen')}
    if len(spans) != 1:
        raise ValueError((vm, 'inconsistent executable advice', spans))
    return spans.pop()


def batch(vm,apps):
    rows = []
    for app,(folder,ext,_) in apps.items():
        for phase in ('open','reopen'):
            log = vm/folder/f'{app}-{phase}.log'
            record = read(log)
            if record and record[2]!=ext.lstrip('.'):
                raise ValueError((log,'wrong document type'))
            rows.append(record)
    if not any(rows):
        return ('unrecorded','unrecorded')
    if not all(rows) or len({r[0] for r in rows})!=1:
        raise ValueError((vm,'incomplete or mixed recovery flags'))
    profiles = [r[1] for r in rows]
    if profiles==['fresh']*6:
        profile='fresh'
    elif profiles==['initialize']+['reuse']*5:
        profile='shared'
    else:
        raise ValueError((vm,'inconsistent profile reuse'))
    return rows[0][0],profile


def historical(vm,package,apps):
    # A pre-policy log alone cannot prove which command ran. Require the
    # recorded installation manifest and the exact fixed-switch launcher.
    receipt = (vm/'provenance305.txt').read_text().splitlines()[0].split('  ',1)[0]
    manifest = (package/'SHA256SUMS').read_bytes()
    launcher = (package/'tree/office-run.sh').read_bytes()
    known = '5ea77a287d986ebe2835f297c6d9b77d48315c26f5e93fdcdf8e413004a47781'
    if (sha256(manifest).hexdigest()!=receipt or sha256(launcher).hexdigest()!=known
            or manifest.splitlines().count((known+'  office-run.sh').encode())!=1):
        raise ValueError((vm,'unverified historical launcher'))
    for app,(folder,_,_) in apps.items():
        for phase in ('open','reopen'):
            raw = (vm/folder/f'{app}-{phase}.log').read_bytes()
            if re.search(rb'(?m)^profile251',raw) or not re.search(rb'(?m)^watch251 1\r*$',raw):
                raise ValueError((vm,'expected a fresh marked reference profile'))
    return ('norestore','fresh')


def compare(vms,apps,reference_package=None):
    policies = [batch(vm,apps) for vm in vms]
    if reference_package is not None:
        if policies[0]!=('unrecorded','unrecorded'):
            raise ValueError('historical reference already has a launch record')
        policies[0]=historical(vms[0],reference_package,apps)
    if len(set(policies))!=1:
        raise ValueError(('different launch policies',policies))
    return policies[0]


if __name__=='__main__':
    log,mode,profile,ext = sys.argv[1:5]
    requested = sys.argv[5:] or ['0']
    if requested != [str(int(bool(advice(Path(log)))))]:
        raise ValueError((log, 'executable advice mismatch', requested))
    actual = read(Path(log))
    if actual!=(mode,profile,ext):
        raise ValueError((log,'unexpected launch policy',actual,mode,profile,ext))
