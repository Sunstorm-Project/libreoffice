"""Apply a profile order only to the identical resident-core SPARC link."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
layout = runpy.run_path(str(here/'mapped-order251.py'))['layout']
block = runpy.run_path(str(here/'block-order251.py'))
ops = runpy.run_path(str(here/'resident-stage251.py'))
check = ops['check']


def sections(folder):
    data, headers, names = block['sections'](folder/'soffice.bin')
    start, _, length = headers[names.index('.text')][3:6]
    rows = list(layout(folder/'exec.map', start, length))
    found = {}
    for pos, n, obj, section in rows:
        key = obj+'('+section+')'
        check(key not in found and n % 4 == 0, 'unexpected input alignment or alias')
        found[key] = (pos, n)
    return found


def plan(path):
    top, rest = path.read_text().split('\n}',1)
    head,*lines = top.splitlines()
    check(head == '.text : {' and rest.startswith('\n.data.rel.ro : {'), 'invalid ordering')
    return [line.strip() for line in lines], rest


def prepare(control, trial, order):
    check((control/'order.ld').read_bytes() == (trial/'order.ld').read_bytes(),
          'placement requires matching control')
    items, rest = plan(order)
    old = sections(control)
    check(plan(control/'order.ld')[1] == rest, 'non-text order changed')
    check(Counter(items) == Counter(old.keys()), 'wrong section identities')
    generated = {str(control/(unit+'.o'))+'(.text)':str(trial/(unit+'.o'))+'(.text)'
                 for unit in ('entry','bind')}
    check(generated.keys() <= old.keys(), 'missing generated code')
    with (trial/'order.ld').open('w') as f:
        f.write('.text : {\n')
        for item in items:
            f.write('  '+generated.get(item,item)+'\n')
        f.write('}'+rest)


def verify(control, trial):
    a, b = map(sections, (control,trial))
    lines, rest = plan(trial/'order.ld')
    check(list(b) == lines and rest == plan(control/'order.ld')[1],
          'linker did not honor placement')
    for unit in ('entry.o','bind.o','body','libsofficeapp.so'):
        check((control/unit).read_bytes() == (trial/unit).read_bytes(), unit)
    moved = 0
    for item,(before,length) in a.items():
        name = item.replace(str(control)+'/', str(trial)+'/')
        after,n = b[name]
        check(n == length, 'changed contribution size')
        moved += before != after
    check(len(a)==len(b), 'text inventory mismatch')
    if not moved:
        check((control/'soffice.bin').read_bytes() == (trial/'soffice.bin').read_bytes(),
              'identity order did not reproduce the original executable')
    old,new = [ops['Executable']((d/'soffice.bin').read_bytes()) for d in (control,trial)]
    check(old.sec == new.sec, 'changed ELF section extents')
    def abi(image):
        return Counter((image.names[i],size,info,other,sh,ops['version'](image,i),
                        None if sh == list(image.sec).index('.text') else value)
                       for i,(_,value,size,info,other,sh) in enumerate(image.sy))
    check(abi(old)==abi(new), 'changed dynamic symbol contract')
    # Every ordinary exported function must move with its original input.
    expected = ops['targets'](old)
    actual = ops['targets'](new)
    from bisect import bisect_right
    starts = [pos for pos,_ in a.values()]
    keys = list(a)
    check(actual.keys()==expected.keys(), 'changed core API')
    def relocated(pos):
        i = bisect_right(starts,pos)-1
        check(i >= 0 and pos < starts[i]+a[keys[i]][1], 'address outside text')
        key = keys[i].replace(str(control)+'/',str(trial)+'/')
        return b[key][0]+pos-starts[i]

    for name,pos in expected.items():
        check(actual[name] == relocated(pos), 'wrong function placement')
    # The Solaris startup object defines _init in .text. DT_INIT (12)
    # must follow its original instruction. All other tags, addresses,
    # order and padding must remain byte-identical, including DT_FINI.
    dynamic = list(struct.iter_unpack('>II', old.bytes('.dynamic')))
    index, = [i for i,(tag,_) in enumerate(dynamic) if tag == 12]
    dynamic[index] = (12, relocated(dynamic[index][1]))
    check(b''.join(struct.pack('>II',*pair) for pair in dynamic)
          == new.bytes('.dynamic'), 'changed loader contract')
    print(len(a),'contributions,',moved,'moved,',len(actual),'fixed destinations checked')


if __name__ == '__main__':
    {'prepare':prepare, 'verify':verify}[sys.argv[1]](*map(Path,sys.argv[2:]))
