# SPDX-License-Identifier: MPL-2.0
"""Reproduce placement proofs after source changes without recomputing the order."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile


def recipes(kit):
    media = kit/'current/media251'
    def recipe(name):
        return runpy.run_path(str(media/(name+'251.py')))
    suite = recipe('suite-batch')
    suite['validate'](kit)
    return media,recipe,suite


def refresh(kit, out):
    media,_,suite = recipes(kit)
    if out.exists() or out.is_symlink() or out.is_relative_to(kit):
        raise ValueError('use a new placement directory outside the kit')
    # Link maps and profiles are large. Export only the checked receipts.
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        root = Path(temp)
        work = root/'work'
        work.mkdir()
        args = suite['commands'](kit,work,None,None,None,None)
        subprocess.run([sys.executable,'-IB',*args['desktop']],check=True)
        previous,sdk,services = map(Path,args['editors'][2:5])
        subprocess.run(['bash',media/'desktop-relink251.sh',previous,work/'desktop/profile',
                        sdk,services,work/'linked'],check=True)
        finish(kit,work,root,out)


def restrict(prior, selected, common):
    # Restrict each permutation cycle to the selectors present in both
    # links. Missing selectors retain their original position. Never
    # compact the whole list and shift unrelated hot sections.
    links = dict(zip(prior,selected,strict=True))
    if len(links)!=len(prior) or set(links)!=set(selected):
        raise ValueError('invalid selector permutation')
    order = []
    for key in prior:
        dest = key
        if key in common:
            dest = links[key]
            while dest not in common:
                dest = links[dest]
        order.append(dest)
    return order


def project(runs,work,source,folder):
    original = work/'desktop/profile/order.ld'
    runs['check_selection'](original,source)
    prior,selected = runs['selectors'](original,source)
    common = set(prior)
    for mode in ('control','trial'):
        common.intersection_update(runs['inventory'](work,mode)[1])
    order = restrict(prior,selected,common)
    if order==selected:
        return source
    folder.mkdir()
    target = folder/'order.ld'
    _,tail = runs['desktop']['place']['plan'](original)
    with target.open('x') as stream:
        print('.text : {',file=stream)
        for name in order:
            print('  '+name,file=stream)
        stream.write('}'+tail)
    receipt = json.loads(source.with_suffix('.ld.json').read_text())
    receipt['projected_from'] = receipt['selected']
    receipt['selected'] = runs['profile']['digest'](target)
    receipt['common'] = len(common)
    receipt['changed_slots'] = sum(x!=y for x,y in zip(order,selected,strict=True))
    with target.with_suffix('.ld.json').open('x') as stream:
        print(json.dumps(receipt,sort_keys=True),file=stream)
    runs['check_selection'](original,target)
    print('common selectors',len(common),'changed slots',receipt['changed_slots'],flush=True)
    return target


def finish(kit, work, root, out):
    media,recipe,suite = recipes(kit)
    runs = recipe('desktop-runs')
    pool = recipe('desktop-pool')
    selector = project(runs,work,kit/'placement/order.ld',root/'selectors')
    plan = json.loads((kit/'placement/pool.json').read_text())
    args = suite['commands'](kit,work,None,None,None,None)
    previous,sdk,services = map(Path,args['editors'][2:5])
    proof,trial = root/'proof',root/'trial'
    proof.mkdir()
    trial.mkdir()
    ordered = root/'ordered'
    runs['relink'](work,ordered,sdk,services,selector)
    recipe('feature-constructors')['verify_links'](previous,ordered)
    script = media/'desktop-pool251.sh'
    subprocess.run(['bash',script,ordered,sdk,proof,'proof'],check=True)
    seed = (ordered/'desktop/profile/pool.bin').read_bytes()
    if plan['seed']=='cc75add9c8ddb8a7e882257612f978a4b89fb2c04eb057cc647e1b646670a147':
        # The four same-length v32/v2 strings were revised in place.
        # Authenticate the previous permutation before regenerating links.
        if plan['selected']!='f8f75610330e34819ece0b7b7089d52e4134a1d5fcbaf812f19d15e0377377eb':
            raise ValueError('unreviewed prior string order')
        prior = seed.replace(b'form_v33',b'form_v32').replace(b'sst251_ui_v4',b'sst251_ui_v2')
        pool['rebuild'](prior,plan)
        plan['seed']='63e2bb31f8779290396a5513c6a0f8bcecc16186bf403725a5a75a1f0f032e83'
        plan['selected']='cfaeb64638ec1ddc54dbc3b275d78b5656561cbea4409f204a87331f49f67750'
    if plan['seed']=='63e2bb31f8779290396a5513c6a0f8bcecc16186bf403725a5a75a1f0f032e83':
        if plan['selected']!='cfaeb64638ec1ddc54dbc3b275d78b5656561cbea4409f204a87331f49f67750':
            raise ValueError('unreviewed v3 string order')
        pool['rebuild'](seed.replace(b'sst251_ui_v4',b'sst251_ui_v3'),plan)
        plan['seed']=recipe('command-pool')['current']
        plan['selected']='f77b583a16bac437ccc23945a2e78addbe9574b1a8eefc6bb2d90975f97987f7'
    selected = pool['rebuild'](seed,plan)
    (proof/'pool.bin').write_bytes(seed)
    (proof/'selected.bin').write_bytes(selected)
    (trial/'pool.bin').write_bytes(selected)
    subprocess.run(['bash',script,ordered,sdk,trial],check=True)
    layout = recipe('class-map')['rows']
    abi = recipe('editor-batch')['check_desktop_abi']
    for mode in ('control','trial'):
        candidate = trial/mode/'soffice.bin'
        shutil.copyfile(candidate,proof/(mode+'.bin'))
        abi(previous/'linked'/mode/'soffice.bin',candidate)
        if layout(trial/mode)[1]!=layout(ordered/'linked'/mode)[1]:
            raise ValueError('class ownership changed during placement')
    target = root/'placement'
    runs['placement'](work,ordered,selector,target)
    pool['seal'](ordered/'linked',proof,target/'pool.json')
    final = json.loads((target/'pool.json').read_text())
    if any(plan[k]!=final[k] for k in ('order','seed','selected')):
        raise ValueError('string pool permutation changed')
    suite['validate'](kit)
    target.rename(out)
    print('verified pooled links',final['after'])


if __name__=='__main__':
    refresh(*(Path(arg).absolute() for arg in sys.argv[1:]))
