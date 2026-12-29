# SPDX-License-Identifier: MPL-2.0
"""Exercise a sealed order against its seed and deliberately damaged inputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ops = runpy.run_path(str(Path(__file__).with_name('desktop-pool251.py')))
seed,plan,selected,*extra = map(Path,sys.argv[1:])
source = seed.read_bytes()
receipt = json.loads(plan.read_text())
rebuild = ops['rebuild']
assert rebuild(source,receipt)==selected.read_bytes()


def reject(blob, **updates):
    try:
        rebuild(blob,{**receipt,**updates})
    except ValueError:
        return
    raise AssertionError('accepted bad string order')


ids = receipt['order']
reject(source[:-1])
reject(source,order=ids[:-1])
reject(source,order=ids[:-1]+[ids[0]])
reject(source,order=ids[1:]+ids[:1])
reject(source,order=[False]+ids[1:])
reject(source,order=[ids[1],ids[0]]+ids[2:])
reject(source,selected=receipt['seed'])
print('Seed replay and seven rejection cases passed')


def audit(link,proof,vm,stage):
    # Independently cut all action windows, including navigation after reopen.
    # Require the archived SS2 evidence before fitting or scoring the order.
    manifest = (vm/'SHA256SUMS').read_bytes()
    if sha256(manifest).hexdigest()!='43b4ccc605611e5076ab9826431277864c436090e33e989885716b4d642ed38b':
        raise ValueError('review SS2 capture')
    for line in manifest.decode().splitlines():
        digest,name = line.split('  ',1)
        if ops['digest'](vm/name)!=digest:
            raise ValueError(('capture changed',name))
    exe = ops['E'](link.read_bytes())
    if ops['digest'](link)!=receipt['before']['trial']:
        raise ValueError('wrong reference link')
    start,rows,uses = ops['references'](exe,ops['E'](proof.read_bytes()),source)
    launches = ops['measure'](vm,stage,exe)
    phase = runpy.run_path(str(ops['here'].parent/'ss2-16/phase-reuse251.py'))
    counts = Counter()

    def observe(tag,name,offset,reason,opened):
        if name==phase['prefix']+'program/soffice.bin':
            app,step = tag.split('-',1)
            mode = step if step in phase['launches'] else phase['group'](step)
            counts[app,mode,offset] += 512

    phase['measure'](vm,vm/'map.tsv',on_sector=observe)
    if launches!={k:v for k,v in counts.items() if k[1] in phase['launches']}:
        raise ValueError('launch read partition')
    for mode in ('open','reopen','edit','scroll','save','exit'):
        scores = ops['weights'](uses,counts,mode)
        old,new = [ops['coverage'](start,rows,order,scores) for order in (range(len(rows)),ids)]
        if new-old or not old-new:
            raise ValueError(('review page model',mode,new-old))
        print(mode,{a:(old[a,4096,0,1],new[a,4096,0,1]) for a in ops['apps']})
    # Count the original repeated disk bytes overlapping this pool, even if
    # a sector crosses its boundary. Never credit the whole sector to a string.
    repeated = sum(max(0,min(p+512,start+len(source))-max(p,start))*(n//512-1)
                   for (_,_,p),n in launches.items())
    print('Baseline repeated launch bytes intersecting the original seed',repeated)


if extra:
    audit(*extra)
