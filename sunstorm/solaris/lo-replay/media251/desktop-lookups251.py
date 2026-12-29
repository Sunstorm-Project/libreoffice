# SPDX-License-Identifier: MPL-2.0
"""Finish the fixed SS2 desktop after all optional providers have been staged."""
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
services = runpy.run_path(str(here/'service-bindings251.py'))
audit = services['audit']
priority = runpy.run_path(str(here/'lookup-priority251.py'))
probes = runpy.run_path(str(here/'resident-probes251.py'))
addresses, stage, check, main = (audit[k] for k in ('ops', 'stage', 'check', 'main'))
manifest = addresses['audit']['manifest']
Executable = stage['Executable']


def storage(tree, sdk, exe):
    excluded = addresses['scope'](tree, sdk, include_refs=True)
    _, utilities = services['utilities'](tree, tree/'libreoffice/program', include_refs=True)
    excluded.update(utilities)
    targets = addresses['definitions'](exe, excluded, private_storage=True)
    placed, rows = addresses['place'](exe, targets)
    count, _, _ = audit['verify'](exe, placed, exe, excluded, private_storage=True)
    check(count == len(rows), 'wrong private storage count')
    return placed, excluded, rows


def requests(program, placed, runs):
    # Include the complete PLT even in clients with fixed calls. Preserve
    # every bucket used by an editor's remaining dynamic calls, including
    # unsuccessful searches, and retain the UNO factory ordering.
    clients = priority['clients'](program)
    names = {key for group in clients.values() for key, _, _ in group}
    names.update(placed.names[i] for i in placed.now | placed.plt)
    count = placed.word(placed.sec['.hash'][4])
    bucket = priority['ops']['bucket']
    # A shorter chain can still displace a hot symbol page in the
    # shared startup stream or during first-use provider relocation. Keep
    # those chains intact and prioritize remaining lazy client calls.
    protected = ['calls', 'optional', *(app+'-calls' for app in stage['apps'])]
    pinned = {bucket(key, count) for stream in protected for key in runs[stream]}
    return {key for key in names if bucket(key, count) not in pinned}


def prepare(tree, sdk):
    program = tree/'libreoffice/program'
    before = Executable((program/main).read_bytes())
    placed, _, rows = storage(tree, sdk, before)
    runs = probes['streams'](program, placed)
    demand = requests(program, placed, runs)
    final = priority['generate'](placed, demand)
    priority['verify'](placed, final, demand)
    check(final.b != placed.b, 'no desktop priority changes')
    old = probes['measure'](before, probes['streams'](program, before))
    new = probes['measure'](final, runs)
    for key in old:
        check(all(y <= x for x, y in zip(old[key], new[key], strict=True)),
              ('desktop lookup regression', key, old[key], new[key]))
    print('desktop private addresses', len(rows), 'changed chains',
          sum(a != b for a, b in zip(placed.chains(), final.chains(), strict=True)))
    return final.b
