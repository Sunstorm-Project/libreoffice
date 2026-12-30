# SPDX-License-Identifier: MPL-2.0
"""Cross-check the nine-launch report against independent guest counters."""
from collections import Counter
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

api = runpy.run_path(str(Path(__file__).with_name('service-survey251.py')))
require = api['require']


def rejects(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError(args)


def check_demand():
    header = 'interval implementation plain args reuse returned empty'.replace(' ', '\t')
    lines = [header,'save a 1 0 0 1 0','save b 0 1 0 1 0','boundary a 0 0 1 1 0',
             'exit c 1 0 0 1 0']
    registry = dict(a='one',b='one',c='two')
    snaps = [(2,3,'edit',{'three'}),(4,5,'save',{'one'}),(7,8,'exit',{'one'})]
    rows = {r[1]:r[2:] for r in api['demand_rows']('writer-open',
            [line.replace(' ','\t') for line in lines],registry,snaps,Counter(four=512),
            {'one','two','three','four'})}
    require(rows['one']==('requested',3,'save=2,boundary=1',2,'4-5@save','7-8@exit',0),'repeat')
    require(rows['two']==('unsampled',1,'exit=1',0,'-','-',0),'late')
    require(rows['three'][0]=='mapped-without-request','unexpected mapped library')
    require(rows['four']==('unobserved',0,'-',0,'-','-',512),'read-ahead')


def check_repeats():
    # Three reads of one sector, then two more in the exit interval.
    # Reuse of the same offset in another file must remain a first read.
    samples = [[0,42,0,4,5,2,0,1],[1,30,0,3,7,3,0,2]]
    launch = ('1',samples,['calc-new'],[(0,None)])
    io = {('calc','new'):Counter({('a',0):1536,('a',512):512,'swap':4096}),
          ('calc','new-exit'):Counter({('a',0):1024,('b',0):512})}
    def rows():
        return list(api['phase_rows'](Path('calc-new'),'calc',('new','new-exit'),[],io))
    with patch.dict(api['providers'],launch=lambda *_:launch):
        for _ in range(2):
            first,last = rows()
            require(first[10:]==(7,1,6144,4096,2048,1024),'initial reads')
            require(last[10:]==(3,1,1536,0,1536,1024),'cross-phase reread')
        io['calc','new-exit']['a',1] = 512
        rejects(rows)


def check(vm, package):
    check_demand()
    check_repeats()
    header = 'implementation plain args reuse returned empty'.replace(' ', '\t')
    lines = [header,'one\t1\t0\t0\t0\t0','one\t0\t0\t0\t1\t0','two\t0\t0\t1\t0\t1']
    counts = api['counts'](lines,{'one':'a.so'})
    require(counts['a.so']['plain']==counts['[unregistered]']['empty']==1,'factory pairing')
    rejects(api['counts'],lines[:2],{})
    rejects(api['counts'],[header,lines[2]],{})
    program = api['traffic']['prefix']+'libreoffice/program/'
    for offset,size in [(0,1),(1,512)]:
        rejects(api['reads'],{(program+'a.so',offset):size})
    rejects(api['reads'],{(program+'libuno_sal.so.3',0):512})
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp/'SHA256SUMS').symlink_to(tmp/'missing')
        rejects(api['verify'],tmp,package)
        (tmp/'symbol-io.tsv').write_text('calc-new 1 0 0 0 0 0 0 0 0\n')
        rejects(api['disk'],tmp)
    # Old archives remain usable for totals. Never treat a provider still
    # built into their executable as an unobserved optional library.
    program = package/'tree/libreoffice/program'
    inventory = api['providers']['plan']['inventory']()
    complete = all((program/name).exists() for name in inventory)
    if not complete:
        rejects(api['demand_groups'],program)
    else:
        demand = list(api['survey'](vm,package,False,demand=True))[1:]
        require(len(demand)==9*len(inventory),'provider coverage')
    summary = list(api['survey'](vm,package,False))[1:]
    detail = list(api['survey'](vm,package,True))[1:]
    phases = list(api['survey'](vm,package,False,by_phase=True))[1:]
    require(len(phases)==27,'expected nine phase groups per editor')
    if complete:
        checks = {(r[0],r[1]):(r[2]+r[3],r[5],r[7]) for r in detail}
        for launch,name,_,requests,_,hits,_,_,size in demand:
            require(checks.get((launch,name),(0,0,0))==(requests,hits,size),name)
    markers = {row[0]:int(row[2]) for row in
               (line.split() for line in (vm/'symbol-io.tsv').read_text().splitlines())}
    require(len(summary)==9 and {r[0] for r in summary}=={r[0] for r in detail},'launch coverage')
    for launch,factory,reuse,empty,mapped,samples,rss,brk,cpu,major,size,swap in summary:
        rows = [r for r in detail if r[0]==launch]
        parts = [r for r in phases if r[0]==launch]
        require([sum(r[i] for r in parts) for i in (2,3,4,10,11,12,13)]==
                [factory,reuse,empty,cpu,major,size,swap],('phase totals',launch))
        require(max(r[6] for r in parts)==rss and max(r[8] for r in parts)==brk,
                ('sampled peaks',launch))
        require(all(0<=r[15]<=r[14]<=r[12]-r[13] for r in parts),('sector bounds',launch))
        require(sum(r[14] for r in parts)==sum(r[7] for r in rows
                if r[1]=='[package data]' or not r[1].startswith('[')),('package totals',launch))
        require(size==markers[launch+'-exit']-markers[launch+'-start'],launch)
        require([sum(r[i] for r in rows) for i in (2,3,4,7)]==[factory,reuse,empty,size],launch)
        require(sum(r[7] for r in rows if r[1]=='[swap]')==swap,launch)
        require(sum(bool(r[5]) for r in rows)==mapped and
                all(0<=r[5]<=r[6]==samples for r in rows),launch)
        print(launch,factory,samples,size,swap)


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
