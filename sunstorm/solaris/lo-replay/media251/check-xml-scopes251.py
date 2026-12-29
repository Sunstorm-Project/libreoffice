# SPDX-License-Identifier: MPL-2.0
"""Compare actual framework filters on installed UI streams and nested overrides."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
from xml.parsers import expat

here = Path(__file__).resolve().parent
src = Path('/src')
fw = src/'framework'
ops = runpy.run_path(str(here/'xml-scopes251.py'))
modules, out = map(lambda a:Path(a).resolve(),sys.argv[1:])
out.mkdir()
events = []
def start(name, attrs):
    assert len(attrs)%2==0
    events.extend([str(len(attrs)//2),name,*attrs])
def end(name):
    events.extend(['end',name])
def document(data):
    events.append('document')
    parser = expat.ParserCreate()
    parser.ordered_attributes = True
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(data, True)

for app in ('swriter','scalc','sdraw'):
    for kind in ('menubar','statusbar'):
        document((modules/app/kind/(kind+'.xml')).read_bytes())
document(b'<x xmlns="A" xmlns:t="T" x="a" t:x="1"><x><t:b t:x="2" xmlns:t="U" xmlns="B"><x x="b"/></t:b><t:b t:x="3"/><x xmlns=""/><x/></x></x>')
document(b'<root>'+b'<t:x xmlns:t="X">'*24+b'<x/>'*50+b'</t:x>'*24+b'</root>')
document(b'<root>'+b'<node>'*200+b'</node>'*200+b'</root>')
for name,attrs in [('bad:name',[]),('x',['q:y','z']),('x',['xmlns:','q']),
                   ('x',['xmlns:t','']),('t:',['xmlns:t','T']),('x',['xmlns:t','T','t:','v'])]:
    events.append('document')
    start(name,attrs)
assert not any('\n' in s for s in events)
fixture = ('\n'.join(events)+'\n').encode()
work = Path('/tmp/check/workdir_for_build')
lib = Path('/tmp/check/instdir_for_build/program')
env = dict(os.environ,LD_LIBRARY_PATH=str(lib),URE_BOOTSTRAP='vnd.sun.star.pathname:'+str(lib/'unorc'),
           UBSAN_OPTIONS='halt_on_error=1')
results = []
for mode in ('control','trial'):
    root = out/mode
    ops['apply'](src,root,mode=='control')
    # Test-only counters track copy operations without changing lookup semantics.
    h = (fw/'inc/xml/xmlnamespaces.hxx').read_text()
    h = h.replace('class XMLNamespaces final','''inline unsigned copies = 0, elements = 0, attributes = 0;
struct CountCopies {
    CountCopies() = default;
    CountCopies(const CountCopies&) { ++copies; }
    CountCopies(CountCopies&&) noexcept = default;
    CountCopies& operator=(const CountCopies&) { ++copies; return *this; }
    CountCopies& operator=(CountCopies&&) noexcept = default;
};
class XMLNamespaces final : private CountCopies''')
    (root/'reader/xml/xmlnamespaces.hxx').write_text(h)
    bindings = (fw/'source/fwe/xml/xmlnamespaces.cxx').read_text()
    for kind in ('Element','Attribute'):
        pos = bindings.index('{',bindings.index('XMLNamespaces::applyNSTo'+kind+'Name'))+1
        bindings = bindings[:pos]+' ++'+kind.lower()+'s;'+bindings[pos:]
    unit = (root/'changed'/(ops['filter_stem']+'.cxx')).read_text()
    (root/'reader.cxx').write_text(bindings+'\n'+unit+'\nusing namespace framework;\n')
    includes = [root,root/'reader',fw/'inc',src/'include',Path('/tmp/check/config_build'),
                work/'UnoApiHeadersTarget/udkapi/normal',work/'UnoApiHeadersTarget/offapi/normal',
                work/'UnpackedTarball/boost',work/'UnpackedTarball/icu/source/common']
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer',
                    '-fno-pie','-no-pie','-DOSL_DEBUG_LEVEL=0','-DUNX','-DLINUX','-DCPPU_ENV=gcc3',
                    '-DLIBO_INTERNAL_ONLY',*['-I'+str(i) for i in includes],here/'check-xml-scopes251.cxx',
                    '-L'+str(lib),'-l:libcomphelper.so','-l:libuno_cppuhelpergcc3.so.3',
                    '-l:libuno_salhelpergcc3.so.3','-l:libuno_cppu.so.3','-l:libuno_sal.so.3',
                    '-o',root/'test'],check=True)
    probe = subprocess.run([root/'test'],input=fixture,env=env,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
    print(mode,probe.stderr.decode().strip(),flush=True)
    probe.check_returncode()
    assert sum(line.startswith(b'!') for line in probe.stdout.splitlines())==6
    results.append((probe.stdout,[int(s) for s in probe.stderr.split() if s.isdigit()]))
assert results[0][0]==results[1][0]
assert len(results[0][1])==len(results[1][1])==3
assert all(after<before for before,after in zip(results[0][1],results[1][1]))
print(len(results[0][0].splitlines()),'identical callbacks and errors')
