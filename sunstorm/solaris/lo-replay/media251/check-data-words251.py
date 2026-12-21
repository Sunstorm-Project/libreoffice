"""Check desktop-read stream acceptance, group boundaries and byte identity."""
from array import array
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
planner = runpy.run_path(str(here/'data-words251.py'))
profile = planner['profile']
place = planner['ops']
check = place['check']


def reject(call, message):
    try:
        call()
    except ValueError as error:
        check(str(error) == message, error)
        return
    raise AssertionError('expected rejection of '+message)


def exercise(elf,link,script):
    exe = place['ops']['Executable'](elf.read_bytes())
    head = [0x53535452,*profile['signature'](exe.b)]
    lo = exe.sec['.rodata'][3]//4
    starts = (1,9,11,20,23,30)
    entries = [x for n in starts for x in (0x80000000|n,lo,lo+1)]
    masks = [0xfffffffe,0xfffffffe,0x7fe,0x7ff800,0xff800000]+[0xfffffffe]*6
    tail = [0xffffffff,*masks,0,0xfffffffe]
    with TemporaryDirectory() as root:
        vm = Path(root)
        tags = runpy.run_path(str(profile['here']/'heap-report251.py'))['phases']()[1]
        (vm/'tags52').write_text(''.join(f'{i} {tag}\n' for i,tag in enumerate(tags,1)))

        def probe(words):
            data = array('I',words)
            if sys.byteorder == 'little':
                data.byteswap()
            (vm/'reads329').write_bytes(data.tobytes())
            return profile['read'](elf,vm)[1]

        good = head+entries+tail
        result = probe(good)
        check([(n,list(h)) for n,h in result] ==
              [(n,[lo*4,lo*4+4]) for n in starts], 'unexpected words')
        for index,value,error in [(1,head[1]^1,'wrong desktop image'),
                                  (9,0x80000000,'bad interval sequence'),
                                  (10,0,'outside data ranges'),
                                  (11,lo,'invalid first read'),
                                  (10,(3<<24)|lo,'invalid first read'),
                                  (-2,1,'incomplete trace'),(-1,0,'incomplete trace')]:
            wrong = good.copy()
            wrong[index] = value
            reject(lambda:probe(wrong),error)

    source = script.read_text()
    reversed_order = source
    for name in place['kinds']:
        prefix, parts, suffix = place['groups'](exe,link,source,name)
        check(len(parts)>2 and all(a%8==n%8==0 for a,n,_ in parts),'bad alignment')
        check(sum(n for _,n,_ in parts) == parts[-1][0]+parts[-1][1]-parts[0][0],
              'group overlap or gap')
        keys = prefix+[k for _,_,part in reversed(parts) for k in part]+suffix
        reversed_order = place['change'](reversed_order,name,keys)
        reject(lambda:place['change'](source,name,keys[:-1]),'changed link inputs')
        damaged = keys.copy()
        damaged[0] = damaged[-1]
        reject(lambda:place['change'](source,name,damaged),'changed link inputs')
    spans = place['permutation'](exe,link,source,reversed_order)
    check(any(a!=b for a,_,b in spans),'reversal failed')
    reject(lambda:place['permutation'](exe,link,source,' '+source),
           'non-permutation or broken alignment group')
    print('checked first reads, alignment, reversed order and 12 negative cases')


if __name__ == '__main__':
    exercise(*map(Path,sys.argv[1:]))
