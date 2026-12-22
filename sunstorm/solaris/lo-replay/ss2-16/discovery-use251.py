# SPDX-License-Identifier: MPL-2.0
"""Check lifetime discovery counters and sampling gaps in marked SS2 runs."""
import argparse
from collections import Counter
from pathlib import Path
import re
import runpy
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
cost = runpy.run_path(str(here/'compare-cost251.py'))
decode = runpy.run_path(str(here.parent/'media251/verify-saved.py'))['decode']
prefix = cost['traffic']['prefix']+'libreoffice/'
summary = re.compile(rb'discovery251 filters=(\d+) types=(\d+) reuse=(\d+) expanded=(\d+) direct=(\d+)')
indexed = re.compile(rb'discovery251 indexed=(\d+)')


def catalog(tree):
    files = set()
    counts = Counter()
    oor = '{http://openoffice.org/2001/registry}'
    for path in (tree/'libreoffice/share/registry').rglob('*.xcd'):
        for component in ET.parse(path).getroot():
            for row in component.findall('node/node[@sst-fields251]'):
                files.add(cost['traffic']['prefix']+str(path.relative_to(tree)))
                counts[component.attrib[oor+'name'] if row.get(oor+'op') == 'replace' else 'overlay'] += 1
    if counts != Counter(Filter=243, Types=185, overlay=238) or len(files) != 10:
        raise ValueError(('unexpected installed field inventory', counts))
    return files, counts


def events(log, inventory):
    lines = [line for line in log.splitlines() if line.startswith(b'discovery251')]
    row = summary.fullmatch(lines[0]) if lines else None
    extra = indexed.fullmatch(lines[1]) if len(lines) == 2 else None
    if not row or (len(lines) != 1 and not extra):
        raise ValueError(('missing or malformed discovery summary', lines))
    filters, types, reuse, expanded, direct = map(int, row.groups())
    fast = int(extra[1]) if extra else 0
    n = filters + types
    if (filters > inventory['Filter'] or types > inventory['Types']
            or n+direct > inventory['Filter']+inventory['Types']
            or expanded > n or fast > n or (reuse and not n) or n+direct == 0):
        raise ValueError(('inconsistent discovery counts', lines))
    return filters, types, fast, reuse, expanded, direct, n-expanded


def system(log, app, mode):
    # vmstat starts before soffice and stops after exit. The first row is
    # since boot. A delayed sampler may miss or stretch five-second periods.
    sample = 'again' if mode == 'reopen' or app == 'draw' else 'test'
    blocks = re.findall(rb'(?ms)^begin [0-7]+ ([^\r\n]+\.vmstat)\r?\n(.*?)^end\r?$', log)
    if len(blocks) != 1 or blocks[0][0] != f'{app}-{sample}.vmstat'.encode():
        raise ValueError(('vmstat transfer', app, mode))
    lines = blocks[0][1].splitlines()
    if not lines or lines[-1] not in (b' ', b'\x60'):
        raise ValueError('unfinished vmstat block')
    rows = []
    for line in b''.join(decode(line) for line in lines).splitlines():
        fields = line.split()
        if not fields or fields[0] in (b'procs', b'r'):
            continue
        if len(fields) != 22:
            raise ValueError(('vmstat columns', line))
        row = list(map(int, fields))
        if min(row[-3:]) < 0 or max(row[-3:]) > 100 or not 99 <= sum(row[-3:]) <= 101:
            raise ValueError(('vmstat CPU', line))
        rows.append(row)
    if len(rows) < 2:
        raise ValueError('no vmstat intervals')
    return rows[1:]


def sample(vm, app, mode, log):
    path = vm/cost['suite']['apps'][app][0]/(app+'-'+mode+'.txt')
    rows = cost['cost']['counts'](path.read_text())
    intervals = system(log, app, mode)
    phases = []
    cost['cost']['report'](vm, app, mode, marked=True,
                           emit=lambda label, begin, end, *_: phases.append((label, begin, end)))
    jumps = []
    for i, (a, b) in enumerate(zip(rows, rows[1:]), 2):
        phase, = [key for key, lo, hi in phases if lo <= i <= hi]
        jumps.append((b[4]-a[4], phase, i, b[0]-a[0], b[5]-a[5], b[7]-a[7]))
    if not jumps:
        raise ValueError('no process samples')
    user, tag, at, dt, kernel, faults = max(jumps)
    longest = max(jump[3] for jump in jumps)
    print('accounting', app+'-'+mode, 'process_user_ms', rows[-1][4],
          'process_system_ms', rows[-1][5], 'elapsed_guest_s', rows[-1][0]-rows[0][0],
          'max_sample_gap_s', longest, 'vmstat_intervals', len(intervals),
          'nominal_guest_user_ms', sum(x[-3] for x in intervals)*50,
          'peak_guest_user_pct', max(x[-3] for x in intervals))
    print('largest_user_increment', tag, 'sample', at, 'elapsed_guest_s', dt,
          'user_ms', user, 'system_ms', kernel, 'major', faults)


def report(tree, vm, ufs, *, curve_ram=16):
    files, inventory = catalog(tree)
    run = cost['measure'](vm, ufs, curve_ram=curve_ram)
    print('launch filters types indexed repeat expanded direct projected_minus_expanded')
    for app in cost['apps']:
        for mode in ('open', 'reopen'):
            tag = app+'-'+mode
            log = (vm/cost['suite']['apps'][app][0]/(tag+'.log')).read_bytes()
            print(tag, *events(log, inventory))
            sample(vm, app, mode, log)
    print('phase registry_files_B configmgr_B filterconfig_B type_databases_B')
    for phase, (reads, *_) in cost['breakdown'](run).items():
        print(phase, sum(reads[k] for k in files), reads[prefix+'program/libconfigmgrlo.so'],
              reads[prefix+'program/libfilterconfiglo.so'],
              reads[prefix+'program/types.rdb']+reads[prefix+'program/types/offapi.rdb'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tree', 'vm', 'ufs'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--curve-ram', type=int, choices=(16, 32, 48, 64), default=16)
    args = parser.parse_args()
    report(args.tree, args.vm, args.ufs, curve_ram=args.curve_ram)
