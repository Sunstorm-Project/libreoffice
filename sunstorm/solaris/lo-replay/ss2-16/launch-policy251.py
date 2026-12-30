# SPDX-License-Identifier: MPL-2.0
"""Check the actual first office switch reported by the guest after exit."""
from pathlib import Path
from hashlib import sha256
import re
import sys


def record_for(log):
    lines = log.read_bytes().splitlines()
    found = [i for i,line in enumerate(lines) if line.startswith(b'launch251')]
    if not found:
        return None
    if len(found)!=1:
        raise ValueError((log,'multiple launch records'))
    pos = found[0]
    match = re.fullmatch(rb'launch251 (--nologo|--norestore) (fresh|initialize|reuse) '
                         rb'(ods|odt|odg|private:factory/s(?:calc|writer|draw)) '
                         rb'([1-9][0-9]*)(?: (private|system))?',lines[pos])
    if not match:
        raise ValueError((log,'invalid launch record'))
    flag, profile, ext, _ = [item.decode('ascii') for item in match.groups()[:4]]
    watches = [i for i,line in enumerate(lines) if line.startswith(b'watch251 ')]
    if not watches or watches[-1]>=pos or not any(line.startswith(b'begin ') and line.endswith(b'.vmstat')
                                                  for line in lines[pos+1:]):
        raise ValueError((log,'launch record outside completed sample'))
    return ('normal' if flag=='--nologo' else 'norestore',profile,ext), (
        match[5].decode('ascii') if match[5] else 'unrecorded')


def read(log):
    row = record_for(log)
    return row[0] if row else None


def records(vm,apps):
    rows = []
    modes = set()
    for app,(folder,ext,_) in apps.items():
        for phase in ('open','reopen'):
            log = vm/folder/f'{app}-{phase}.log'
            row = record_for(log)
            if row and row[0][2]!=ext.lstrip('.'):
                raise ValueError((log,'wrong document type'))
            rows.append(row[0] if row else None)
            modes.add(row[1] if row else 'unrecorded')
    if len(modes)!=1:
        raise ValueError((vm,'mixed EGD service modes',modes))
    return rows,modes.pop()


def advice(log):
    lines = [line for line in log.read_bytes().splitlines() if line.startswith(b'execAdvice251')]
    if not lines:
        return 0
    if len(lines) != 1 or not re.fullmatch(rb'execAdvice251 [1-9][0-9]*', lines[0]):
        raise ValueError((log, 'invalid executable advice record'))
    return int(lines[0].split()[1])


# Only the matched local ODF workload has this fixed module set. A hint
# must come from the normal constructor, never a load for measurement.
editors = {'ods':'libsclo.so', 'odt':'libswlo.so', 'odg':'libsdlo.so'}
providers = {'libfilterconfiglo.so','libpackage2.so','libucpfile1.so'}


# Independent expectations for the resident desktop's direct dependencies.
dependencies = {'libicuuc.so.78','libuno_cppu.so.3','libuno_cppuhelpergcc3.so.3',
                'libuno_sal.so.3','libstdc++.so.6','libxml2.so.16','libcairo-lo.so.2',
                'libpixman-1.so.0','libfontconfig-lo.so.1.16.1'}


def modules(log, ext):
    spans = {}
    for line in log.read_bytes().splitlines():
        if line.startswith(b'module read hint'):
            raise ValueError((log, 'module advice failed', line))
        if not line.startswith(b'MADV_RANDOM'):
            continue
        match = re.fullmatch(rb'MADV_RANDOM (?:[^ ]*/)?([^/ ]+) ([1-9][0-9]*) bytes', line)
        if not match:
            raise ValueError((log, 'invalid module advice record', line))
        name = match[1].decode('ascii')
        if name in spans:
            raise ValueError((log, 'duplicate module hint', name))
        spans[name] = int(match[2])
    normal = providers | {editors[ext]}
    if set(spans) not in (set(), normal, dependencies, normal | dependencies):
        raise ValueError((log, 'unexpected module advice', spans))
    return spans


def module_batch(vm, apps):
    sizes = {}
    enabled = set()
    for app,(folder,ext,_) in apps.items():
        for phase in ('open','reopen'):
            log = vm/folder/f'{app}-{phase}.log'
            spans = modules(log, ext.lstrip('.'))
            enabled.add((bool(providers & spans.keys()), bool(dependencies & spans.keys())))
            for name,size in spans.items():
                if sizes.setdefault(name,size) != size:
                    raise ValueError((log, 'module advice size changed', name))
    if len(enabled) != 1:
        raise ValueError((vm, 'inconsistent module advice'))
    return sizes


def advice_batch(vm, apps):
    spans = {advice(vm/folder/f'{app}-{phase}.log') for app,(folder,_,_) in apps.items()
             for phase in ('open','reopen')}
    if len(spans) != 1:
        raise ValueError((vm, 'inconsistent executable advice', spans))
    return spans.pop()


def batch(vm,apps):
    rows,_ = records(vm,apps)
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
    requested = sys.argv[5:]
    if len(requested) in (3,4):
        service = requested.pop()
        row = record_for(Path(log))
        if service not in ('system','private') or not row or row[1]!=service:
            raise ValueError((log,'EGD service mode mismatch',service,row))
    if ext in {'private:factory/s'+app for app in ('calc','writer','draw')}:
        # New has no mandatory import providers. Require plain module policy.
        if any(line.startswith((b'MADV_RANDOM', b'module read hint'))
               for line in Path(log).read_bytes().splitlines()):
            raise ValueError((log,'unexpected module advice on new document'))
        names = set()
    else:
        names = modules(Path(log),ext).keys()
    observed = [str(int(bool(value))) for value in (advice(Path(log)), providers & names, dependencies & names)]
    if len(requested) > 3 or requested + ['0']*(3-len(requested)) != observed:
        raise ValueError((log, 'advice mismatch', requested, observed))
    actual = read(Path(log))
    if actual!=(mode,profile,ext):
        raise ValueError((log,'unexpected launch policy',actual,mode,profile,ext))
