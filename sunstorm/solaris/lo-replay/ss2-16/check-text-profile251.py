# SPDX-License-Identifier: MPL-2.0
"""Exercise the capture and link evidence checks without booting an SS2."""
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
layout = runpy.run_path(str(here.parent/'media251/desktop-runs251.py'))
p = layout['profile']
digest = p['digest']
package, linked, plugin = map(Path,sys.argv[1:])


def reject(fn, reason):
    try:
        fn()
    except ValueError as e:
        if reason not in str(e):
            raise
    else:
        raise AssertionError(reason)


with TemporaryDirectory() as temp:
    vm = Path(temp)
    base, blocks, proof = (vm/name for name in ('root.qcow2','map.tsv','provenance305.txt'))
    base.write_bytes(b'fixture')
    blocks.write_bytes(b'map')
    proof.write_text(''.join(f'{digest(item)}  {item}\n'
                             for item in (package/'SHA256SUMS',base,blocks)))
    def prepare():
        return p['prepare'](package,proof,base,plugin)
    record = prepare()
    args = p['arguments'](plugin,record)
    assert args.startswith(str(plugin)+',out=blocks52,phase=phase52,windows=visits327,low=')
    print(args)
    mode = vm/'test-mode.txt'
    plain = 'ram_MiB=64\nrole=ui-development\ndisk_bytes_per_second=4194304\n'
    mode.write_text(plain)
    curve = runpy.run_path(str(here/'pressure-curve251.py'))
    cost = curve['cost']
    cost['require_uninstrumented'](vm)
    stamp = vm/'text-profile251.json'
    stamp.write_text(json.dumps(record))
    reject(lambda:p['verify'](vm,linked),'profile mode')
    reject(lambda:curve['verify_run'](vm,64,[],base),'instrumented')
    stamp.unlink()
    mode.write_text(plain+'instrumentation=executed251\n')
    reject(lambda:cost['measure'](vm,blocks,curve_ram=64),'instrumented')
    stamp.write_text(json.dumps(record))
    assert p['verify'](vm,linked)==record
    record['image']['low'] += 4
    stamp.write_text(json.dumps(record))
    reject(lambda:p['verify'](vm,linked),'reference text')
    stamp.write_text(json.dumps(prepare()))
    mode.write_text('ram_MiB=16\nrole=qualification\ndisk_bytes_per_second=4194304\n')
    reject(lambda:p['verify'](vm,linked),'profile mode')
    for item in (base,blocks):
        original = item.read_bytes()
        item.write_bytes(b'changed')
        reject(prepare,'mismatch for '+item.name)
        item.write_bytes(original)
    proof.write_text(proof.read_text().replace(digest(package/'SHA256SUMS'),'0'*64))
    reject(prepare,'mismatch for SHA256SUMS')
    old, new, receipt = (vm/name for name in ('old','new','order.ld.json'))
    old.write_text('a b')
    new.write_text('b a')
    info = dict(prior=digest(old),selected=digest(new),grids=[4,8,'8+4'])
    receipt.write_text(json.dumps(info))
    check = layout['check_order']
    check(old,new,receipt)
    reject(lambda:check(new,old,receipt),'unmatched layout')
    info['selected'] = info['prior']
    receipt.write_text(json.dumps(info))
    reject(lambda:check(old,old,receipt),'unmatched layout')
    info['grids'].pop()
    receipt.write_text(json.dumps(info))
    reject(lambda:check(old,new,receipt),'different page grids')
    # A correctly hashed script can still change more than text order.
    order = vm/'order.ld'
    def bind(contents):
        order.write_text(contents)
        receipt.write_text(json.dumps(dict(prior=digest(old),selected=digest(order),
                                           grids=[4,8,'8+4'])))
    body = '.text : {\n  a(.text)\n  b(.text)\n}\n.data.rel.ro : {\n  d(.data)\n}\n'
    old.write_text(body)
    moved = body.replace('a(.text)\n  b(.text)', 'b(.text)\n  a(.text)')
    bind(moved)
    layout['check_selection'](old,order)
    for wrong in [moved.replace('a(.text)','b(.text)'), moved.replace('d(.data)','e(.data)'),
                  moved.replace('b(.text)','c(.text)')]:
        bind(wrong)
        reject(lambda:layout['check_selection'](old,order),'changed selector set or data order')
    before = vm/'prev/desktop/profile'
    before.mkdir(parents=True)
    (before/'order.ld').write_text(body)
    bind(moved)
    reject(lambda:layout['relink'](vm/'prev',before/'nested',vm,vm,order),'separate new link')
    reject(lambda:layout['relink'](vm/'prev',vm/'prev/nested',vm,vm,order),'separate new link')
    for mode in ('control','trial'):
        folder = vm/'prev/linked'/mode
        folder.mkdir(parents=True)
        (folder/'soffice.bin').write_text(mode)
    proof = vm/'links.json'
    links = layout['link_hashes'](vm/'prev')
    for wrong in (dict(links,trial='stale'),dict(links,control='stale'),{}):
        proof.write_text(json.dumps(dict(original=wrong,ordered=links)))
        reject(lambda:layout['replay'](vm/'prev',vm,vm,vm),'wrong placement input links')
    assert not (vm/'prev/ordered').exists()
    (before/'bad').symlink_to(old)
    reject(lambda:layout['relink'](vm/'prev',vm/'fresh',vm,vm,order),'indirect input')
    assert not (vm/'fresh').exists()
    print('Verified package and linked text, diagnostic mode and rejection cases')
