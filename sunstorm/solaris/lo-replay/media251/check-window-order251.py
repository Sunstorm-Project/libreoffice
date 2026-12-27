"""Cross-check the locality model against explicit page sets."""
from collections import defaultdict
from pathlib import Path
import runpy

model = runpy.run_path(str(Path(__file__).with_name('window-order251.py')))
rows = []
at = 4092
for i in range(80):
    size = (4, 4096, 8196, 128, 512, 36)[i % 6]
    rows.append((at, size, str(i), '.text'))
    at += size
groups = [(p,[p,p+1,2]) for p in range(1,32) for _ in range(2)]
groups += [(31,[1,69])]
verified = {i:(pos-1024+size-4, 4) for i,(pos,size,_,_) in enumerate(rows) if 1 <= i <= 32 or i == 69}
blocks, activity, phases = model['masks'](rows,-1024,verified,groups)
for tag, order in model['candidates'](rows,activity,phases):
    if sorted(order) != list(range(len(rows))):
        raise AssertionError(tag)
    cost = model['pages'](rows,order,blocks,phases)
    assert set(cost) == {(app,k) for app in ('calc','writer','draw') for k in (4,8,'8+4')}
    loc = {}
    at = rows[0][0]
    for i in order:
        at += rows[i][1]
        loc[i] = at-4
    for (app,k), actual in cost.items():
        first, last = dict(calc=(1,10),writer=(11,22),draw=(23,31))[app]
        per_phase = defaultdict(set)
        intervals = 0
        for phase, keys in groups:
            if first <= phase <= last:
                pages = {(loc[key]-4096)//8192 if k=='8+4' else loc[key]//(k*1024)
                         for key in keys}
                intervals += len(pages)
                per_phase[phase].update(pages)
        expected = (intervals, len(set.union(*per_phase.values())),
                    sum(map(len,per_phase.values())), len(per_phase[first]),
                    len(per_phase[dict(calc=9,writer=20,draw=30)[app]]))
        if actual != expected:
            raise AssertionError((tag,app,k,actual,expected))
for pos in (rows[0][0]-4,rows[0][0]+1,at):
    try:
        model['masks'](rows,0,{1:(pos,4)},[(1,[1])])
    except ValueError:
        continue
    raise AssertionError(('accepted invalid entry',pos))
print('verified interval, application and operation page counts and invalid addresses')

refresh = runpy.run_path(str(Path(__file__).with_name('desktop-windows251.py')))
# Two pairs with alternating visits, separated by a boundary. The only
# useful exchange reunites the inputs that are entered in the same window.
def exchange(width):
    rows = [(i*width,width,'object%d'%i,'.text') for i in range(4)]
    groups = [(p,hits) for p in range(1,32) for hits in ([0,2],[1,3])]
    verified = {i:(i*width,4) for i in range(4)}
    blocks,activity,phases = model['masks'](rows,0,verified,groups)
    order = refresh['improve'](rows,list(range(4)),blocks,activity,phases)
    if sorted(order)!=list(range(4)):
        raise AssertionError('lost input')
    control = model['pages'](rows,list(range(4)),blocks,phases)
    trial = model['pages'](rows,order,blocks,phases)
    for key,row in trial.items():
        factor = 2 if (width,key[1]) in ((2048,4),(2048,'8+4'),(4096,8)) else 1
        if row[1:] != control[key][1:] or row[0]*factor != control[key][0]:
            raise AssertionError((width,order,key,row,control[key]))
    return order

if exchange(8192) != list(range(4)) or any(exchange(w)==list(range(4)) for w in (2048,4096)):
    raise AssertionError('unexpected placement')
print('verified exchanges within and between 8 KiB pages and stable isolated entries')

def name_grids():
    # Check dynamic strings and symbol records against the independent
    # byte walker at both parities, including table and name boundaries.
    from types import SimpleNamespace
    probe = runpy.run_path(str(Path(__file__).with_name('check-desktop-names251.py')))
    names = probe['ops']
    groups = [(n, [4092,4096,8188,8192,12288,20476]) for n in range(1,32)]
    source = SimpleNamespace(ss=(0,0,0,4092),t=bytes(20480),sy=[])
    for shift in (0,4,4096,8192):
        dest = SimpleNamespace(ss=(0,0,0,4092+shift),t=source.t,sy=[])
        ranges = {0: [(pos-4092,pos-4089,1<<i)
                      for i,(_,words) in enumerate(groups) for pos in words]}
        phases = {n:1<<i for i,(n,_) in enumerate(groups)}
        actual = names['visits'](dest,{},phases,ranges)
        assert actual == probe['pages'](groups,source,dest,{})
    old = SimpleNamespace(ds=(0,0,0,8188,0,32),names=['a','b'],sy=[0,1],
                          sec={'.hash':(0,0,0,12272,0,20)},b=bytes(16384),word=lambda _:1)
    new = SimpleNamespace(**{**vars(old),'names':['b','a']})
    groups = [(n,[8188,8204,12284,12288]) for n in range(1,32)]
    active = {(i,off):(1<<31)-1 for i in (0,1) for off in (0,16)}
    assert names['record_visits'](old,active,phases,[1,0]) == probe['record_tally'](groups,old,new)
    print('verified dynamic names and records at both 8 KiB origins')

name_grids()


def damaged_links(before,after):
    import struct
    place = refresh['place']
    image = place['ops']['Executable']
    def load(root):
        rows,keys,_,_ = refresh['inventory'](root/'linked',root/'desktop/profile','trial')
        spans = {k:(pos,n) for k,(pos,n,_,_) in zip(keys,rows,strict=True)}
        return image((root/'linked/trial/soffice.bin').read_bytes()),spans

    old,a = load(before)
    new,b = load(after)
    def verify(candidate,spans):
        place['verify_text'](old,candidate,a,spans,lambda k:k)
    verify(new,b)
    def reject(candidate,spans,wanted):
        try:
            verify(candidate,spans)
        except (ValueError,RuntimeError,AssertionError,SystemExit) as err:
            if wanted not in str(err):
                raise
        else:
            raise AssertionError(wanted)
    def changed(offset):
        data = bytearray(new.b)
        data[offset] ^= 4
        return image(bytes(data))

    text = list(new.sec).index('.text')
    for kind in (18,34):
        idx = next(i for i,(_,_,size,info,_,sh) in enumerate(new.sy)
                   if info==kind and size and sh==text)
        reject(changed(new.sec['.dynsym'][4]+16*idx+7),b,'function address')
    reject(changed(27),b,'program entry')
    tags = struct.iter_unpack('>II',new.bytes('.dynamic'))
    slot, = (i for i,(tag,_) in enumerate(tags) if tag==12)
    reject(changed(new.sec['.dynamic'][4]+8*slot+7),b,'loader contract')
    bad = b.copy()
    key = next(iter(bad))
    pos,n = bad[key]
    bad[key] = pos,n+4
    reject(new,bad,'contribution size')
    print('rejected five damaged link inputs')


if __name__ == '__main__':
    import sys
    if sys.argv[1:]:
        damaged_links(*map(Path,sys.argv[1:]))
