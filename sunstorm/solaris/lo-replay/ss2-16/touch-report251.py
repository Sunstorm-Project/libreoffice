"""Count virtual data pages observed from matched LibreOffice code.

No PID, allocator or swap ownership is implied. An ELF label denotes the
largest section overlapping that 4 KiB page at the supplied load address.
"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import struct

def regions(path, address, offset, size):
    with path.open('rb') as f:
        header = f.read(52)
        if header[:6] != b'\x7fELF\x01\x02' or struct.unpack_from('>H', header, 18)[0] != 2:
            raise ValueError(path)
        start, = struct.unpack_from('>I', header, 32)
        stride, count, idx = struct.unpack_from('>HHH', header, 46)
        if stride != 40 or idx >= count:
            raise ValueError(path)
        f.seek(start)
        sections = list(struct.iter_unpack('>10I', f.read(count*stride)))
        f.seek(sections[idx][4])
        names = f.read(sections[idx][5])
    def name(row):
        return names[row[0]:names.index(0,row[0])].decode()
    text, = (r for r in sections if name(r)=='.text')
    if text[4:6] != (offset,size):
        raise ValueError('text mismatch '+str(path))
    base = address-text[3]
    pages = defaultdict(Counter)
    for row in sections:
        if not row[2]&2 or not row[5]:
            continue
        lo = base+row[3]
        hi = lo+row[5]
        for page in range(lo>>12, ((hi-1)>>12)+1):
            pages[page][name(row)] += min(hi,(page+1)<<12)-max(lo,page<<12)
    return {p: c.most_common(1)[0][0] for p,c in pages.items()}

def intervals(app,bits):
    # A marker starts the interval ending at the next marker. Reopen
    # uses a different process, so exclude it from all reuse counts.
    edit={'calc':['open','first','formula'],
          'writer':['open','edit','break','second'],
          'draw':['open','select']}[app]
    edit_mask=sum(bits[k] for k in edit)
    nav=bits['home']|bits['down']
    active=edit_mask|nav|bits['back']
    return [('first-open',bits['open-start']),('edit',edit_mask),
            ('navigation',nav),('save',bits['back']),('exit',bits['save']),
            ('reopen',bits['reopen-start']),('all',sum(bits.values()))], edit_mask, nav, active

def main():
    parser = argparse.ArgumentParser()
    for key in ('images','tags','trace'):
        parser.add_argument(key,type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--frames', action='store_true',
        help='count observed backing frame changes within one launch')
    mode.add_argument('--reuse',action='store_true',
        help='group pages by first-process use, excluding reopen')
    args = parser.parse_args()
    tags = [(int(i),t) for i,t in (line.split() for line in args.tags.read_text().splitlines())]
    expected_tags = [
        app+'-'+phase for app,seq in (
            ('calc','open-start open first formula home down back save reopen-start reopen'),
            ('writer','open-start open edit break second home down back save reopen-start reopen end'),
            ('draw','open-start open select home down back save reopen-start reopen'))
        for phase in seq.split()]
    if tags != list(enumerate(expected_tags,1)):
        raise ValueError('incomplete markers')
    images = args.images.read_text().splitlines()
    if len(images)!=4:
        raise ValueError('expected core and three modules')
    lines = args.trace.read_text().splitlines()
    mappings = {}
    for line,record,app in zip(images,lines[:4],('','calc-','writer-','draw-')):
        mask, addr, off, size, path = line.split()
        mask, addr, off, size = (int(x,16) for x in (mask,addr,off,size))
        expected = sum(1<<i for i,t in tags if t.startswith(app))
        if mask != expected:
            raise ValueError('incorrect image phase mask')
        kind, pc, seen = record.split()
        if kind!='image' or int(pc,16)!=addr or int(seen,16)&~mask:
            raise ValueError(record)
        missing = [t for i,t in tags if (mask & ~int(seen,16)) & (1<<i)]
        if missing:
            raise ValueError((path,'missing observations',missing))
        mappings[app] = regions(Path(path),addr,off,size)
    if len(lines)<6 or lines[-1].split()!=['end',str(len(lines)-5),'0']:
        raise ValueError('incomplete trace or invalid memory transaction')
    pages = {}
    changes = {}
    starts = [i for i,t in tags if t.endswith('-start')]
    if starts != [1,9,11,20,23,30]:
        raise ValueError('unexpected launch boundaries')
    for row in lines[4:-1]:
        p,r,w,*extra = (int(x,16) for x in row.split())
        if args.frames:
            compared,changed,within = extra
            expected = 0
            for start,end in zip(starts, starts[1:]+[32]):
                mask = (r|w) & ((1<<end)-(1<<start))
                expected |= mask & (mask-1)
            if compared!=expected or changed&~compared or within&~(r|w):
                raise ValueError('inconsistent frame flags '+row)
            changes[p] = compared,changed,within
        elif extra:
            raise ValueError('use --frames for frame trace')
        if p in pages or not 0<=p<2**20 or (r|w)&~0xfffffffe or not (r|w):
            raise ValueError(row)
        pages[p] = r,w
    if args.frames:
        print('app interval region pages compared changed changed_within')
    else:
        print('app interval region pages read written both_directions')
    for app in ('calc','writer','draw'):
        bits = {t[len(app)+1:]:1<<i for i,t in tags if t.startswith(app+'-')}
        groups,edit,nav,active=intervals(app,bits)
        if args.frames:
            groups = [(k,v) for k,v in groups if k not in ('all','reopen')]
            groups.extend([('down',bits['home']), ('back',bits['down'])])
        if args.reuse:
            groups=[('startup-only',bits['open-start']),('exit-only',bits['save']),
                    ('interactive',active),('edit-and-nav',edit|nav),
                    ('edit-nav-save',active)]
        first=bits['open-start']|active|bits['save']
        for label,mask in groups:
            counts = defaultdict(Counter)
            for p,(r,w) in pages.items():
                if not (r|w)&mask:
                    continue
                seen=(r|w)&first
                if label in ('startup-only','exit-only') and seen!=mask:
                    continue
                if label in ('edit-and-nav','edit-nav-save') and not (seen&edit and seen&nav):
                    continue
                if label=='edit-nav-save' and not seen&bits['back']:
                    continue
                if p in mappings['']:
                    group = 'core'+mappings[''][p]
                elif p in mappings[app+'-']:
                    group = 'module'+mappings[app+'-'][p]
                else:
                    group = 'low-64MiB' if p < 16384 else 'other'
                for key in (group,'total'):
                    counts[key]['pages'] += 1
                    if args.frames:
                        for field, flags in zip(('compared','changed','within'),changes[p]):
                            counts[key][field] += bool(flags&mask)
                        continue
                    counts[key]['read'] += bool(r&mask)
                    counts[key]['write'] += bool(w&mask)
                    counts[key]['both'] += ((mask==nav or args.reuse and mask&nav==nav) and (r|w)&nav==nav)
            for key,c in sorted(counts.items()):
                columns = ('compared','changed','within') if args.frames else ('read','write','both')
                print(app,label,key,c['pages'],*(c[k] for k in columns))
if __name__=='__main__':
    main()
