# SPDX-License-Identifier: MPL-2.0
"""Verify the entire isolated trial against the sealed public-name package."""
from collections import Counter
from pathlib import Path
import struct
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'private-calls251.py'))
require = ops['require']
audit = ops['audit']


def reject(fn,reason):
    try:
        fn()
    except ValueError as error:
        require(error.args[0]==reason, error)
        return
    raise ValueError(('accepted bad input',reason))


def call_relocations(images, mapped, names):
    # Count the assignments the loader can encounter separately from
    # symbol-table rows left after binding class pointers into the file.
    calls = runpy.run_path(str(here/'resident-calls251.py'))
    core = ops['core']
    targets = calls['stage']['targets'](mapped[core])
    renamed = set(names.values())
    require(renamed <= targets.keys(), 'non-executable private target')
    totals = Counter()
    for path, image in mapped.items():
        if path == core:
            continue
        imports = {i for i,n in enumerate(image.names) if n in renamed}
        used = set()
        for section in ('.rela.plt', '.rela.dyn'):
            if section not in image.sec:
                continue
            data = image.bytes(section)
            require(data == images[path].bytes(section), 'changed relocation records')
            entries = struct.iter_unpack('>III', data)
            if section == '.rela.plt':
                for (_,info,_), (at,offset,target) in zip(entries, calls['slots'](image,targets), strict=True):
                    index = info >> 8
                    if index not in imports:
                        continue
                    used.add(index)
                    require(target is not None, 'unverified private call')
                    hi,jump = image.unpack('II',at)
                    require(images[path].unpack('II',at)==(hi,jump), 'changed PLT')
                    if (hi,jump) == calls['unresolved'](offset):
                        totals['lazy'] += 1
                    else:
                        require(hi >> 22 == 12 and jump & 0xfffffc00 == 0x81c06000
                                and ((hi & 0x3fffff)<<10)+(jump & 1023)==target,
                                'wrong fixed private call')
                        totals['fixed'] += 1
            else:
                for _,info,addend in entries:
                    index = info >> 8
                    if index in imports:
                        require(info & 255 in (3,20) and addend==0, 'review private data relocation')
                        used.add(index)
                        totals['eager'] += 1
        totals['referenced'] += len(used)
        totals['no_relocations'] += len(imports-used)
    return totals


def verify(source,trial,*sdk):
    original,actual = (audit['manifest'](d) for d in (source,trial))
    require(original.keys()==actual.keys(),'changed package inventory')
    old,names = ops['inventory'](source/'tree',original,sdk)
    ops['check_names'](old,names)
    changed = {p for p in original if original[p]!=actual[p]}
    require(changed=={p for p,e in old.items() if not names.keys().isdisjoint(e.names)},
            'partial package or unrelated change')
    new = {}
    for p in changed:
        require(original[p][1]==actual[p][1], ('mode changed',p))
        before = old[p]
        after = new[p] = type(before)((trial/'tree'/p).read_bytes())
        require(after.b==ops['rewrite'](before,names).b, ('different trial image',p))
    ops['bindings'](old,new,names)
    print('private import routes',dict(call_relocations(old,new,names)))
    audit['check'](trial/'tree',sdk)
    a,b = list(names)[:2]
    bad = names[a][:-1]+(b'A' if names[a][-1:]!=b'A' else b'B')
    for pair in ({a:names[a],b:names[a]}, {a:b}, {b'unknown':names[a]}):
        reject(lambda:ops['check_names'](old,pair),'non-unique private names')
    reject(lambda:ops['check_names'](old,{a:bad}),'changed loader hash')
    for lib in (*ops['lookup']['apps'],'libvclplug_genlo.so','libpdffilterlo.so'):
        p = ops['program']/lib
        reject(lambda:ops['bindings'](old,{**new,p:old[p]},names),('mixed package',p))
    print('Full trial verified, four invalid name maps and five mixed libraries rejected')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
