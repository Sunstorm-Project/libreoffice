# SPDX-License-Identifier: MPL-2.0
"""Build inert host components from the exact registered constructor names."""
from collections import Counter
from pathlib import Path
import re
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET

plan = runpy.run_path(str(Path(__file__).with_name('provider-split251.py')))
groups = plan['inventory']()
expected = {symbol:lib for lib,group in groups.items() for symbol in group.values()}
desktop = plan['core']['core']
target = Path('providers')
target.mkdir()
seen = set()
rows = []
modules = {}
runs = 0
# Exercise public service lookup only when registration is unambiguous.
# Keep explicit implementation requests for ordered multi-provider services.
program = Path(sys.argv[1])
office = ET.parse(program/plan['registry']).getroot()
ure = ET.parse(program/'services.rdb').getroot()
def services(impl):
    return [s.attrib['name'] for s in impl if s.tag=='{http://openoffice.org/2010/uno-components}service']

counts = Counter(n for c in (*ure,*office) for i in c for n in services(i))
public = set()
for component in office:
    uri = component.attrib['uri']
    lib = uri.rsplit('/',1)[-1]
    if lib not in groups and lib != desktop:
        continue
    if component.attrib != {'loader':'com.sun.star.loader.SharedLibrary',
                            'environment':'gcc3','uri':plan['prefix']+lib}:
        raise ValueError(component.attrib)
    runs += 1
    for impl in component:
        symbol = impl.attrib['constructor']
        name = impl.attrib['name']
        single = impl.get('single-instance','false')
        if (not re.fullmatch(r'[A-Za-z_]\w*',symbol,re.ASCII) or symbol in seen or
                not re.fullmatch(r'[A-Za-z0-9_.:]+',name) or single not in ('true','false') or
                expected.get(symbol,desktop)!=lib):
            raise ValueError(impl.attrib)
        seen.add(symbol)
        request = name
        if lib in groups:
            unique = [n for n in services(impl) if counts[n]==1]
            if unique:
                request = unique[0]
                if not re.fullmatch(r'[A-Za-z_]\w*(?:\.\w+)*',request,re.ASCII):
                    raise ValueError(request)
                public.add(symbol)
        rows.append(f'{{"{lib}","{name}","{request}","{symbol}",{single}}},\n')
        modules.setdefault(lib,[]).append(symbol)
if not public or any(symbol not in public for symbol,lib in expected.items()
                     if lib in {'libssttempfile.so','libsstsaxwriter.so','libsstcompare.so',
                                'libsstmetareader.so','libsstpaths.so','libsstsession.so','libssturi.so'}):
    raise ValueError('missing unique public provider service')
print(len(public),'unambiguous public provider requests')
if not expected.keys()<=seen or len(rows)!=297 or runs<=len(modules):
    raise ValueError(('review constructor inventory',len(rows),runs))
Path('load-cases.hxx').write_text(''.join(rows))
# The test executable supplies an inert XInterface. No original job,
# protocol or document service code is linked into the fixture DSOs.
for lib,symbols in modules.items():
    source = """
namespace com::sun::star::uno {
class XInterface;
class XComponentContext;
class Any;
template<typename T> class Sequence;
}
using namespace com::sun::star::uno;
extern "C" XInterface* instance251(const char*,XComponentContext*,Sequence<Any> const&);
""" + ''.join(f'''extern "C" XInterface* {symbol}(XComponentContext* context, Sequence<Any> const& args)
{{ return instance251("{symbol}",context,args); }}
''' for symbol in symbols)
    subprocess.run(['c++','-std=c++20','-fPIC','-shared','-x','c++','-','-o',target/lib],
                   input=source,text=True,check=True)
Path('load-counts.hxx').write_text(f'constexpr int groups251={runs}, modules251={len(modules)};\n')
