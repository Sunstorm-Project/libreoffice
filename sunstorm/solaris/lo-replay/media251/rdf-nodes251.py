# SPDX-License-Identifier: MPL-2.0
"""Build the three UNO node factories independently of the RDF store."""
from hashlib import sha256
import os
from pathlib import Path
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
store = 'libunordflo.so'
nodes = 'libsstnodes.so'
backend = {'librdf-lo.so.0', 'libraptor2-lo.so.0', 'librasqal-lo.so.3', 'libxslt.so.1'}
values = ('CBlankNode', 'CLiteral', 'CURI')
factories = {'unoxml_'+name+'_get_implementation' for name in values}
repository = 'unoxml_rdfRepository_get_implementation'


def build(out, runtime):
    os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1', SST251_SHARED_UNWIND=str(runtime))
    import desktop251 as desk
    desk.flags += ['-Wl,-T,'+str(here/'readonly-frames251.ld')]
    desk.logs = out/'logs'
    desk.logs.mkdir(parents=True)
    objects = desk.liblists[store].read_text().split()
    folder = Path('/tmp/check/workdir/CxxObject/unoxml/source/rdf')
    if sorted(objects) != sorted(str(folder/(name+'.o')) for name in (*values, 'librdf_repository')):
        raise ValueError('review configured RDF object list')
    for name in ('control.so', nodes, store):
        if name != 'control.so':
            selected = [p for p in objects if (Path(p).stem in values) == (name == nodes)]
            desk.liblists[store] = out/(name+'.list')
            desk.liblists[store].write_text(' '.join(selected)+'\n')
        target = out/name
        if desk.link(store, out, soname=nodes if name == nodes else store,
                     omit=backend | {'libxml2.so.16'} if name == nodes else ()):
            raise RuntimeError((desk.logs/store).read_text())
        subprocess.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded',
                        '-o', out/'stripped', out/store], check=True)
        (out/'stripped').replace(target)
        (desk.logs/store).replace(desk.logs/name)


def registry(original):
    # Preserve order, constructor names and the exact registration attributes.
    ns = '{http://openoffice.org/2010/uno-components}'
    prefix = 'vnd.sun.star.expand:$LO_LIB_DIR/'
    tree = ET.fromstring(original)
    entry, = [x for x in tree if x.get('uri') == prefix+store]
    if (entry.tag != ns+'component' or
            entry.attrib != dict(loader='com.sun.star.loader.SharedLibrary',
                                 environment='gcc3', uri=prefix+store) or
            len(entry) != 4 or any(x.tag != ns+'implementation' for x in entry)
            or {x.get('constructor') for x in entry[:3]} != factories
            or entry[3].get('constructor') != repository
            or any(x.get('uri') == prefix+nodes for x in tree)):
        raise ValueError('review RDF registration')
    new = ET.Element(entry.tag, dict(entry.attrib, uri=prefix+nodes))
    new.extend(entry[:3])
    del entry[:3]
    tree.insert(list(tree).index(entry), new)
    start = original.rindex(b'<component ', 0, original.index((prefix+store).encode()))
    end = original.index(b'>', start)+1
    header = original[start:end]
    pos = original.index(b'<implementation name="librdf_Repository"', end)
    data = (original[:start]+header.replace(store.encode(), nodes.encode())+
            original[end:pos]+b'</component>'+header+original[pos:])
    if ET.tostring(ET.fromstring(data)) != ET.tostring(tree):
        raise ValueError('unexpected RDF service changes')
    return data


def verify(paths, images, closure, services, require):
    owners = {ctor: [] for ctor in factories | {repository}}
    for component in services:
        for impl in component:
            ctor = impl.get('constructor')
            if ctor in owners:
                owners[ctor].append(component.get('uri'))
    prefix = 'vnd.sun.star.expand:$LO_LIB_DIR/'
    require(all(owners[f] == [prefix+nodes] for f in factories) and
            owners[repository] == [prefix+store], 'RDF node or repository registration')
    require({nodes, store} <= images.keys() and
            paths[store].parent == paths[nodes].parent == paths['soffice.bin'].parent and
            (images[nodes].defs & owners.keys()) == factories and
            (images[store].defs & owners.keys()) == {repository} and
            images[nodes].soname == nodes and images[store].soname == store,
            'RDF factory ownership')
    require(not closure([nodes]) & (backend | {store}) and
            {'librdf-lo.so.0', 'libraptor2-lo.so.0'} <= closure([store]) and
            not any({nodes, store} & obj.needed for obj in images.values()),
            'RDF store or node library dependencies')


def validate(folder, installed, image, require):
    control, small, full = (folder/p for p in ('control.so', nodes, store))
    require(installed.read_bytes() == control.read_bytes(), 'different RDF control')
    digest = sha256()
    for f in (control, small, full):
        digest.update(f.read_bytes())
    require(digest.hexdigest() == '963824468d9777693a06caaa1670866c818c416bdded7b1ca23a808d206f9a6f', 'review RDF links')
    old, left, right = map(image, (control, small, full))
    require(all(getattr(old, field) == getattr(left, field) | getattr(right, field)
                for field in ('defs', 'refs', 'weak_refs', 'needed')) and
            left.needed == old.needed - backend - {'libxml2.so.16'} and
            right.needed == old.needed, 'changed RDF interface')


if __name__ == '__main__':
    build(*(Path(a).resolve() for a in sys.argv[1:]))
