# SPDX-License-Identifier: MPL-2.0
"""Exercise merged pools, default inputs and page boundaries in the desktop order."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import runpy
import sys

planner = runpy.run_path(str(Path(__file__).with_name('desktop-tables251.py')))
check = planner['check']


def reject(call, reason):
    try:
        call()
    except ValueError as exc:
        check(str(exc).startswith(reason), exc)
        return
    raise AssertionError('accepted '+reason)


def fixture():
    # GNU maps may assign identical start addresses to multiple strings
    # that coalesced. Input names can include the containing function.
    text = """.rodata 0x1000 0x4000
 .rodata.first 0x1000 0x20 /x/a.o
 *(.rodata .rodata.*)
 .rodata._Z3foov.str1.8
                0x1020 0x100 /x/b.o
 .rodata.str1.8 0x1020 0x40 /x/b.o
 .rodata._Z3barv.cst4 0x1020 0x4 /x/b.o
 .rodata 0x1020 0x4 /x/lib.a(item.o)
.data.rel.ro 0x9000 0x24
 *(.data.rel.ro.local*)
 .data.rel.ro.local
                0x9000 0x24 /x/c.o
"""
    exe = SimpleNamespace(sec={'.rodata':(0,0,0,4096,0,16384),
                               '.data.rel.ro':(0,0,0,36864,0,36)})
    with TemporaryDirectory() as tmp:
        def read(source):
            path = Path(tmp)/'test.map'
            path.write_text(source)
            return list(planner['contributions'](path,exe))
        a,b,c = read(text)
        check(not a[-1] and b[-1] and c[-1] and b[1] == '/x/lib.a:item.o', 'bad inputs')
        reject(lambda:read(text.replace('0x4000','0x4001')), 'wrong section')
        reject(lambda:read(text.replace('.str1.8','')), 'invalid or overlapping')
        reject(lambda:read(text.replace('0x9000 0x24 /','0x9004 0x24 /')), 'invalid or overlapping')
        reject(lambda:read(text.split('.data.rel.ro')[0]), 'incomplete data map')


def exercise():
    phases = {i:1 << i for i in range(1,32)}
    all_ops = sum(phases.values())
    hits = {'x':{0:all_ops,4:all_ops}, 'y':{0:all_ops}}
    keys = ['objects/a.o(.rodata)','objects/b.o(.rodata)']
    rows = {keys[0]:(8188,8,True,'x'),keys[1]:(16384,4,True,'y'),
            'objects/c.o(.rodata)':(18000,4,True,None),
            'objects/d.o(.rodata)':(22000,4097,True,'x')}
    check(set(planner['plan'](rows,hits,phases)) == set(keys), 'wrong selection')
    old = {k:rows[k] for k in keys}
    new = {keys[0]:(4096,8,False,'x'),keys[1]:(4104,4,False,'y')}
    for items in (old,new):
        for (app,grid),cost in planner['score'](items,hits,phases).items():
            # 8188 and 8192 are in the same pair starting at 4096.
            pages = 1 if items is new else 2 if grid=='8+4' else 3
            count = {'calc':10,'writer':12,'draw':9}[app]
            check(cost == (count*pages,pages,count*pages,pages,pages), 'wrong interval counts')
    def compare(b):
        planner['compare'](old,b,keys,hits,phases)
    compare(new)
    reject(lambda:compare(old), 'changed fixed input')
    reject(lambda:compare({**new,keys[1]:(4104,8,False,'y')}), 'changed fixed input')
    reject(lambda:compare(dict(reversed(list(new.items())))), 'missing or reordered')
    reject(lambda:compare({**new,keys[1]:(4100,4,False,'y')}), 'bad input overlap')
    reject(lambda:compare({**new,keys[1]:(16384,4,False,'y'),keys[0]:(8188,8,False,'x')}), 'data placement regression')


def mutations(root):
    """Confirm that address changes cannot be hidden by the same symbol name."""
    rows = planner['inventory'](root,'trial')
    src = (root/'linked/trial/soffice.bin').read_bytes()
    expected = planner['contract'](root,'trial',rows)
    image = planner['data']['ops']['Executable'](src)
    sections = list(image.sec)
    base = image.sec['.dynsym'][4]
    with TemporaryDirectory() as tmp:
        clone = Path(tmp)
        dest = clone/'linked/trial/soffice.bin'
        dest.parent.mkdir(parents=True)
        cases = {'function':lambda v,n,i,s: sections[s] == '.text' and i & 15 == 2,
                 'import':lambda v,n,i,s: s == 0 and v != 0,
                 'table':lambda v,n,i,s: sections[s] == '.data.rel.ro' and n >= 8}
        for kind,select in cases.items():
            data = bytearray(src)
            j = next(j for j,(_,v,n,i,_,s) in enumerate(image.sy)
                     if s < len(sections) and select(v,n,i,s))
            value = image.sy[j][1] + (12 if kind == 'import' else 4)
            data[base+16*j+4:base+16*j+8] = value.to_bytes(4,'big')
            dest.write_bytes(data)
            try:
                actual = planner['contract'](clone,'trial',rows)
            except ValueError as exc:
                check(kind == 'table' and 'unmatched data symbol' in str(exc), exc)
            else:
                check(actual != expected, 'accepted changed '+kind)
    print('Checked function, import slot and table address changes')


def clients(prior, result):
    """Account for every changed word outside the executable in the two packages."""
    audit = runpy.run_path(str(planner['here']/'check-shared-classes251.py'))
    ops = audit['ops']
    stage = audit['stage']
    folders = [p/'tree/libreoffice/program' for p in (prior,result)]
    def symbols(folder):
        exe = stage['Executable']((folder/'soffice.bin').read_bytes())
        labels = {key:v for key,(v,kind) in ops['addr']['definitions'](exe,set()).items()
                  if kind == 1}
        for j,(_,v,n,info,other,sh) in enumerate(exe.sy):
            name = exe.names[j]
            if sh and info == 33 and not other and name.startswith((b'_ZTV',b'_ZTS',b'_ZTI')):
                offset = 8 if name in ops['tables'] else 0
                check(name not in labels or labels[name] == v, 'ambiguous class')
                labels[name] = v+offset
        return exe,labels
    (old,a),(new,b) = map(symbols,folders)
    check(a.keys() == b.keys(), 'class inventory')
    moves = {}
    for key in a:
        if a[key] != b[key]:
            check(a[key] not in moves, 'aliased class')
            moves[a[key]] = key
    def manifest(root):
        return {name:h for h,name in (line.split('  ',1)
                for line in (root/'SHA256SUMS').read_text().splitlines())}
    left,right = map(manifest,(prior,result))
    check(left.keys() == right.keys(), 'package inventory')
    count = files = 0
    used = set()
    for name in left:
        if left[name] == right[name] or name == 'libreoffice/program/soffice.bin':
            continue
        check(Path(name).parent == Path('libreoffice/program'), 'non-program change')
        x,y = [stage['Elf']((p/Path(name).name).read_bytes()) for p in folders]
        check(len(x.b) == len(y.b) and x.b != y.b, 'client size or manifest mismatch')
        patched = bytearray(x.b)
        for target in ('.got','.data.rel.ro'):
            if target not in x.sec:
                continue
            start,length = x.sec[target][4:6]
            for off in range(start,start+length,4):
                if x.word(off) == y.word(off):
                    continue
                check(x.word(off) in moves, (name,target,off,x.word(off)))
                key = moves[x.word(off)]
                if key not in used:
                    off0 = 8 if key in ops['tables'] else 0
                    for exe,labels in ((old,a),(new,b)):
                        index = exe.names.index(key)
                        if exe.sy[index][3] == 33:
                            check(audit['resolve'](exe,key)+off0 == labels[key], 'wrong binding')
                        else:
                            check(exe.sy[index][3] == 17 and exe.sy[index][1] == labels[key],
                                  'wrong data export')
                    used.add(key)
                patched[off:off+4] = b[key].to_bytes(4,'big')
                count += 1
        check(patched == y.b, 'unexplained client change '+name)
        files += 1
    check(files and count, 'no class address changes')
    print(files,'clients,',count,'slots,',len(used),'data symbols')


if __name__ == '__main__':
    fixture()
    exercise()
    if sys.argv[1:]:
        mutations(Path(sys.argv[1]))
        if sys.argv[2:]:
            clients(*map(Path,sys.argv[2:]))
    print('Desktop table checks passed')
