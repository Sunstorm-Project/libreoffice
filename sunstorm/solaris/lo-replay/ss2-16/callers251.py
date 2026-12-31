# SPDX-License-Identifier: MPL-2.0
"""Find candidate callers in stripped SPARC images using matching compiler objects.

Requires the call report from save-profile251. Direct call targets must
agree with the object relocation and all other non-relocated instructions
in the function must match the installed code. Not proof of uniqueness
outside the supplied objects. Never assign a nearest preceding symbol.
"""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import runpy
import struct
import sys

trace = runpy.run_path(str(Path(__file__).with_name('executed251.py')))


def callers(data, text, address, targets):
    if data[:6] != b'\x7fELF\x01\x02' or struct.unpack_from('>HH',data,16) != (1,2):
        raise ValueError('expected SPARC ELF32 relocatable object')
    start, = struct.unpack_from('>I',data,32)
    size,count = struct.unpack_from('>HH',data,46)
    sections = list(struct.iter_unpack('>10I',data[start:start+size*count]))
    for section in sections:
        if section[1] != 4:
            continue
        sym = sections[section[6]]
        code = sections[section[7]]
        if not code[2] & 4:
            continue
        pool = sections[sym[6]]

        def name(offset):
            pos = pool[4]+offset
            return data[pos:data.index(0,pos,pool[4]+pool[5])].decode()

        functions = []
        for n,v,z,kind,_,idx in struct.iter_unpack('>IIIBBH',data[sym[4]:sym[4]+sym[5]]):
            if idx == section[7] and kind & 15 == 2 and z and v+z <= code[5]:
                functions.append((v,v+z,name(n)))
        records = list(struct.iter_unpack('>III',data[section[4]:section[4]+section[5]]))
        relocated = {r[0] for r in records}
        for pos,info,addend in records:
            if info & 255 not in (7,18) or addend:
                continue
            symbol, = struct.unpack_from('>I',data,sym[4]+(info>>8)*16)
            target = name(symbol)
            for site in targets.get(target,()):
                delta = site-pos-address
                for begin,end,caller in functions:
                    if not begin <= pos < end or delta+begin < 0 or delta+end > len(text):
                        continue
                    checked = 0
                    for j in range(begin,end,4):
                        if j in relocated:
                            continue
                        x,y = code[4]+j,delta+j
                        if data[x:x+4] != text[y:y+4]:
                            break
                        checked += 1
                    else:
                        if checked >= 12:
                            yield site, caller, checked


def report(table, image, objects):
    targets = defaultdict(set)
    rows = {}
    address,_,text = trace['code'](image)
    with table.open() as stream:
        for row in csv.DictReader(stream,delimiter='\t'):
            if row['module'] != image.name or not row['target']:
                continue
            site = int(row['site'],16)
            if not address <= site <= address+len(text)-4:
                raise ValueError('site outside image')
            op, = struct.unpack_from('>I',text,site-address)
            if op >> 30 != 1 or (site + (op << 2)) & 0xffffffff != int(row['destination'],16):
                raise ValueError('call disagrees with image')
            targets[row['target']].add(site)
            rows[site] = row
    matches = defaultdict(set)
    for obj in objects:
        for site,caller,n in callers(obj.read_bytes(),text,address,targets):
            matches[site].add((obj.name,caller,n))
    out = csv.writer(sys.stdout,delimiter='\t')
    out.writerow(['site','block_entries','object','caller','matched_words','target'])
    for site in sorted(matches,key=lambda i:-int(rows[i]['block_entries'])):
        if len(matches[site]) == 1:
            out.writerow([hex(site),rows[site]['block_entries'],*next(iter(matches[site])),rows[site]['target']])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('table',type=Path)
    cli.add_argument('image',type=Path)
    cli.add_argument('objects',nargs='+',type=Path)
    args = cli.parse_args()
    report(args.table,args.image,args.objects)
