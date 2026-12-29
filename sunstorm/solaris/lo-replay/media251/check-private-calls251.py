# SPDX-License-Identifier: MPL-2.0
"""Verify the entire isolated trial against the sealed public-name package."""
from pathlib import Path
import runpy
import sys

ops = runpy.run_path(str(Path(__file__).with_name('private-calls251.py')))
require = ops['require']
audit = ops['audit']


def reject(fn,reason):
    try:
        fn()
    except ValueError as error:
        require(error.args[0]==reason, error)
        return
    raise ValueError(('accepted bad input',reason))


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
