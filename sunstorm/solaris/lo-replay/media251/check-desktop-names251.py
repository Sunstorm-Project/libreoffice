"""Check desktop name relocation against an independent byte and page walk."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import sys

ops = runpy.run_path(str(Path(__file__).with_name('desktop-names251.py')))
check = ops['check']


def reject(fn,message):
    try:
        fn()
    except ValueError as err:
        check(str(err)==message,err)
        return
    raise ValueError('accepted bad input '+message)


def tally(groups,before,after):
    # Relocate every byte of a sampled word. A single word can overlap
    # two different strings and map to discontiguous destination pages.
    offsets = {}
    for src,dest in zip(before.sy,after.sy,strict=True):
        start = src[0]
        if start!=dest[0]:
            root = before.t.rfind(b'\0',0,start)+1
            stop = before.t.index(0,start)+1
            for x in range(root,stop):
                y = x+dest[0]-start
                check(offsets.setdefault(x,y)==y and before.t[x]==after.t[y],
                      'inconsistent suffix')
    return pages(groups,before,after,offsets)


def pages(groups,before,after,offsets,*,matched_only=False,observed=None):
    pages = defaultdict(set)
    base = before.ss[3]
    for j,(phase,words) in enumerate(groups):
        for word in words:
            if base<=word<base+len(before.t):
                for off in range(word-base,min(word-base+4,len(before.t))):
                    if matched_only and off not in offsets:
                        continue
                    for size in (4,8,'8+4'):
                        addr = after.ss[3]+offsets.get(off,off)
                        pages[size,phase,j].add((addr+4096)//8192 if size=='8+4' else addr//(1024*size))
    if observed is not None:
        observed.update(pages)
    return totals(pages)


def totals(pages):
    counts = {}
    for name,start,second,end in [('calc',1,9,10),('writer',11,20,22),('draw',23,30,31)]:
        for size in (4,8,'8+4'):
            by_phase = defaultdict(set)
            total = 0
            for (k,n,j),row in pages.items():
                if k==size and start<=n<=end:
                    by_phase[n].update(row)
                    total += len(row)
            counts[name,size] = (total,len(set().union(*by_phase.values())),
                                 sum(map(len,by_phase.values())),len(by_phase[start]),
                                 len(by_phase[second]))
    return counts


def test(program,source,guest,path):
    trace,groups = ops['profile']['read'](source,guest)
    exe = ops['probes']['stage']['Executable']((program/'soffice.bin').read_bytes())
    ops['match'](trace,exe)
    runs = ops['probes']['streams'](program,exe)
    limit = ops['prefix'](exe,runs)
    after = ops['place'](exe,runs,path)
    _,first,phases,ranges = ops['words'](exe,groups)
    for image in (exe,after):
        check(ops['visits'](image,first,phases,ranges)==tally(groups,exe,image),
              'page walk mismatch')
    reject(lambda:ops['match'](trace,after),'unmatched desktop profile')
    reject(lambda:ops['place'](after,runs,path),'wrong desktop name control')
    lines = path.read_text().splitlines()
    order = [int(i) for i in lines[2:]]
    reject(lambda:ops['apply'](exe,order[:-1],limit),'invalid name order')
    reject(lambda:ops['apply'](exe,order[:-1]+[order[-2]],limit),'invalid name order')
    order[limit],order[limit-1] = order[limit-1],order[limit]
    reject(lambda:ops['apply'](exe,order,limit),'invalid name order')
    with TemporaryDirectory() as tmp:
        bad = Path(tmp)/'wrong.order'
        lines[1]='0'*64
        bad.write_text('\n'.join(lines)+'\n')
        reject(lambda:ops['place'](exe,runs,bad),'wrong desktop name result')
    reject(lambda:ops['validate']({'a':[1,2]},{'a':[0,3]}),'lookup cost increased')
    print('Checked both page walks and seven negative cases')


def service_tally(groups, source, elf, observed=None):
    # Map individual sampled bytes through full names. The first symbol
    # referring to a source pool entry must own its complete spelling.
    symbols = {name:s[0] for name,s in zip(elf.names,elf.sy,strict=True)}
    seen, offsets = set(), {}
    for sym in source.sy:
        start = sym[0]
        root = source.t.rfind(b'\0',0,start)+1
        if root in seen:
            continue
        seen.add(root)
        if start != root:
            continue
        stop = source.t.index(0,root)
        dest = symbols.get(source.t[root:stop])
        if dest and not elf.t[dest-1]:
            for pos in range(root,stop+1):
                offsets[pos] = dest+pos-root
    return pages(groups,source,elf,offsets,matched_only=True,observed=observed)


def record_tally(groups, source, elf, observed=None):
    # Walk addresses directly, without using the packer's bit masks,
    # permutations or section arithmetic for individual chain indices.
    def entries(obj):
        end = obj.sec['.hash'][3]+obj.sec['.hash'][5]
        start = end-4*len(obj.sy)
        return {name:(obj.ds[3]+16*i,start+4*i)
                for i,name in enumerate(obj.names) if name}
    old,new = entries(source),entries(elf)
    addresses = {}
    for name in old.keys() & new.keys():
        (rec,link),(dest,chain) = old[name],new[name]
        addresses[link] = chain
        for j in range(0,16,4):
            addresses[rec+j] = dest+j
    pages = defaultdict(set)
    for j,(phase,words) in enumerate(groups):
        for word in words:
            if word in addresses:
                for size in (4,8,'8+4'):
                    addr = addresses[word]
                    pages[size,phase,j].add((addr+4096)//8192 if size=='8+4' else addr//(1024*size))
    if observed is not None:
        observed.update(pages)
    return totals(pages)


def check_records(audit,before,after):
    def verify(elf):
        check(audit['restore_symbols'](before,elf).b == before.b,
              'unrelated desktop change')
    verify(after)
    check(before.names != after.names and before.t == after.t, 'unchanged record order')
    # Changing a symbol value, a hash link, a version, a relocation or an
    # instruction must survive the inverse permutation and fail comparison.
    for section,delta in (('.dynsym',16*after.ds[7]+7),('.hash',11),
                          ('.gnu.version',3),('.rela.dyn',3),('.rela.plt',3),('.text',0)):
        data = bytearray(after.b)
        data[after.sec[section][4]+delta] ^= 1
        reject(lambda:verify(type(after)(bytes(data))), 'unrelated desktop change')


def services(control, candidate, path, records=False, clustered=False):
    audit = runpy.run_path(str(Path(__file__).with_name('check-shared-classes251.py')))
    manifest = audit['ops']['addr']['audit']['manifest']
    a,b = map(manifest,(control,candidate))
    root = Path('libreoffice/program')
    key = root/'soffice.bin'
    check(a.keys()==b.keys() and [k for k in a if a[k]!=b[k]]==[key]
          and a[key][1]==b[key][1], 'expected only the desktop to change')
    before,after = [ops['probes']['stage']['Executable']((p/'tree'/key).read_bytes())
                    for p in (control,candidate)]
    if records:
        check_records(audit,before,after)
    else:
        check(audit['restore_names'](before,after).b==before.b,'unrelated desktop change')
    audit['compare'](control/'tree'/root,candidate/'tree'/root,unchanged=not records)
    runs = ops['probes']['streams'](control/'tree'/root,before)
    old,new = [ops['probes']['measure'](x,runs) for x in (before,after)]
    ops['validate'](old,new)
    for tag in runs:
        print(tag,old[tag],new[tag])
    source, groups = ops['profile']['read'](path/'soffice.bin',path)
    matched, phases, ranges, _, *history = ops['service_reads'](before,path,records)
    if clustered:
        pinned = before.now | before.plt
        for names in runs.values():
            pinned.update(ops['lookup']['walk'](before,names))
        check(all(before.sy[i]==after.sy[i] for i in pinned),'moved request')
        check([len(n) for n in before.t.split(b'\0')]==[len(n) for n in after.t.split(b'\0')],
              'changed string boundaries')
    results = []
    intervals = {}
    for elf in (before,after):
        if records:
            row = record_tally(groups,source,elf)
            indices = {n:i for i,n in enumerate(before.names)}
            order = [indices[n] for n in elf.names]
            check(row == ops['record_visits'](elf,history[0],phases,order),
                  'inconsistent record replay')
        else:
            observed = {}
            row = service_tally(groups,source,elf,observed)
            if clustered and results:
                check(intervals.keys()==observed.keys() and
                      all(v<=intervals[k] for k,v in observed.items()),'new interval page')
            intervals = observed
            check(row == ops['visits'](elf,matched,phases,ranges),'inconsistent service replay')
        results.append(row)
        print(row)
    ops['validate'](*results)
    reject(lambda:ops['validate'](*results[::-1]),'lookup cost increased')
    with TemporaryDirectory() as tmp:
        bad = Path(tmp)
        (bad/'reads329').write_bytes((path/'reads329').read_bytes()[:-4])
        reject(lambda:ops['service_reads'](before,bad),'wrong SS2 service trace')
    print(sum(x!=y for x,y in zip(before.sy,after.sy,strict=True)),
          'entries changed, independent service walks and negative cases passed')


def suite_groups(program,image):
    # Independently enumerate every referenced entry, validating the
    # provider walk even for locally defined C++ and weak symbols.
    files = {p.name:p for p in program.iterdir() if '.so' in p.name and
             p.is_file() and not p.is_symlink()}
    files['pipewake/libuno_sal.so.3'] = program.parents[1]/'pipewake/libuno_sal.so.3'
    expected = {}
    defined = 0
    buckets = image.word(image.sec['.hash'][4])
    table = image.sec['.hash'][4]+8
    for key,path in files.items():
        source = ops['probes']['stage']['Elf'](path.read_bytes())
        for section,h in source.sec.items():
            if h[1]!=4 or not h[2]&2:
                continue
            for pos in range(h[4],h[4]+h[5],12):
                slot = source.word(pos+4)>>8
                if not slot:
                    continue
                found = expected.setdefault((key,section),set())
                name = source.names[slot]
                value = 0
                for c in name:
                    value = (value<<4)+c
                    value = (value ^ ((value>>28)<<4)) & 0xfffffff
                i = image.word(table+4*(value%buckets))
                while i:
                    found.add(i)
                    if image.sy[i][-1] and image.names[i]==name:
                        break
                    i = image.word(table+4*(buckets+i))
                defined += bool(source.sy[slot][-1])
    check(defined and expected==ops['client_lookups'](image,program),'suite requests differ')
    check({'pipewake/libuno_sal.so.3','libuno_sal.so.3',*ops['probes']['apps']}
          <= {k[0] for k in expected}, 'missing suite groups')
    with TemporaryDirectory() as temp:
        reject(lambda:ops['client_lookups'](image,Path(temp)), 'incomplete suite lookup inputs')
    print('suite groups',len(expected),'defined relocation references',defined)
    return expected


def native(program, path, *sdk, installed=None):
    # Re-run just the native pass on an archived, already clustered image.
    probes = ops['probes']
    image = probes['stage']['Executable']((program/'soffice.bin').read_bytes())
    runs = probes['streams'](program,image)
    matched, phases, ranges, active = ops['service_reads'](image,path)
    protected = set(range(image.ds[7]))
    for name in probes['apps']:
        editor = probes['stage']['Elf']((program/name).read_bytes())
        protected.update(ops['lookup']['walk'](image,(editor.names[i] for i in editor.now | editor.plt)))
    protected.update(ops['lookup']['walk'](image,(image.names[i] for i in image.now | image.plt)))
    if installed is not None:
        moved = ops['cluster_clients'](image,protected,runs,active,sdk,program)
    else:
        moved = ops['cluster_native'](image,protected,runs,active,sdk)
    check(image.names == moved.names and image.bytes('.hash') == moved.bytes('.hash'),
          'changed lookup chains')
    check([s[1:] for s in image.sy] == [s[1:] for s in moved.sy], 'changed symbol records')
    check(probes['measure'](image,runs) == probes['measure'](moved,runs), 'static lookup drift')
    source, groups = ops['profile']['read'](path/'soffice.bin',path)
    prior = {}
    for elf in (image,moved):
        observed = {}
        row = service_tally(groups,source,elf,observed)
        check(row == ops['visits'](elf,matched,phases,ranges), 'service replay mismatch')
        if prior:
            check(prior.keys()==observed.keys() and all(v<=prior[k] for k,v in observed.items()),
                  'new native placement interval page')
        prior = observed
    names = dict(ops['native_lookups'](image,sdk))
    check(set(k[0] for k in names) == {'libXm.so.3','libX11.so.4','libXt.so.4','libc.so.1',
                                     'libnsl.so.1','libsocket.so.1','libm.so.1'}, 'native coverage')
    if installed is not None:
        names.update({('shared',*k):ids for k,ids in suite_groups(program,image).items()})
        actual = suite_groups(installed,image)
        check(ops['installed_lookups'](image,program,sdk)==actual, 'wrong final lookup projection')
        names.update(actual)
    for elf in (image,moved):
        for (key,width,bias),expected in ops['native_pages'](elf,names).items():
            actual = set()
            for i in names[key]:
                pos = elf.ss[3]+elf.sy[i][0]+bias
                actual.update((pos+n)//width for n in range(len(elf.names[i])+1))
            check(actual == expected,'native byte coverage')
    reject(lambda:dict(ops['native_lookups'](image,[])),
           str(('missing native lookup input','libXm.so.3')))
    print('suite placement verified' if installed is not None else 'native placement verified',sum(a!=b for a,b in zip(image.sy,moved.sy,strict=True)))


def exchanges(root, path, *sdk):
    # Use an archived pre-exchange shared package as the control. Replay
    # from its class bindings and independently invert the new records.
    audit = runpy.run_path(str(Path(__file__).with_name('check-shared-classes251.py')))
    program = Path('tree/libreoffice/program')
    old, shared, final = [root/tag/program for tag in ('preclass','shared','final')]
    stage = ops['probes']['stage']
    src, before = [stage['Executable']((p/'soffice.bin').read_bytes()) for p in (old,shared)]
    placed = audit['restore_names'](src,audit['restore_symbols'](src,before))
    _, funcs = audit['ops']['calls']['inventory'](old)
    after = audit['ops']['desktop_names'](shared,placed,funcs,path,True,sdk=sdk)
    check_records(audit,before,after)
    for program in (shared,final):
        check((program/'soffice.bin').read_bytes()==before.b,'different desktop controls')
        audit['compare_models'](audit['model'](program),audit['model'](program,desktop=after),
                                unchanged=True)
    runs = ops['probes']['streams'](shared,before)
    check(ops['probes']['measure'](before,runs)==ops['probes']['measure'](after,runs),
          'changed protected lookup cost')
    source, intervals = ops['profile']['read'](path/'soffice.bin',path)
    prior, current = {}, {}
    rows = [record_tally(intervals,source,before,prior),
            record_tally(intervals,source,after,current)]
    check(prior.keys()==current.keys() and all(current[k]<=prior[k] for k in prior),
          'new symbol page in a recorded interval')
    ops['validate'](*rows)
    check(all(rows[1][k][0]<r[0] for k,r in rows[0].items()),'no record interval gain')
    for k,r in rows[0].items():
        print('intervals',k,r[0],rows[1][k][0])
    # Check real relocation groups from both package stages rather than
    # predicting which rows the final class pass will remove.
    new = {n:i for i,n in enumerate(after.names)}
    moved = 0
    for i,n in enumerate(before.names):
        j = new[n]
        if j==i:
            continue
        moved += 1
        for section,width in (('.gnu.version',2),('.hash',4)):
            h = before.sec[section]
            start = h[3]+h[5]-width*len(new)
            check((start+i*width)//4096==(start+j*width)//4096,'displaced auxiliary record')
    check(moved>0, 'no exchanged records')
    print('exchanged records',moved)
    for label,groups in (('native',dict(ops['native_lookups'](before,sdk))),
                         ('shared',suite_groups(shared,before)),
                         ('final',suite_groups(final,before))):
        for width,bias in ((4096,0),(8192,0),(8192,4096)):
            base = before.ds[3]+bias
            totals = [0,0]
            for ids in groups.values():
                pages = [{(base+16*i+byte)//width for i in indices for byte in (0,15)}
                         for indices in (ids,(new[before.names[i]] for i in ids))]
                check(pages[1]<=pages[0],'expanded record set')
                for j,page in enumerate(pages):
                    totals[j] += len(page)
            print(label,width,bias,*totals)


if __name__ == '__main__':
    if sys.argv[1:2] == ['exchanges']:
        exchanges(*map(Path,sys.argv[2:]))
    elif sys.argv[1:2] == ['suite']:
        native(*map(Path,sys.argv[3:]),installed=Path(sys.argv[2]))
    elif sys.argv[1:2] == ['native']:
        native(*map(Path,sys.argv[2:]))
    elif sys.argv[1:2] in (['services'],['records'],['clustered']):
        services(*map(Path,sys.argv[2:]),records=sys.argv[1]=='records',
                 clustered=sys.argv[1]=='clustered')
    else:
        test(*map(Path,sys.argv[1:]))
