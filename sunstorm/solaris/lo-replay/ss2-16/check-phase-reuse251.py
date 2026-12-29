# SPDX-License-Identifier: MPL-2.0
"""Check read history at process and operation boundaries, including real launch totals."""
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'phase-reuse251.py'))
Access, group = ops['Access'], ops['group']
reuse = runpy.run_path(str(here/'startup-reuse251.py'))


def check(ok, label):
    if not ok:
        raise ValueError(label)


def frequencies():
    prefix = ops['prefix']
    files = {prefix+'a': {(app, mode, 0): 512 for app in reuse['apps'] for mode in ops['launches']},
             prefix+'b': {('calc', 'open', 0): 512*9}, '/other': {('calc', 'open', 0): 4096}}
    files[prefix+'a'].update({('calc', 'open', n): 2048 for n in (512, 1536)})
    rows = reuse['distribution'](files)
    check(len(rows)==7 and rows['calc','open','a']=={1:512,4:1024}
          and rows['calc','reopen','a']=={1:512}
          and rows['calc','open','b']=={9:512}, 'frequency collisions')
    for key, n in [(('calc','open',1),512), (('calc','open',0),1),
                   (('calc','open',0),0), (('writer','end',0),512)]:
        try:
            reuse['distribution']({**files, prefix+'x':{key:n}})
        except ValueError:
            continue
        raise ValueError('bad frequency accepted')
    try:
        reuse['distribution']({prefix+'b':files[prefix+'b']})
    except ValueError:
        return
    raise ValueError('partial run accepted')


def fixtures():
    # Unordered and discontiguous offsets, different files sharing an
    # offset, and a partly overlapping range in the same operation.
    proc = Access()
    launch = defaultdict(Counter)
    proc.add('open', 'a', 1024, 1536, launch['a'])
    proc.add('open', 'a', 0, 1536, launch['a'])
    proc.add('open', 'b', 0, 512, launch['b'])
    check(launch['a'] == {'new_file': 2560, 'within': 512}, 'launch overlap')
    step = Counter()
    proc.add('first', 'a', 1024, 512, step)
    proc.add('first', 'a', 1024, 512, step)
    proc.add('first', 'b', 512, 512, step)
    proc.add('first', 'c', 0, 1024, step)
    check(step == {'from_launch': 512, 'within': 512, 'new_range': 512,
                   'new_file': 1024, 'also_at_launch': 1024}, 'first edit')
    step = Counter()
    proc.add('formula', 'a', 1024, 512, step)
    proc.add('formula', 'c', 0, 1024, step)
    check(step == {'from_action': 1536, 'also_at_launch': 512}, 'second edit')
    proc.add('down', 'a', 0, 512, Counter())
    proc.add('save', 'a', 512, 1024, Counter())
    proc.add('open-exit', 'a', 1536, 512, Counter())
    proc.finish(launch)
    check(launch['a'] == {'new_file': 2560, 'within': 512,
                          'interaction_unique': 1024, 'interaction_total': 1536,
                          'save_unique': 512, 'save_total': 512, 'exit_unique': 512,
                          'exit_total': 512, 'no_later_read_unique': 512,
                          'no_later_read_total': 512}, 'ordered attribution')
    check(launch['b']['no_later_read_total'] == 512, 'file identity')
    new = Access()
    launch = defaultdict(Counter)
    new.add('reopen', 'a', 1024, 512, launch['a'])
    new.add('end', 'a', 1024, 512, Counter())
    new.finish(launch)
    check(launch['a'] == {'new_file': 512, 'interaction_unique': 512,
                          'interaction_total': 512}, 'fresh process')
    for pos, length in [(-512, 512), (1, 512), (512, 1), (0, 0), (0, -512)]:
        try:
            new.add('end', 'a', pos, length, Counter())
        except ValueError:
            continue
        raise ValueError('accepted invalid sector')
    check(group('end') == 'scroll' and group('reopen-start') == 'between'
          and group('reopen-exit') == 'exit', 'phase boundary')
    print('Process windows, file identities, overlaps and five invalid ranges passed')


def action_sources():
    actions = runpy.run_path(str(here/'action-sources251.py'))
    proc = Access()
    proc.add('open','bin',512,512,Counter())
    events = []
    for step in ('first','formula','formula'):
        proc.add(step,'bin',0,1024,Counter(),observe=lambda *event:events.append(event))
    check(events==[('bin',i*512,kind,bool(i)) for pair in (
        ('new_range','from_launch'),('from_action','from_action'),('within','within'))
        for i,kind in enumerate(pair)],'launch history lost')
    sections = [(4,256,'.text'),(256,480,'.rodata')]
    rows = [(4,170,('.text','a')),(170,256,('.text','b')),(256,480,('.rodata','b'))]
    counts = {(0,512):1536}
    check(actions['attribute'](sections,rows,counts)=={
        ('.text','a'):498,('.text','b'):258,('.rodata','b'):672,('[outside]','-'):108},
        'wrong source boundary')
    try:
        actions['attribute'](sections,rows[:-1],counts)
    except ValueError as e:
        check(str(e)=='unbalanced section ownership','wrong ownership rejection')
    else:
        raise ValueError('accepted missing constant owner')


def verify(vm, blockmap):
    # Independent launch-only counter uses one mapped extent per sector.
    files = reuse['measure'](blockmap, vm, launch_only=True)
    freq = reuse['distribution'](files)
    _, rows = ops['measure'](vm, blockmap)
    totals = defaultdict(Counter)
    for name, records in files.items():
        if name.startswith(ops['prefix']):
            for (app, phase, _), size in records.items():
                totals[app+'-'+phase][name] += size - 512
    for app in reuse['apps']:
        for mode in ops['launches']:
            tag = app+'-'+mode
            hits = Counter({k: v['within'] for k,v in rows[tag].items()})
            check(set(hits) == set(totals[tag]) and hits == totals[tag], tag)
            for path, counts in rows[tag].items():
                bins = freq[app,mode,path.removeprefix(ops['prefix'])]
                check(sum(bins.values()) == counts['new_file'] and
                      sum((n-1)*size for n,size in bins.items()) == counts['within'],
                      ('per-file frequency mismatch', tag, path))
    print('All six independent per-file launch comparisons passed')


if __name__ == '__main__':
    frequencies()
    fixtures()
    action_sources()
    if len(sys.argv) > 1:
        verify(*map(Path, sys.argv[1:]))
