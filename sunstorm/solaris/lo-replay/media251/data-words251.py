"""Use SS2 data reads to order whole linker inputs with matching lifetimes."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'data-place251.py'))
profile = runpy.run_path(str(here.parent/'ss2-16/desktop-words251.py'))
model = runpy.run_path(str(here/'window-order251.py'))
check = ops['check']


def select(rows,groups):
    # Word addresses are exact within a group. Never mark an entire
    # dispatch table as read because one method was used.
    lo = rows[0][0]
    hi = rows[-1][0]+rows[-1][1]
    hits = [(n,[key for key in words if lo <= key < hi]) for n,words in groups]
    words = {key:(key,4) for _,items in hits for key in items}
    check(words, 'no matching reads')
    blocks, activity, phases = model['masks'](rows,0,words,hits)
    original = list(range(len(rows)))
    before = model['pages'](rows,original,blocks,phases)
    check(all(x[3] and x[4] for x in before.values()), 'incomplete launch coverage')
    print(len(rows),'groups,',len(activity),'active,',len(words),'words')
    print('control',before)
    best = None
    for label,order in model['candidates'](rows,activity,phases):
        check(sorted(order) == original, 'missing group')
        result = model['pages'](rows,order,blocks,phases)
        # Guard the distinct page counts for both launches, all phases
        # together, the sum over phases and the sum over shorter intervals.
        if any(x>y for k in result for x,y in zip(result[k],before[k],strict=True)):
            continue
        score = sum(k[1]*row[0] for k,row in result.items())
        if best is None or score < best[0]:
            best = (score,label,order,result)
    check(best and best[0] < sum(k[1]*row[0] for k,row in before.items()),
          'no qualifying data order')
    print('selected',best[1],best[3])
    return best[2]


def arrange(elf,control,link,script,guest,output,pool=None):
    exe,groups = profile['read'](elf,guest)
    plain = ops['ops']['Executable'](control.read_bytes())
    check(exe.sec == plain.sec and all(exe.bytes(s) == plain.bytes(s)
          for s in (*ops['kinds'],'.text','.got')), 'different control link')
    source = script.read_text()
    result = source
    for name in ops['kinds']:
        print(name,flush=True)
        head,parts,tail = ops['groups'](plain,link,source,name)
        order = select([(a,n,None,None) for a,n,_ in parts],groups)
        result = ops['change'](result,name,head+[k for i in order for k in parts[i][2]]+tail)
    ops['permutation'](plain,link,source,result)
    if pool:
        print('.rodata.str1.8',flush=True)
        base,data = ops['strings'](plain,link)
        records = ops['records'](data)
        order = select([(base+i,len(s),None,None) for i,s in records[:-1]],groups)
        with pool.open('xb') as stream:
            for i in [*order,len(records)-1]:
                stream.write(records[i][1])
        ops['pool_spans'](plain,link,pool)
    with output.open('x') as stream:
        stream.write(result)


if __name__ == '__main__':
    arrange(*map(Path,sys.argv[1:]))
