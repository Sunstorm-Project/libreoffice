# SPDX-License-Identifier: MPL-2.0
"""Skip repeated library requests made by the private desktop plug-ins."""
from collections import Counter
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
merged = runpy.run_path(str(here/'merged-deps251.py'))
utilities = runpy.run_path(str(here/'service-bindings251.py'))['utilities']
Image, require = merged['Image'],merged['require']
main = 'soffice.bin'
# Do not touch thread selection, C runtime initialization, Motif or X.
eligible = frozenset(('libnsl.so.1','libsocket.so.1','libm.so.1',
                      'libw.so.1','libdl.so.1','libposix4.so.1'))


bundled = frozenset(('libpixman-1.so.0','libuno_salhelpergcc3.so.3'))


def deps(data):
    _,tags,string,_ = merged['dynamic'](data)
    return [string(value) for tag,value in tags if tag==1]


def candidates(dependencies, imports, anchors, definitions):
    # The provider must already be an immediate dependency of the main
    # executable and of an earlier, unchanged prerequisite of this client.
    witnessed = set()
    removed = set()
    for name in dependencies:
        if name in witnessed and name in definitions and imports.isdisjoint(definitions[name]):
            removed.add(name)
        witnessed.update(anchors.get(name,()))
    return removed


def prepare(tree,sdk):
    program = tree/'libreoffice/program'
    paths = {p.name:p for p in program.iterdir() if p.is_file() and '.so' in p.name}
    paths[main] = program/main
    sal = 'libuno_sal.so.3'
    normal = Image(paths[sal])
    paths[sal] = tree/'pipewake'/sal
    images = {name:Image(path) for name,path in paths.items()}
    protected,_ = utilities(tree,program)
    todo = [main]
    initial = {}
    while todo:
        name = todo.pop()
        if name in initial or name not in images:
            continue
        initial[name] = images[name].needed
        todo.extend(initial[name])
    # Both launchers must supply the same witness when the client uses SAL.
    initial[sal] = initial[sal] & normal.needed
    require(eligible<=initial[main] and eligible.isdisjoint(paths),'review desktop SDK dependencies')
    definitions = {}
    for name in sorted(eligible):
        path = next((directory/name for directory in sdk if (directory/name).is_file()),None)
        require(path,('missing system library',name))
        provider = Image(path)
        require(provider.soname==name and provider.defs,('invalid system provider',name))
        definitions[name] = provider.defs
    require(bundled<=initial[main] and bundled<=images.keys(), 'missing resident provider')
    for name in bundled:
        require(images[name].soname==name and images[name].defs,('invalid resident provider',name))
        definitions[name] = images[name].defs
    removed = Counter()
    clients = 0
    for name in sorted(paths.keys()-protected-initial.keys()):
        before = images[name]
        if not before.needed.intersection(definitions):
            continue
        data = paths[name].read_bytes()
        _,tags,_,_ = merged['dynamic'](data)
        # Exported version hierarchies belong to the UNO runtime. Keep
        # their original links. compact() also rejects versioned requests,
        # positional tags and unsupported metadata on any changed client.
        if 0x6ffffffc in dict(tags) or 0x6ffffffd in dict(tags):
            continue
        old = deps(data)
        drop = candidates(old,before.refs | before.weak_refs,initial,definitions)
        if not drop:
            continue
        result = merged['compact'](data,drop,None)
        require(deps(result)==[k for k in old if k not in drop],('dependency order',name))
        removed.update(drop)
        clients += 1
        yield name,result
    require(set(removed)==definitions.keys() and clients>0,'review desktop link coverage')
    print('duplicate library requests removed',clients,sum(removed.values()),sorted(removed.items()))


def resident_clients(tree):
    """Remove only empty forwarding hops from private, late-loaded libraries."""
    program = tree/'libreoffice/program'
    paths = {f.name:f for f in program.iterdir() if f.is_file() and
             (f.name==main or '.so' in f.name)}
    images = {name:Image(path) for name,path in paths.items()}
    # The main program explicitly imports the adapter's binding token.
    # Keep every compatibility DSO installed for direct module requests.
    core = merged['core']
    adapter = images[core]
    require(core in images[main].needed and not adapter.needed and
            images[main].refs & adapter.defs, 'missing resident adapter')
    stubs = {name for name,obj in images.items() if merged['forwarder'](paths[name],obj)}
    require(set(merged['anchors']) <= stubs, 'unverified forwarding library')
    protected,_ = utilities(tree,program)
    pending = [main]
    # Follow both normal and pipewake SAL dependencies, even when they differ.
    pending.extend(Image(tree/'pipewake/libuno_sal.so.3').needed)
    initial = set()
    while pending:
        name = pending.pop()
        if name not in initial and name in images:
            initial.add(name)
            pending.extend(images[name].needed)
    require(not stubs.intersection(initial), 'forwarder in initial load')
    removed = Counter()
    for name in sorted(paths.keys()-protected-initial):
        obj = images[name]
        aliases = obj.needed & stubs
        if not aliases:
            continue
        require(len(aliases)==1 and aliases.issubset(merged['anchors']),
                ('uncoalesced dependencies',name))
        require(not merged['markers'].intersection(obj.refs | obj.weak_refs),
                ('forwarder marker import',name))
        raw = paths[name].read_bytes()
        result = merged['compact'](raw,aliases,None)
        require(deps(result)==[lib for lib in deps(raw) if lib not in aliases],
                ('changed library order',name))
        removed.update(aliases)
        yield name,result
    require(set(removed)==set(merged['anchors']), 'review forwarding coverage')
    print('resident forwarding requests removed',sum(removed.values()),sorted(removed.items()))
