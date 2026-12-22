# SPDX-License-Identifier: MPL-2.0
"""Verify unmarked bytes, first use, replay, failure isolation and overrides."""
from pathlib import Path
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

plan = runpy.run_path(str(Path(__file__).with_name('branch-index251.py')))
exe, original, marked = (Path(p).resolve() for p in sys.argv[1:])
token = re.compile(rb' sst-default251="([1-9][0-9]{0,4})"')
paths = []
spans = []
assert {p.name for p in original.iterdir()} == {p.name for p in marked.iterdir()}
for path in sorted(original.iterdir()):
    if path.is_dir():
        continue
    before = path.read_bytes()
    raw = (marked/path.name).read_bytes()
    assert token.sub(b'', raw) == before
    if before == raw:
        continue
    key = path.name.removeprefix(plan['office']).removesuffix('.tree251')
    assert plan['index'](before, key) == raw
    try:
        plan['index'](raw, key)
        raise AssertionError('accepted double indexing')
    except ValueError:
        pass
    if key == 'Calc':
        start = b'<node oor:name="UnitConversion"'
        assert before.count(start) == 1
        for change in (before.replace(start, start+b' oor:finalized="true"'),
                       before.replace(b'<value>EUR</value>', b'<value oor:external="provider"/>'),
                       before.replace(start, b'<node oor:name="Unexpected"')):
            assert before != change
            try:
                plan['index'](change, key)
                raise AssertionError('accepted incompatible defaults')
            except ValueError:
                pass
    for m in token.finditer(raw):
        a = raw.rindex(b'<node ', 0, m.start())
        b = m.end()+1+int(m[1])+7
        assert raw[m.end():m.end()+1] == b'>' and raw[b-7:b] == b'</node>'
        node = ET.fromstring(raw[a:b].replace(b'<node ', b'<node xmlns:oor="http://openoffice.org/2001/registry" ', 1))
        name = node.attrib[plan['name']]
        assert len(node.findall('.//prop')) == plan['defaults'][key][name]
        paths.append('component '+plan['office']+key+' '+name)
        spans.append((path.name, b-a))
assert sorted(paths) == sorted('component '+plan['office']+k+' '+n for k,names in plan['defaults'].items() for n in names)
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    bad = base/'bad'
    shutil.copytree(marked, bad)
    target = bad/'org.openoffice.Office.Calc.tree251'
    raw = target.read_bytes()
    old = b'<node oor:name="CR2" oor:op="replace">'
    assert raw.count(old) == 1
    target.write_bytes(raw.replace(old, old.replace(b'replace', b'invalid')))
    override = base/'override/res'
    override.mkdir(parents=True)
    (override/'test.xcd').write_text("""<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office" oor:name="Calc">
<node oor:name="UnitConversion"><node oor:name="CR1">
<prop oor:name="Factor"><value>31.25</value></prop></node></node>
</oor:component-data></oor:data>""")
    (base/'paths').write_text(''.join(x+'\n' for x in paths))
    result = subprocess.run([exe, '--defaults', original, marked, base/'paths', bad, override.parent],
                            env=dict(os.environ, SST251_UI_TRACE='1', UBSAN_OPTIONS='halt_on_error=1'),
                            stderr=subprocess.PIPE, text=True)
    log = result.stderr
    if result.returncode:
        print(log[-1250:], file=sys.stderr)
        result.check_returncode()
    unused, used = log.split('begin requested branches\n')
    first, rest = used.split('finished branch pass 0\n')
    repeat, extra = rest.split('finished branch pass 1\n')
    assert 'defaults251 ' not in unused+repeat
    reads = [(Path(k).name, int(n)) for k,n in re.findall(r'^defaults251 (\S+) (\d+)$',first,re.M)]
    assert sorted(reads) == sorted(spans)
    assert extra.count('defaults251 ') == 1
    print(len(paths), 'branches,', sum(n for _,n in spans), 'bytes. No unused or duplicate replays.')
