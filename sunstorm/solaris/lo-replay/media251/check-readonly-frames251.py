"""Compare SPARC V7 CIE, FDE and lookup records across the segment change."""
from pathlib import Path
import runpy
import struct

ops = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, check = ops['Elf'], ops['check']


def normalized(e, readonly, original_pc=None):
    base, offset, size = e.sec['.eh_frame'][3:6]
    check(e.sec['.eh_frame'][2] == (2 if readonly else 3), 'frame flags')
    loads = [e.unpack('8I', e.word(28)+32*i) for i in range(e.unpack('H',44)[0])]
    loads = [h for h in loads if h[0]==1]
    segment, = [h for h in loads if h[2]<=base and base+size<=h[2]+h[4]]
    check(segment[1]+base-segment[2]==offset and bool(segment[6]&2)!=readonly, 'frame mapping')
    check(not any(base<=a<base+size for a,_,_ in ops['relocations'](e)), 'dynamic frame relocation')
    data = bytearray(e.bytes('.eh_frame'))
    header = e.bytes('.eh_frame_hdr')
    start = e.sec['.eh_frame_hdr'][3]
    check(header[:4]==bytes.fromhex('011b033b') and
          start+4+struct.unpack_from('>i',header,4)[0]==base, 'frame header')
    entries = []
    pos = 0

    def relative(i, section):
        address = base+i+struct.unpack_from('>i',data,i)[0]
        va,_,length = e.sec[section][3:6]
        check(va<=address<va+length, (section,address))
        struct.pack_into('>I',data,i,address-va)
        return address

    while pos+8 <= size:
        length, cie = struct.unpack_from('>II',data,pos)
        if not length:
            break
        check(pos+length+4<=size, 'frame extent')
        if not cie:
            if data[pos+8:pos+14]==b'\x01zPLR\0':
                check(data[pos+18]==0x9b, 'personality encoding')
                relative(pos+19,'.data')
            else:
                check(data[pos+8:pos+12]==b'\x01zR\0','unknown CIE')
        else:
            pc = relative(pos+8,'.text')
            entries.append((pc,pos))
            if original_pc is not None:
                # Validate the linker's lookup using the real address. Only
                # compare the records after undoing code placement.
                old = original_pc[pc]
                struct.pack_into('>I',data,pos+8,old-e.sec['.text'][3])
            check(data[pos+16] in (0,4),'FDE augmentation')
            if data[pos+16]:
                relative(pos+17,'.gcc_except_table')
        pos += length+4
    check(not any(data[pos:]), 'frame tail')
    actual = [(start+a,start+b-base) for a,b in struct.iter_unpack('>ii',header[12:])]
    check(len(entries)==e.word(e.sec['.eh_frame_hdr'][4]+8) and
          actual==sorted(entries), 'FDE search table')
    return data, len(entries), sum(h[5] for h in loads if h[6]&2)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('original',type=Path)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--clients',action='store_true')
    args = parser.parse_args()
    names = (ops['core'],*ops['apps'])
    if args.clients:
        recipe = runpy.run_path(str(Path(__file__).with_name('shared-unwind251.py')))
        names = (*recipe['clients'], *recipe['font_recipe']()['clients'])
    image = runpy.run_path(str(Path(__file__).with_name('check-program251.py')))['Image']
    totals = [0,0,0]
    for name in names:
        sources = args.original/name, args.candidate/name
        before,after = map(image,sources)
        check(all(getattr(before,k)==getattr(after,k)
                  for k in ('needed','defs','refs','weak_refs')), ('interface drift',name))
        old,new = [Elf(f.read_bytes()) for f in sources]
        a,count,writable = normalized(old,False)
        b,other,remaining = normalized(new,True)
        check(a==b and count==other and remaining<writable, name)
        delta = writable-remaining
        totals[0] += count
        totals[1] += delta
        totals[2] += len(new.b)-len(old.b)
        print(name,count,'frames',delta,'fewer writable bytes')
    print(len(names),'images',totals[0],'frames',totals[1],'fewer writable bytes',
          totals[2],'file byte delta')
