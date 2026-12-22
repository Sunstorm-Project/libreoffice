# SPDX-License-Identifier: MPL-2.0
"""Keep the first executed standalone GCC iostream initializer in each SS2 link."""
from pathlib import Path
import re
import runpy
import struct
import sys

mapping = runpy.run_path(str(Path(__file__).with_name('mapped-order251.py')))
sections = mapping['sections']
instance = '_ZStL8__ioinit'
handle = '__dso_handle'
destroy = '_ZNSt8ios_base4InitD1Ev'
got = '_GLOBAL_OFFSET_TABLE_'

# GCC 15.3, SPARC V7 PIC. Match both instruction schedules, including the
# tail call to __cxa_atexit. No prefix matching on mixed constructors.
def template(middle, operands):
    code = bytes.fromhex('9de3bfa0 2f000000 40000000 ae05e000 33000000 35000000 b21e6000 '
                         + middle + ' f005c018 40000000 90100019 40000000 81e80000')
    relocs = [(4,17,got,-4), (8,18,'__sparc_get_pc_thunk.l7',0), (12,16,got,4)]
    relocs.extend((i*4,kind,sym,0) for i,(kind,sym) in enumerate(
        [(82,instance), (82,handle), (83,instance), *operands, (84,destroy)],4))
    relocs.extend([(52,18,'_ZNSt8ios_base4InitC1Ev',0), (60,18,'__cxa_atexit',0)])
    return code, relocs


schedules = dict([
    template('31000000 f205c019 b41ea000 b01e2000 f405c01a',
             [(82,destroy),(84,instance),(83,handle),(83,destroy),(84,handle)]),
    template('b41ea000 f205c019 31000000 f405c01a b01e2000',
             [(83,handle),(84,instance),(82,destroy),(84,handle),(83,destroy)])])


def symbols(data, headers, names):
    table = headers[names.index('.symtab')]
    base = headers[table[6]][4]
    for k, pos, size, info, vis, index in struct.iter_unpack(
            '>IIIBBH', data[table[4]:table[4]+table[5]]):
        yield data[base+k:data.index(0,base+k)].decode(), pos, size, info, vis, index


def standalone(path):
    data, headers, names = sections(path)
    starts = [i for i,s in enumerate(names) if s == '.text.startup' or
              s.startswith('.text.startup._GLOBAL__sub_I_')]
    if len(starts) != 1 or names.count('.ctors') != 1 or data[16:18] != b'\0\1':
        return None
    text, ctors = starts[0], names.index('.ctors')
    def body(h):
        return data[h[4]:h[4]+h[5]]
    code = body(headers[text])
    if not re.fullmatch(r'[A-Za-z0-9_.$]+', names[text]):
        return None
    if code not in schedules or body(headers[ctors]) != bytes(4):
        return None
    syms = list(symbols(data,headers,names))
    local = [r for r in syms if r[0] == instance]
    if len(local) != 1 or local[0][2:5] != (1,1,0):
        return None
    _,offset,_,_,_,bss = local[0]
    if headers[bss][1] != 8 or offset >= headers[bss][5]:
        return None
    if any(index == text and (kind not in (2,3) or pos != 0)
           for name,pos,size,kind,vis,index in syms):
        return None
    refs = []
    targets = []
    for h in headers:
        if h[1] == 9:
            return None
        if h[1] != 4:
            continue
        for pos, info, add in struct.iter_unpack('>IIi',body(h)):
            name, value, size, kind, vis, index = syms[info>>8]
            if h[7] == text:
                if name == instance:
                    if index != bss:
                        return None
                elif index != 0 and name != '__sparc_get_pc_thunk.l7':
                    return None
                refs.append((pos,info&255,name,add))
            elif h[7] == ctors:
                if ((pos,info&255,add,value,size,kind,vis,index) != (0,3,0,0,len(code),2,0,text)
                        or not name.startswith('_GLOBAL__sub_I_')):
                    return None
                targets.append(name)
            elif (name == instance or (index == bss and value+add == offset)
                  or (index == text and names[h[7]] != '.eh_frame')):
                return None
    if refs == schedules[code] and len(targets) == 1:
        return targets[0], names[text]


def owners(layout):
    # Use actual output order, including the two CRT markers. Archive
    # members, nonstandard sections and unrelated objects stay in place.
    with layout.open() as fp:
        header = next(line for line in fp if line.startswith('.ctors '))
        _, start, size = header.split()
        rows = []
        for line in fp:
            if not line.strip():
                break
            if line.startswith(' .ctors '):
                _, pos, length, name = line.split()
                if int(length,16) != 4 or int(pos,16) != int(start,16)+len(rows)*4:
                    raise ValueError(line)
                rows.append(name)
    if (len(rows)*4 != int(size,16) or len(set(rows)) != len(rows)
            or Path(rows[0]).name not in ('crtbegin.o','crtbeginS.o')
            or Path(rows[-1]).name not in ('crtend.o','crtendS.o')):
        raise ValueError(('unrecognized constructor map',layout))
    return rows[1:-1]


def plan(layout):
    rows = owners(layout)
    matches = {}
    for name in rows:
        if re.fullmatch(r'/[a-zA-Z0-9_+./-]+\.o',name):
            fn = standalone(Path(name))
            if fn:
                matches[name] = fn
    # __do_global_ctors_aux walks backwards from __CTOR_END__. The last
    # matching input constructs first and its destructor is registered first.
    if matches:
        matches.popitem()
    return rows, matches


def prepare(layout, script):
    rows, skip = plan(layout)
    print(layout,len(rows),'constructors, consolidating',len(skip),flush=True)
    with script.open('x') as out:
        print('SECTIONS { /DISCARD/ : {',file=out)
        for path,(_,section) in skip.items():
            # A literal filename can open the input early and change which
            # COMDAT wins. A one-letter character class matches exactly the
            # same path without altering normal command-line input order.
            print('  '+path[:-1]+'[o](.ctors '+section+')',file=out)
        print('} } INSERT BEFORE .text;',file=out)


def tables(path):
    data, headers, names = sections(path)
    def region(name):
        h = headers[names.index(name)]
        return h[3],data[h[4]:h[4]+h[5]]
    text,code = region('.text')
    index = names.index('.text')
    syms = {v:n for n,v,_,info,_,j in symbols(data,headers,names)
            if j == index and (info&15) == 2}
    walker, = [pc for pc,name in syms.items() if name == '__do_global_ctors_aux']
    # Load end[-1], test for -1, call and decrement by a word.
    if code[walker-text+28:walker-text+68] != bytes.fromhex(
            'c205fffc 80a07fff 02800008 ae05fffc 9fc04000 ae05fffc c205c000 80a07fff 12bffffc 01000000'):
        raise ValueError('review SPARC CRT traversal')
    reloc = {addr:add for addr,info,add in struct.iter_unpack('>III',region('.rela.dyn')[1]) if info == 22}
    def table(name):
        addr,body = region(name)
        if body[:4] != b'\xff'*4 or body[-4:] != bytes(4):
            raise ValueError(name)
        return [syms[reloc.get(addr+i,struct.unpack_from('>I',body,i)[0])]
                for i in range(4,len(body)-4,4)]
    return table('.ctors'),table('.dtors'),text,len(code)


def verify(old, layout, new, updated):
    rows, skip = plan(layout)
    before, dtors, start, size = tables(old)
    after, final, dest, length = tables(new)
    keep = []
    for obj,fn in zip(rows,before,strict=True):
        if obj not in skip:
            keep.append((obj,fn))
        elif fn != skip[obj][0]:
            raise ValueError(('initializer mismatch',obj,fn))
    if keep != list(zip(owners(updated),after,strict=True)) or dtors != final:
        raise ValueError(('unrelated startup or termination change',new))
    original = [(n,obj,sec) for _,n,obj,sec in mapping['layout'](layout,start,size)
                if obj not in skip or sec != skip[obj][1]]
    actual = [(n,obj,sec) for _,n,obj,sec in mapping['layout'](updated,dest,length)]
    if original != actual or size-length != 68*len(skip):
        raise ValueError(('unrelated text change',new))
    print(new,len(before),'->',len(after),'retained in order, destructors',len(final),flush=True)


if __name__ == '__main__':
    command,*args = sys.argv[1:]
    {'prepare':prepare,'verify':verify}[command](*map(Path,args))
