"""Validate packed lookup keys against the original sequential cache input."""
from pathlib import Path
import ast,re,bisect
old=[ast.literal_eval('b'+l) for l in Path('command-table251.inc').read_text().splitlines() if l.startswith('"')]
seen=[]
for block in Path('direct-table251.inc').read_text().split('static constexpr char rows[] =')[1:]:
    rows=[ast.literal_eval('b'+l) for l in block.splitlines() if l.startswith('"')]
    seen.extend(rows)
    table=b''.join(rows)
    refs=list(map(int,re.search(r'index\[\]=\{([0-9,]+)\}',block)[1].split(',')))
    keys=[table[i:table.index(b'\0',i)] for i in refs]
    expected={}
    for row in rows:
        assert row.count(b'\0')==9
        expected.setdefault(row.split(b'\0')[0],row)
    assert keys==sorted(expected)
    for key,row in expected.items():
        i=refs[bisect.bisect_left(keys,key)]
        assert table[i:i+len(row)]==row
    print(len(keys),'keys',len(rows),'records')
assert seen==old
