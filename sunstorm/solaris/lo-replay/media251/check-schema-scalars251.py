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
members = re.compile(rb'<prop sst-members251="([^"]+)"/>')
branch = re.compile(rb' sst-(?:branch|sets)251="([0-9]+)"')


def expand(match):
    rows = []
    tokens = match[1].split(b' ')
    assert 1 <= len(tokens) <= 64
    for token in tokens:
        group = None
        if match.re is members:
            group, token = token.split(b'/')
            assert re.fullmatch(rb'[a-zA-Z0-9_.-]{1,128}', group)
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
        if group is not None:
            rows[-1] = b'<group oor:name="' + group + b'">' + rows[-1] + b'</group>'
    return b''.join(rows)


def small_groups():
    # The small declarations are safe only inside an indexed ancestor.
    # Exact one-field groups belong to the parent member run.
    leaf = b'<prop oor:name="Flag" oor:type="xs:boolean"><value>true</value></prop>'
    pair = leaf + leaf.replace(b'Flag', b'Other')
    def group(key, content):
        return b'<group oor:name="'+key+b'">'+content+b'</group>'
    small = group(b'Small', pair)
    one = group(b'One', leaf)
    body = group(b'Outer', small + one + group(b'Deep', group(b'Inner', pair)))
    raw = (b'<oor:data xmlns:oor="http://openoffice.org/2001/registry"'
           b' xmlns:xs="http://www.w3.org/2001/XMLSchema">'
           b'<oor:component-schema><component>'+small+body+
           b'</component></oor:component-schema></oor:data>')
    packed = api['index'](raw, True, True, True)
    assert packed.count(small) == 1 and len(branch.findall(packed)) == 1
    assert run.findall(packed) == [b'bFlag=1 bOther=1'] * 2
    assert members.findall(packed) == [b'One/bFlag=1']
    assert members.sub(expand, run.sub(expand, branch.sub(b'', packed))) == raw
    assert api['index'](raw, True, True, False).count(small) == 2


def audit(root, reference=None):
    small_groups()
    changed = runs = props = groups = saved = nested = 0
    sets = b'sst-sets251' in (root/'main.xcd').read_bytes()
    owners = 0
    grouped = b'sst-members251' in (root/'main.xcd').read_bytes()
    for path in sorted(root.iterdir()):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        if not branch.search(raw):
            assert not run.search(raw) and not members.search(raw)
            if reference:
                assert raw == (reference/path.name).read_bytes()
            continue
        plain = members.sub(expand, run.sub(expand, branch.sub(b'', raw)))
        nested += sum(len(x.split()) for x in members.findall(raw))
        extra = path.suffix == '.xcd' and path.name != 'main.xcd'
        original = plain if extra else api['index'](plain, True)
        owners += raw.count(b' sst-sets251=')
        if reference:
            assert (reference/path.name).read_bytes() == original
        assert api['index'](plain, True, True, grouped, sets, extra) == raw
        assert branch.sub(b'', original) == plain
        groups += len(branch.findall(raw))
        for match in branch.finditer(raw):
            end = match.end()+1+int(match[1])
            assert raw[match.end():match.end()+1] == b'>' and raw[end:end+8] == b'</group>'
        changed += 1
        runs += len(run.findall(raw))
        props += sum(len(x.split()) for x in run.findall(raw))
        saved += len(original)-len(raw)
    # The 497 service split moves existing branches out of main.xcd.
    # Only these two new files contain indexed groups. No paths are added.
    split = [(root/('org.openoffice.Office.'+name+'.tree251')).is_file()
             for name in ('Linguistic','UI.WindowContentFactories')]
    assert split[0] == split[1]
    if sets:
        assert (changed, groups, owners) == (39, 368, 107)
    else:
        assert (changed,groups) == (24 if split[0] else 22,261)
    assert props > runs > 0 and saved > 0
    if grouped:
        assert nested > 0
        print(nested, 'one-property groups reconstructed')
    print(changed, 'files', groups, 'groups', runs, 'runs', props, 'properties', saved, 'bytes removed')


def damaged(root, exe):
    original = (root/'main.xcd').read_bytes()
    key = b'BNumbersEnglishUS=0 BUnknownTag=0 BFontSetting=0'
    assert original.count(key) == 1
    # Hold group spans fixed. Fail after a valid provisional property.
    cases = (b'Bflag=2', b'b=1', b'Ival=2147483648', b'ival=-2147483649',
             b'hval=-32769', b'Hval=32768', b'Bdup=0 Bdup=1', b'Zfield=0',
             b'sname=a', b'if=01', b'if=-0', b'if=-', b'if=3@', b'iZ=1 ')
    nested = (b'/iX', b'X/', b'X//iY', b'X/iY/Z', b'X/Bz=2', b'X/iA X/iB',
              b'X/iA ', b'X iA', b'X/iA=2147483648')
    if b'sst-members251' not in original:
        nested = ()
    with TemporaryDirectory() as temp:
        dest = Path(temp)/'registry'
        shutil.copytree(root, dest)
        for case in cases:
            bad = b'B'+b'a'*(len(key)-len(case)-4)+b'=1 '+case
            assert len(bad) == len(key)
            (dest/'main.xcd').write_bytes(original.replace(key, bad))
            subprocess.run([exe,'--invalid-scalars',dest], check=True,
                           env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
        for case in nested:
            bad = b'G'+b'a'*(len(key)-len(case)-5)+b'/iN '+case
            assert len(bad) == len(key)
            start = b'sst-scalars251="' + key
            assert original.count(start) == 1
            (dest/'main.xcd').write_bytes(original.replace(start, b'sst-members251="' + bad))
            subprocess.run([exe,'--invalid-scalars',dest], check=True,
                           env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
    print(len(cases)+len(nested), 'invalid runs each rejected twice with sibling available')


if __name__ == '__main__':
    root, exe = (Path(x).resolve() for x in sys.argv[1:])
    audit(root)
    damaged(root,exe)
