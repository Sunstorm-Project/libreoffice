# SPDX-License-Identifier: MPL-2.0
"""Replay the desktop dependency pass using an independent ELF section reader."""
from collections import deque
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'direct-sdk251.py'))
check,main = ops['require'],ops['main']
sal = 'libuno_sal.so.3'


def records(data):
    # Inspect sections independently of the stage's program-header parser.
    start, = struct.unpack_from('>I',data,32)
    size,count = struct.unpack_from('>HH',data,46)
    check(size==40,'section width')
    sections = list(struct.iter_unpack('>10I',data[start:start+size*count]))
    dyn, = [s for s in sections if s[1]==6]
    names = sections[dyn[6]]
    table = data[names[4]:names[4]+names[5]]
    begin,end = dyn[4],dyn[4]+dyn[5]
    tags = list(struct.iter_unpack('>II',data[begin:end]))
    def name(i):
        return table[i:table.index(0,i)].decode('ascii')
    return begin,end,tags,[name(i) for tag,i in tags if tag==1]


def order(graph,roots):
    pending = deque(roots)
    seen = {}
    while pending:
        name = pending.popleft()
        if name not in seen:
            seen[name] = None
            pending.extend(graph.get(name,()))
    return list(seen)


def compare(old,new,changes,paths,definitions):
    initial = set(order(old,[main]))
    check(not initial.intersection(changes),'changed initial closure')
    for name in old:
        check(set(order(old,[name]))==set(order(new,[name])),('dependency lost',name))
        check(order(old,[main,name])==order(new,[main,name]),('desktop order',name))
    for name,data in changes.items():
        obj = ops['Image'](paths[name])
        prior = paths[name].read_bytes()
        start,end,tags,before = records(prior)
        left,right,after,current = records(data)
        check((start,end)==(left,right) and len(data)==len(prior) and
              data[:start]==prior[:start] and data[end:]==prior[end:],('other ELF change',name))
        drop = set(before)-set(current)
        check(drop and drop<=definitions.keys(),('unexpected provider',name))
        for lib in drop:
            check(lib in old[main] and any(lib in old.get(dep,()) and dep in initial
                  for dep in before[:before.index(lib)]),('no prior path',name,lib))
            check(not definitions[lib].intersection(obj.weak_refs | obj.refs),('used provider',name,lib))
        needed = iter(before)
        expected = [(tag,index) for tag,index in tags if tag!=1 or next(needed) not in drop]
        check(after==expected+[(0,0)]*len(drop),('tag order or padding',name))


def run(tree,sdk):
    program = tree/'libreoffice/program'
    paths = {f.name:f for f in program.iterdir() if f.is_file() and
             (f.name==main or '.so' in f.name)}
    definitions = {k:ops['Image'](next(d/k for d in sdk if (d/k).is_file())).defs
                   for k in ops['eligible']}
    definitions.update({k:ops['Image'](paths[k]).defs for k in ops['bundled']})
    changes = dict(ops['prepare'](tree,sdk))
    check({'libswlo.so','libsclo.so','libsdlo.so','libvclplug_genlo.so'}<=changes.keys(),
          'missing editor clients')
    # Ensure that all other ELF executables and non-program libraries
    # remain independent of changes, including the cache generation tool.
    tools = []
    for path in tree.rglob('*'):
        if not path.is_file() or path==paths[main]:
            continue
        with path.open('rb') as f:
            header = f.read(18)
        if header.startswith(b'\x7fELF') and (header[17]==2 or path.parent!=program):
            tools.append(ops['Image'](path).needed)
    for variant in (program/sal,tree/'pipewake'/sal):
        paths[sal] = variant
        old = {n:records(path.read_bytes())[3] for n,path in paths.items()}
        new = dict(old)
        for n,body in changes.items():
            new[n] = records(body)[3]
        check(all(not set(order(old,roots)).intersection(changes) for roots in tools),'tool dependency')
        compare(old,new,changes,paths,definitions)
    # A later occurrence of the prerequisite, a missing prerequisite or
    # a matching import must prevent even a syntactically valid removal.
    choose = ops['candidates']
    defs = {'lib':{'strong','weak'}}
    anchor = {'parent':{'lib'}}
    check(choose(['parent','lib'],set(),anchor,defs)=={'lib'},'missing trim')
    for imports in ({'strong'},{'weak'}):
        check(not choose(['parent','lib'],imports,anchor,defs),'import hidden')
    for files in (['lib'],['lib','parent']):
        check(not choose(files,set(),anchor,defs),'order lost')
    print(tree.parent.name,len(old),'desktop roots, both SAL variants,',len(tools),'protected tools')
    for app in ('libswlo.so','libsclo.so','libsdlo.so'):
        active = order(old,[main,app,'libbootstraplo.so','libvclplug_genlo.so'])
        print(app,'fewer requests in static closure',sum(len(old[k])-len(new[k]) for k in active if k in old))


if __name__=='__main__':
    run(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
