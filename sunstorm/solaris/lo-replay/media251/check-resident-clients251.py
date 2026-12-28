# SPDX-License-Identifier: MPL-2.0
"""Compare private loader requests from ELF sections under both launchers."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
sdk = runpy.run_path(str(here/'check-direct-sdk251.py'))
ops, records, order, check = (sdk[k] for k in ('ops','records','order','check'))
main, sal = sdk['main'],sdk['sal']
merged = ops['merged']


def compare(tree):
    program = tree/'libreoffice/program'
    paths = {f.name:f for f in program.iterdir() if f.is_file() and
             (f.name==main or '.so' in f.name)}
    changes = dict(ops['resident_clients'](tree))
    check({'libswlo.so','libsclo.so','libsdlo.so','libvclplug_genlo.so'}<=changes.keys(),
          'missing application clients')
    tools = []
    for path in tree.rglob('*'):
        if not path.is_file() or path==paths[main]:
            continue
        with path.open('rb') as stream:
            header = stream.read(18)
        if header.startswith(b'\x7fELF') and (header[17]==2 or path.parent!=program):
            tools.append(ops['Image'](path).needed)
    anchors = set(merged['anchors'])
    for alias in anchors:
        obj = ops['Image'](paths[alias])
        check(obj.needed=={merged['core']} and obj.defs==merged['markers'] and
              not obj.refs and not obj.weak_refs,alias)
    for name,data in changes.items():
        original = paths[name].read_bytes()
        start,end,tags,before = records(original)
        left,right,after,current = records(data)
        check((start,end)==(left,right) and len(data)==len(original) and
              data[:start]==original[:start] and data[end:]==original[end:],name)
        needed = iter(before)
        expected = [(tag,index) for tag,index in tags if tag!=1 or next(needed) not in anchors]
        check(after==expected+[(0,0)] and current==[n for n in before if n not in anchors],name)
    for variant in (program/sal,tree/'pipewake'/sal):
        paths[sal] = variant
        old = {n:records(path.read_bytes())[3] for n,path in paths.items()}
        new = {**old,**{n:records(data)[3] for n,data in changes.items()}}
        protected = {n for roots in tools for n in order(old,roots)}
        check(protected.isdisjoint(changes),'utility overlap')
        check(all(order(old,roots)==order(new,roots) for roots in tools),'utility order')
        check({n for n in old if anchors.intersection(old[n])}-protected==changes.keys(),
              'incomplete private client coverage')
        check(merged['core'] in old[main] and order(old,[main])==order(new,[main]),main)
        for name in old:
            roots = [main,name]
            # Explicit dlopen of a compatibility name still reaches the same adapter.
            prior = order(old,roots)
            expected = prior if name in protected else [n for n in prior if n not in anchors or n==name]
            check(order(new,roots)==expected,
                  ('changed desktop lookup order',variant,name))
        for app in ('libswlo.so','libsclo.so','libsdlo.so'):
            roots = [main,'libbootstraplo.so','libvclplug_genlo.so',app]
            active = order(old,roots)
            check(order(new,roots)==[n for n in active if n not in anchors],app)
            print(variant.parent.name,app,'requests removed',len(set(active)&changes.keys()))
    print(len(changes),'clients,',len(old),'roots,',len(tools),'protected tools and external libraries')
    return changes


if __name__=='__main__':
    compare(Path(sys.argv[1]).resolve())
