# SPDX-License-Identifier: MPL-2.0
"""Separate process syscall and scheduling counts from guest-wide activity."""
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
phase = runpy.run_path(str(here/'phase-cost251.py'))
fields = ('syscalls','input_blocks','output_blocks','voluntary_switches','involuntary_switches')


def counters(log, count):
    records = []
    previous = (0,)*len(fields)
    lines = log.read_bytes().splitlines()
    for i,line in enumerate(lines):
        if not line.startswith(b'process251'):
            continue
        if not re.fullmatch(rb'process251( [0-9]+){6}',line):
            raise ValueError((log,'bad process counters',line))
        seq,*values = map(int,line.split()[1:])
        if (seq != len(records)+1 or i+1>=len(lines)
                or lines[i+1]!=b'watch251 '+str(seq).encode()
                or any(v < old or v>0xffffffff for v,old in zip(values,previous,strict=True))):
            raise ValueError((log,'invalid process interval',line))
        records.append(tuple(values))
        previous = values
    if len(records)!=count or not count:
        raise ValueError((log,'incomplete process samples',len(records),count))
    return records


helper_fields = ('elapsed_ms','user_ms','system_ms','syscalls','minor','major')


def helper(log):
    lines = log.read_bytes().splitlines()
    marks = [(i,line) for i,line in enumerate(lines) if line.startswith(b'helper251')]
    launches = [i for i,line in enumerate(lines) if line.startswith(b'launch251 ')]
    watches = [i for i,line in enumerate(lines) if line.startswith(b'watch251 ')]
    detailed = any(line.startswith(b'process251') for line in lines)
    private = len(launches)==1 and lines[launches[0]].endswith(b' private')
    if not (private and detailed):
        if marks:
            raise ValueError((log,'unexpected helper records'))
        return None
    if (len(marks)!=2 or not watches or
            not marks[0][0]<watches[0]<=watches[-1]<marks[1][0]<launches[0]):
        raise ValueError((log,'missing or misplaced helper records'))
    snapshots = []
    for point,(_,line) in zip((b'begin',b'end'),marks,strict=True):
        if not re.fullmatch(rb'helper251 '+point+rb'( [0-9]+){6}',line):
            raise ValueError((log,'invalid helper record',line))
        snapshots.append(tuple(map(int,line.split()[2:])))
    before,after = snapshots
    if any(not 0<=a<=b<=0xffffffff for a,b in zip(before,after,strict=True)):
        raise ValueError((log,'invalid helper interval'))
    return before,tuple(b-a for a,b in zip(before,after,strict=True))


def report_helpers(vm):
    apps = runpy.run_path(str(here/'compare-suite251.py'))['apps']
    print('launch','interval',*helper_fields)
    for app,(folder,_,_) in apps.items():
        for mode in ('open','reopen'):
            name = app+'-'+mode
            pair = helper(vm/folder/(name+'.log'))
            if pair is None:
                raise ValueError((vm,name,'no private service measurement'))
            print(name,'before_sample',*pair[0])
            print(name,'during_sample',*pair[1])


def enabled(path):
    log = path.with_suffix('.log')
    helper(log)
    if not any(line.startswith(b'process251') for line in log.read_bytes().splitlines()):
        return False
    rows = phase['counts'](path.with_suffix('.txt').read_text())
    counters(log,len(rows))
    return True


def coverage(vm,apps):
    selected = {enabled(vm/folder/f'{app}-{mode}') for app,(folder,_,_) in apps.items()
                for mode in ('open','reopen')}
    if len(selected)!=1:
        raise ValueError('mixed process counter coverage')
    return selected.pop()


def report(vm):
    suite = runpy.run_path(str(here/'compare-suite251.py'))
    print('phase',*fields)
    for app,(folder,_,_) in suite['apps'].items():
        for mode in ('open','reopen'):
            path = vm/folder/f'{app}-{mode}'
            rows = phase['counts'](path.with_suffix('.txt').read_text())
            records = counters(path.with_suffix('.log'),len(rows))
            phases = []
            phase['report'](vm,app,mode,marked=True,emit=lambda *args:phases.append(args))
            cursor = 0
            previous = (0,)*len(fields)
            for tag,first,last,*_ in phases:
                if first!=cursor+1 or last<first:
                    raise ValueError((path,'gaps in phase attribution'))
                values = records[last-1]
                print(tag,*(v-u for v,u in zip(values,previous,strict=True)))
                cursor,previous = last,values
            if cursor!=len(rows):
                raise ValueError((path,'unattributed process tail'))


if __name__ == '__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--check':
        if str(int(enabled(Path(sys.argv[2]))))!=sys.argv[3]:
            raise ValueError('process detail setting mismatch')
    elif len(sys.argv)==3 and sys.argv[1]=='--helpers':
        report_helpers(Path(sys.argv[2]))
    elif len(sys.argv)==2:
        report(Path(sys.argv[1]))
    else:
        raise SystemExit('usage: process-use251.py [--helpers] CAPTURE | --check BASE 0|1')
