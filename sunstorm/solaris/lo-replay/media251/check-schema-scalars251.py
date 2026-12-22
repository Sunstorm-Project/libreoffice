# SPDX-License-Identifier: MPL-2.0
"""Check scalar-run expansion and invalid inputs against the actual provider."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import re
import runpy
import shutil
import subprocess
import sys

api = runpy.run_path(str(Path(__file__).with_name('schema-groups251.py')))
run = re.compile(rb'<prop sst-scalars251="([^"]+)"/>')
branch = re.compile(rb' sst-branch251="([0-9]+)"')


def expand(match):
    rows = []
    tokens = match[1].split(b' ')
    assert 1 <= len(tokens) <= 64
    for token in tokens:
        code = token[:1]
        kind = {b'b':b'boolean', b'h':b'short', b'i':b'int', b's':b'string'}[code.lower()]
        name, sep, value = token[1:].partition(b'=')
        assert re.fullmatch(rb'[a-zA-Z0-9_.-]{1,128}', name)
        attrs = b'' if code.islower() else b' oor:nillable="false"'
        content = b''
        if sep:
            if kind == b'boolean':
                value = {b'1':b'true',b'0':b'false'}[value]
            elif kind == b'string':
                assert not value
            else:
                limit = 32768 if kind == b'short' else 2147483648
                assert -limit <= int(value) < limit and str(int(value)).encode() == value
            content = b'<value>'+value+b'</value>' if value else b'<value/>'
        rows.append(b'<prop oor:name="'+name+b'" oor:type="xs:'+kind+b'"'+attrs+b'>'+content+b'</prop>')
    return b''.join(rows)


def audit(root, reference=None):
    changed = runs = props = groups = saved = 0
    for path in sorted(root.iterdir()):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        if b'sst-scalars251' not in raw:
            if reference:
                assert raw == (reference/path.name).read_bytes()
            continue
        plain = run.sub(expand, branch.sub(b'', raw))
        original = api['index'](plain, True)
        if reference:
            assert (reference/path.name).read_bytes() == original
        assert api['index'](plain, True, True) == raw
        assert branch.sub(b'', original) == plain
        groups += len(branch.findall(raw))
        for match in branch.finditer(raw):
            end = match.end()+1+int(match[1])
            assert raw[match.end():match.end()+1] == b'>' and raw[end:end+8] == b'</group>'
        changed += 1
        runs += len(run.findall(raw))
        props += sum(len(x.split()) for x in run.findall(raw))
        saved += len(original)-len(raw)
    assert (changed,groups) == (22,261) and props > runs > 0 and saved > 0
    print(changed, 'files', groups, 'groups', runs, 'runs', props, 'properties', saved, 'bytes removed')


def damaged(root, exe):
    original = (root/'main.xcd').read_bytes()
    key = b'BNumbersEnglishUS=0 BUnknownTag=0 BFontSetting=0'
    assert original.count(key) == 1
    # Hold group spans fixed. Fail after a valid provisional property.
    cases = (b'Bflag=2', b'b=1', b'Ival=2147483648', b'ival=-2147483649',
             b'hval=-32769', b'Hval=32768', b'Bdup=0 Bdup=1', b'Zfield=0',
             b'sname=a', b'if=01', b'if=-0', b'if=-', b'if=3@', b'iZ=1 ')
    with TemporaryDirectory() as temp:
        dest = Path(temp)/'registry'
        shutil.copytree(root, dest)
        for case in cases:
            bad = b'B'+b'a'*(len(key)-len(case)-4)+b'=1 '+case
            assert len(bad) == len(key)
            (dest/'main.xcd').write_bytes(original.replace(key, bad))
            subprocess.run([exe,'--invalid-scalars',dest], check=True,
                           env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
    print(len(cases), 'invalid runs each rejected twice with sibling available')


if __name__ == '__main__':
    root, exe = (Path(x).resolve() for x in sys.argv[1:])
    audit(root)
    damaged(root,exe)
