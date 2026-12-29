# SPDX-License-Identifier: MPL-2.0
"""Replay packaged registry rows against old and new inline group lifetimes."""
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
src,registry = map(Path,sys.argv[1:])
reader = runpy.run_path(str(here/'config-reader251.py'))
records = runpy.run_path(str(here/'config-records251.py'))
fields = runpy.run_path(str(here/'filter-fields251.py'))
groups = {4:{},6:{},0:{}}
for path in sorted(registry.rglob('*.xcd')):
    raw = path.read_bytes()
    if b'sst-fields251' not in raw:
        continue
    fields['restored'](raw)
    # Compare the earlier record layout independently of the current encoding.
    raw = fields['plain'](raw)
    nodes = ET.fromstring(raw).findall('.//node[@sst-fields251]')
    for hit,node in zip(fields['field'].finditer(raw),nodes,strict=True):
        start = raw.rindex(b'<node ',0,hit.start())
        row = raw[start:hit.end()+int(hit[1])+7]
        assert not re.search(rb'[\r\n]',row)
        name = node.attrib[fields['oor']+'name']
        count = hit[2].count(b':')
        if name in groups[count]:
            raise ValueError(('duplicate row',count,name))
        groups[count][name] = str(count).encode()+row+b'\n'
if [len(groups[n]) for n in (4,6,0)] != [243,185,238] or not groups[0].keys() <= groups[4].keys():
    raise ValueError('review filter record fixture')
# Attach each UIName overlay to its original filter even if filesystem
# and language file enumeration orders differ.
data = [groups[4][n] for n in groups[0]]
data.extend(v for n,v in groups[4].items() if n not in groups[0])
data.extend(groups[6].values())
data.extend(groups[0].values())


def method(text,sig):
    i = text.index(sig)
    return text[i:text.index('\n}',i)+2]


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    for f in ['valueparser.hxx','valueparser.cxx','xcuparser.cxx','groupnode.hxx','compact251.hxx']:
        shutil.copyfile(src/f,root/f)
    reader['apply'](root)
    for trial in (False,True):
        if trial:
            records['apply'](root)
        h = (root/'groupnode.hxx').read_text()
        s = (root/'xcuparser.cxx').read_text()
        if trial:
            s = runpy.run_path(str(here/'config-spans251.py'))['parser'](s)
        (root/'state.inc').write_text(h[h.index('struct FilterPart251 {'):h.index('class GroupNode : public Node')])
        code = [method(s, sig) for sig in ('static void badFields251(', 'static unsigned fieldNumber251(',
            'static css::uno::Sequence<css::uno::Any> standardFields251(' if trial else 'static bool standardFields251(',
            'static css::uno::Sequence<css::uno::Any> projectType251(FilterRecord251& record',
            'css::uno::Sequence<css::uno::Any> GroupNode::discovery251(')]
        assert code[1].startswith('static unsigned fieldNumber251(')
        code[1] = code[1].replace('{','{ ++numbers;',1)
        (root/'read.inc').write_text('\n'.join(code))
        flags = ['-DTRIAL'] if trial else []
        subprocess.run(['clang++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',*flags,
                        '-I'+temp,here/'check-config-records251.cxx','-o',root/'check'],check=True)
        subprocess.run([root/'check'],input=b''.join(data),check=True)
