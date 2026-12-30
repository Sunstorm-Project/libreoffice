# SPDX-License-Identifier: MPL-2.0
"""Audit a provider split against its unspecialized desktop and registry."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
plan = runpy.run_path(str(here/'provider-split251.py'))
stage = runpy.run_path(str(here/'resident-stage251.py'))
require, Image = stage['check'], stage['Image']


def exports(elf):
    return {n.decode():s[3:5] for n,s in zip(elf.names,elf.sy,strict=True)
            if n and s[-1]}


def boundaries(groups, rows, images):
    # Check the installed images after binding and visibility changes too.
    # A strong or weak reference from a different library can defeat
    # on-demand loading even without a direct DT_NEEDED entry.
    owners = {symbol:module for module,group in groups.items() for symbol in group.values()}
    found = set()
    for attrs,_,symbol in rows:
        uri = attrs['uri']
        if symbol in owners:
            require(symbol not in found and uri==plan['prefix']+owners[symbol],
                    ('misdirected constructor',symbol))
            found.add(symbol)
        else:
            require(uri.rsplit('/',1)[-1] not in groups, ('unplanned provider entry',uri,symbol))
    require(found==owners.keys() and groups.keys()<=images.keys(), 'incomplete provider set')
    # A new import here can silently bring a second subsystem into
    # memory on the first operation. Include the names of SDK leaves,
    # even though their implementations live outside the package.
    pending = [stage['main']]
    resident = set()
    while pending:
        name = pending.pop()
        if name not in resident:
            resident.add(name)
            if name in images:
                pending.extend(images[name].needed)
    fonts = plan['fonts']
    lib = fonts['library']
    require(lib in images and images[lib].soname==lib and images[lib].defs=={fonts['entry']},
            'missing or incompatible subset provider')
    require(images[lib].needed<=resident and not any(n.startswith('hb_') for n in
            images[lib].refs | images[lib].weak_refs), 'unexpected subset engine dependency')
    for name,image in images.items():
        require(lib not in image.needed and fonts['entry'] not in image.refs | image.weak_refs,
                ('eager subset provider',name))
        require(not groups.keys() & image.needed, ('eager provider',name))
        if name in groups:
            require(image.needed <= resident, ('extra provider dependency',name,image.needed-resident))
        require(not owners.keys() & (image.refs | image.weak_refs), ('constructor import',name))
        expected = set(groups.get(name,{}).values())
        require(owners.keys() & image.defs == expected, ('constructor exports',name))


def installed(program):
    images = {}
    for path in program.iterdir():
        if path.is_file():
            with path.open('rb') as stream:
                if stream.read(4)==b'\x7fELF':
                    images[path.name] = Image(path)
    boundaries(plan['inventory'](),plan['rows']((program/plan['registry']).read_bytes()),images)
    data = (program/stage['main']).read_bytes()
    require(all(plan['fonts'][key].encode()+b'\0' in data for key in ('library','entry')),
            'unmatched desktop subset loader')
    return images


def check(before, program, sdk):
    groups = plan['inventory']()
    registry = plan['registry']
    expected = plan['partition']((before/registry).read_bytes(),groups)
    require(expected==(program/registry).read_bytes(), 'wrong provider registry')
    require(not any((before/m).exists() for m in groups), 'provider name collision')
    stage['verify'](before)
    stage['verify'](program)
    runpy.run_path(str(here/'service-bank251.py'))['verify'](program)
    main = stage['main']
    old,new = [exports(stage['Executable']((p/main).read_bytes())) for p in (before,program)]
    require(Image(before/main).needed==Image(program/main).needed,'changed startup dependencies')
    require(all(old[n]==new[n] for n in old.keys() & new.keys()), 'desktop binding changed')
    removed = old.keys()-new.keys()
    added = new.keys()-old.keys()
    moved = {n for group in groups.values() for n in group.values()}
    require(moved<=removed, 'provider still in executable')
    # Only private, weak getTypes caches may follow their owners. No RTTI,
    # vtables or unreviewed symbols may vanish from the desktop.
    caches = removed-moved
    require(all(old[n]==(33,0) and n.startswith(('_ZZN10comphelper23WeakComponentImplHelper',
                '_ZGVZN10comphelper23WeakComponentImplHelper')) and
                n.endswith('8getTypesEvE9aTypeList') for n in caches), sorted(caches))
    require(all((new[n]==(34,0) and n.startswith(('_ZNSt10_Hashtable','_ZNKSt10_Hashtable'))
                 and '7graphic8XGraphic' in n) or
                (new[n]==(33,0) and n.endswith('4tree9XTreeNodeEEEE7s_pTypeE'))
                for n in added), sorted(added))
    owners = {}
    for module, group in groups.items():
        path = program/module
        image = Image(path)
        require(image.soname==module, ('wrong provider name',module))
        symbols = exports(stage['Elf'](path.read_bytes()))
        strong = {n for n,v in symbols.items() if v==(18,0)}
        require(strong==set(group.values()), ('wrong constructor ownership',module,strong))
        for n,v in symbols.items():
            require(old.get(n)==v and (n in strong or v in ((33,0),(34,0))),
                    ('provider ABI',module,n))
            if n in caches:
                require(n not in owners, ('duplicate cache',n))
                owners[n] = module
    require(caches==owners.keys(), ('lost caches',caches-owners.keys()))
    for name,image in installed(program).items():
        affected = (removed | added) & (image.refs | image.weak_refs)
        if name not in groups and name!=main:
            affected |= (removed | added) & image.defs
        require(not affected, ('desktop ABI consumer',name,sorted(affected)))
    plan['core']['audit']['check'](program.parents[1],sdk)
    print(len(moved),'constructors,',len(caches),'private cache symbols,',
          len(added),'new weak desktop symbols, no direct consumers')


if __name__=='__main__':
    prior,current,*sdk = [Path(s).resolve() for s in sys.argv[1:]]
    if not sdk:
        raise SystemExit('expected reference program, candidate program and SDK library paths')
    check(prior,current,sdk)
