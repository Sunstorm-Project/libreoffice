# SPDX-License-Identifier: MPL-2.0
"""Refresh the portable SS2 desktop order from the matching execution trace."""
from collections import defaultdict
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
model = runpy.run_path(str(here/'window-order251.py'))
inputs = runpy.run_path(str(here/'desktop-inputs251.py'))
place = runpy.run_path(str(here/'window-place251.py'))
check = model['check']


def portable(link, profile):
    """Undo expansion of object selectors, never infer a compiler or SDK path."""
    known = {}
    original = (profile/'order.ld').read_text().splitlines()
    expanded = (link/'order.ld').read_text().splitlines()
    pattern = inputs['selector']
    for a,b in zip(original,expanded,strict=True):
        if a in ('.text : {', '.data.rel.ro : {', '.rodata : {', '}'):
            check(a == b, 'changed placement directive')
            continue
        x,y = pattern.fullmatch(a),pattern.fullmatch(b)
        check(x and y and x.groups()[1:] == y.groups()[1:], 'changed input selector')
        check(known.setdefault(y[1],x[1]) == x[1], 'ambiguous build root')
    check(len(set(known.values())) == len(known), 'duplicate input spelling')
    # New inline functions can belong to units that had no earlier selector.
    base, = {p[:-len(k)] for p,k in known.items() if k.startswith('objects/')
             and p.endswith('/'+k)}
    for name in (profile/'body').read_text().splitlines():
        if name.startswith('objects/'):
            check(known.setdefault(base+name,name) == name, 'mixed object roots')
    entries = [p for p,k in known.items() if k == 'generated/entry.o']
    entry, = entries
    root = Path(entry).parent
    # The four runtime inputs are appended by class-runtime251.sh on
    # the trial link only. Let the linker keep them in their native order.
    extra = {str(root/'inputs'/unit) for unit in (
        'class_type_info.o','si_class_type_info.o','vmi_class_type_info.o','tinfo.o')}
    return known,extra


def inventory(link, profile, mode):
    known,extra = portable(link,profile)
    binary = link/mode/'soffice.bin'
    rows, names, adjust = model['read_layout'](binary,link/mode/'exec.map')
    keys = []
    runtime = []
    for i,name in enumerate(names):
        m = inputs['selector'].fullmatch('  '+name)
        check(m, 'invalid text input')
        obj = m[1]
        if obj in extra:
            runtime.append(i)
            path = 'runtime/'+Path(obj).name
        else:
            check(obj in known, 'unknown text input '+obj)
            path = known[obj]
        keys.append(path+(m[2] or '')+m[3])
    check(len(set(keys)) == len(rows), 'duplicate relative selector')
    check(({rows[i][2] for i in runtime} == (extra if mode == 'trial' else set())),
          'unexpected class runtime')
    return rows,keys,adjust,runtime


def improve(rows, order, blocks, activity, phases):
    """Exchange equal-length inputs, keeping every 4 KiB operation set intact.

    Exclude split inputs from swaps, but count the actual observed entries
    on either side of a page boundary. Charge both possible 8 KiB
    neighbors even when they have no exchangeable inputs.
    """
    result = list(order)
    table = defaultdict(dict)
    buckets = defaultdict(list)
    base = rows[0][0]
    for slot,i in enumerate(order):
        end = base+rows[i][1]
        if i in blocks:
            for delta,mask in blocks[i].items():
                page = (base+delta)//4096
                table[page][slot] = table[page].get(slot,0) | mask
            if i in activity and base//4096 == (end-1)//4096:
                # Same length and same operation set guarantee unchanged
                # per-operation coverage at both page sizes.
                ops = sum(1 << p for p,w in phases.items() if w & activity[i])
                buckets[rows[i][1],ops].append((slot,base//4096))
        base = end

    def remaining(page,slot):
        mask = 0
        for pos,hits in table.get(page,{}).items():
            if pos != slot:
                mask |= hits
        return mask

    totals = {p:remaining(p,None) for p in table}
    for peers in buckets.values():
        for ix,(left,a) in enumerate(peers):
            first = table[a][left]
            a0 = remaining(a,left)
            neighbors = [a0 | totals.get(((a+s)^1)-s,0) for s in (0,1)]
            best = 0
            for right,b in peers[ix+1:ix+33]:
                second = table[b][right]
                if a == b or first == second:
                    continue
                b0 = remaining(b,right)
                # A bit covered by the rest of the page costs nothing.
                delta = ((first & ~a0).bit_count() + (second & ~b0).bit_count()
                         - (second & ~a0).bit_count() - (first & ~b0).bit_count())
                for shift,a8 in enumerate(neighbors):
                    peer = ((b+shift)^1)-shift
                    if peer == a:
                        continue
                    b8 = b0 | totals.get(peer,0)
                    delta += ((first & ~a8).bit_count() + (second & ~b8).bit_count()
                              - (second & ~a8).bit_count() - (first & ~b8).bit_count())
                if delta > best:
                    best,choice = delta,(right,b,b0,second)
            if best:
                right,b,b0,second = choice
                table[a][left],table[b][right] = second,first
                totals[a],totals[b] = a0|second,b0|first
                result[left],result[right] = result[right],result[left]
    return result


def arrange(elf, link, profile, guest, output):
    rows,keys,adjust,runtime = inventory(link,profile,'trial')
    code = model['windows']['executed']['code']
    check(code(elf) == code(link/'trial/soffice.bin'), 'wrong executable text')
    expected = runpy.run_path(str(here.parent/'ss2-16/heap-report251.py'))['phases']()[1]
    check((guest/'tags52').read_text().splitlines() ==
          [f'{i} {tag}' for i,tag in enumerate(expected,1)], 'unexpected phase order')
    verified,groups = model['windows']['read'](
        elf,guest/'blocks52',guest/'visits327',guest/'tags52')
    blocks,activity,phases = model['masks'](rows,adjust,verified,groups)
    check(all(phases[k] and any(mask & phases[k] for mask in activity.values())
              for k in (1,9,11,20,23,30)), 'incomplete launches')
    original = list(range(len(rows)))
    baseline = model['pages'](rows,original,blocks,phases)
    print('baseline',baseline,flush=True)
    fixed = set(runtime)
    def score(order):
        check(sorted(order) == original, 'bad permutation')
        cost = model['pages'](rows,order,blocks,phases)
        return model['score'](cost),cost
    limit,_ = score(original)
    best = limit
    for tag,proposal in model['candidates'](rows,activity,phases):
        # Exclude class-runtime objects before refining. They are never
        # selectors in the portable profile and must stay at the tail.
        order = [i for i in proposal if i not in fixed] + runtime
        for step in range(3):
            points,cost = score(order)
            ok = all(all(a<=b for a,b in zip(row,baseline[k])) for k,row in cost.items())
            print(tag,step,points,ok,flush=True)
            if ok and points < best:
                best,selected = points,order
                print('best',tag,step,cost,flush=True)
            if step == 2 or any(cost[k][i] > baseline[k][i] for k in cost for i in (1,2,3,4)):
                break
            order = improve(rows,order,blocks,{i:v for i,v in activity.items() if i not in fixed},phases)
    check(best < limit, 'no qualifying placement')
    _,tail = place['plan'](profile/'order.ld')
    with output.open('x') as stream:
        print('.text : {',file=stream)
        for i in selected:
            if i not in fixed:
                print('  '+keys[i],file=stream)
        stream.write('}'+tail)
    print('selected',best,'from',limit)


def verify(reference, candidate):
    before,after = [p/'desktop/profile' for p in (reference,candidate)]
    order,tail = place['plan'](after/'order.ld')
    check(tail == place['plan'](before/'order.ld')[1], 'changed data order')
    check((before/'body').read_bytes() == (after/'body').read_bytes(), 'changed link inputs')
    for mode in ('control','trial'):
        def image(root, profile):
            link = root/'linked'
            rows,keys,_,runtime = inventory(link,profile,mode)
            raw = place['ops']['Executable']((link/mode/'soffice.bin').read_bytes())
            spans = {k:(pos,n) for k,(pos,n,_,_) in zip(keys,rows,strict=True)}
            return raw,spans,[keys[i] for i in runtime]
        old,a,extra = image(reference,before)
        new,b,actual = image(candidate,after)
        check(actual == extra and list(b) == order+extra, 'unexpected final placement')
        place['verify_text'](old,new,a,b,lambda name:name)


if __name__ == '__main__':
    command,*args = sys.argv[1:]
    {'arrange':arrange,'verify':verify}[command](*map(Path,args))
