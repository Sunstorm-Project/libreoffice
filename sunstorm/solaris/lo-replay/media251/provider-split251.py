# SPDX-License-Identifier: MPL-2.0
"""Separate optional UNO implementations at their existing constructor boundary."""
from pathlib import Path
import re
import runpy
import sys
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
fonts = runpy.run_path(str(here/'font-subset251.py'))
core = runpy.run_path(str(here/'resident-core251.py'))
require = core['require']
prefix = core['prefix']
original = prefix + core['core']
registry = 'services/services.rdb'

# This built-in parser stores neither context nor per-call state. Let each
# manager share it on first use. Never apply this to a replacement registered
# for the same service, or to context-dependent URI and locale factories.
parser_impl = 'com.sun.star.comp.framework.URLTransformer'
parser_ctor = 'com_sun_star_comp_framework_URLTransformer_get_implementation'
parser_xml = (f'<implementation name="{parser_impl}" constructor="{parser_ctor}">'
              '<service name="com.sun.star.util.URLTransformer"/></implementation>').encode()
shared_parser = parser_xml.replace(b'"><service', b'" single-instance="true"><service')


def inventory():
    groups = {}
    for line in (here/'provider-split251.list').read_text().splitlines():
        module, obj, name = line.split()
        require(re.fullmatch(r'libsst[a-z]+\.so', module) and
                re.fullmatch(r'objects/(?:[A-Za-z0-9_]+/)+[A-Za-z0-9_]+\.o', obj) and
                re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name), line)
        require(not any(obj in rows or name in rows.values()
                        for rows in groups.values()), ('duplicate provider', line))
        groups.setdefault(module, {})[obj] = name
    require(groups, 'empty provider plan')
    return groups


def rows(blob):
    for component in ET.fromstring(blob):
        for impl in component:
            yield component.attrib, ET.tostring(impl), impl.get('constructor')


def partition(blob, groups):
    # Split adjacent runs in place. Moving a whole group to the end would
    # change the precedence of services with more than one implementation.
    owners = {name:prefix+module for module, group in groups.items() for name in group.values()}
    prior = list(rows(blob))
    require(not any(attrs['uri'] in owners.values() for attrs,_,_ in prior),
            'already split registry')
    found = set()
    def split(match):
        head, body = match.groups()
        if original.encode() not in head:
            return match[0]
        parts = re.findall(rb'<implementation [^>]*?/>|<implementation [^>]*>.*?</implementation>',body,re.S)
        require(parts and b''.join(parts)==body, 'review implementation XML')
        out = []
        last = None
        for raw in parts:
            name = ET.fromstring(raw).get('constructor')
            target = owners.get(name,original)
            if target != original:
                require(name not in found, ('duplicate constructor',name))
                found.add(name)
            if last != target:
                if last:
                    out.append(b'</component>')
                out.append(head.replace(original.encode(),target.encode()))
                last = target
            out.append(raw)
        return b''.join(out)+b'</component>'
    result = re.sub(rb'(<component [^>]+>)(.*?)</component>',split,blob,flags=re.S)
    require(found==owners.keys(), ('unmatched constructors',owners.keys()-found))
    for (attrs,impl,name),(current,actual,_) in zip(prior,rows(result),strict=True):
        require(impl==actual and current==dict(attrs,uri=owners.get(name,attrs['uri'])),
                ('registration order or implementation changed',name))
    # Check the owner as well as the spelling before changing lifetime.
    require([attrs['uri'] for attrs,_,ctor in prior if ctor == parser_ctor] == [original]
            and result.count(parser_xml) == 1, 'review URL transformer registration')
    return result.replace(parser_xml, shared_parser)


def libraries():
    return (*inventory(),fonts['library'])


def prepare(profile, linked, program, dest):
    groups = inventory()
    selected = {profile/obj for group in groups.values() for obj in group}
    body = (linked/'body').read_text().splitlines()
    require(all(body.count(str(obj))==1 and obj.is_file() for obj in selected),
            'expected one copy of each provider input')
    result = partition((program/registry).read_bytes(),groups)
    (dest/'services').mkdir()
    (dest/registry).write_bytes(result)
    retained = core['interface'](dest/registry)
    moved = {name for group in groups.values() for name in group.values()}
    require(set(retained).isdisjoint(moved) and
            sorted(retained+list(moved))==core['interface'](program/registry),
            'incomplete service adapter')
    core['generate'](retained,dest)
    # Keep the original archive position so shaping is resolved by the
    # same libharfbuzz.a, with no second copy in the export provider.
    archive = str(profile/fonts['subset'])
    shaping = str(profile/fonts['core'])
    require(body.count(archive)==body.count(shaping)==1 and body.index(archive)<body.index(shaping),
            'review HarfBuzz archive order')
    fonts['build'](profile,dest)
    body[body.index(archive)] = str(dest/'subset-client.o')
    (dest/'body').write_text(''.join(x+'\n' for x in body if Path(x) not in selected))
    # The new executable must not reclaim an object through a linker selector.
    order = (linked/'order.ld').read_text().splitlines()
    generated = {linked/name:dest/name for name in ('entry.o','bind.o')}
    kept = []
    for line in order:
        if archive in line:
            continue
        path = Path(line.strip().split('(',1)[0])
        if path not in selected:
            if path in generated:
                line = line.replace(str(path)+'(',str(generated[path])+'(')
            kept.append(line+'\n')
    (dest/'order.ld').write_text(''.join(kept))
    # Reuse the desktop's weak C++ exports so the loader can interpose
    # shared exception types and template state across library boundaries.
    stage = runpy.run_path(str(here/'resident-stage251.py'))
    exe = stage['Executable']((linked.parent/'pooled/trial/soffice.bin').read_bytes())
    weak = sorted(n.decode() for n,s in zip(exe.names,exe.sy,strict=True)
                  if s[-1] and s[3] in (33,34) and n.startswith(b'_Z'))
    require(all(re.fullmatch(r'\w+',n) for n in weak),'invalid C++ export')
    for module, group in groups.items():
        (dest/(module+'.objects')).write_text(''.join(str(profile/o)+'\n' for o in group))
        (dest/(module+'.map')).write_text('{ global:\n'+''.join(
            '  '+name+';\n' for name in [*group.values(), *weak])+'local: *; };\n')
    print(len(moved),'deferred constructors in',len(groups),'libraries,',len(retained),'retained')


if __name__=='__main__':
    prepare(*(Path(x).resolve() for x in sys.argv[1:]))
