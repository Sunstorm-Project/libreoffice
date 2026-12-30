# SPDX-License-Identifier: MPL-2.0
"""Check ordinary Calc activity and the separate first and repeat add-in workload."""
from pathlib import Path
import argparse
from collections import Counter
import runpy
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def check(path):
    with ZipFile(path) as document:
        if document.testzip():
            raise ValueError('damaged spreadsheet')
        root = ET.fromstring(document.read('content.xml'))
    rows = root.find('.//{*}table').findall('{*}table-row')
    expected = [
        ('DEC2HEX(255)', 'FF'), ('DEC2HEX(254)', 'FE'),
        ('ORG.OPENOFFICE.ROT13([.A3])', 'SS'), ('ORG.OPENOFFICE.ROT13([.A4])', 'SR'),
        ('OPT_PROB_HIT(1;1;0;1;1;0)', 1), ('OPT_PROB_HIT(1;1;0;1;0;0)', 0)]
    if len(rows) < 8:
        raise ValueError('missing formula rows')
    for i,(expression,result) in enumerate(expected,2):
        cell = rows[i].find('{*}table-cell')
        fields = {k.split('}')[-1]:v for k,v in cell.attrib.items()}
        formula = fields['formula'].upper()
        if expression.startswith('OPT_PROB_HIT'):
            # The Pricing provider has no standard OpenFormula token.
            expression = 'COM.SUN.STAR.SHEET.ADDIN.PRICINGFUNCTIONS.GETOPTPROBHIT'+expression.removeprefix("OPT_PROB_HIT")
        if formula != 'OF:='+expression:
            raise ValueError((i+1, formula, expression))
        if isinstance(result, str):
            value = ''.join(cell.find('{*}p').itertext())
            valid = fields['value-type'] == 'string' and value == result
        else:
            value = float(fields['value'])
            valid = fields['value-type'] == 'float' and value == result
        if not valid:
            raise ValueError((i+1, value, result))
        print(i+1, formula, value)


def check_display(results):
    """Match the six additional results in the two supported Calc layouts."""
    cells = runpy.run_path(str(Path(__file__).with_name('check-cells251.py')))
    saved, reopened = results/'calc-save.png', results/'calc-reopen.png'
    (sx, sy), (x, y) = cells['positions'](saved, reopened)
    before, after = map(cells['bitmap'], (saved, reopened))
    for row in range(2, 8):
        # A3:A8 include both left-aligned strings and right-aligned numbers.
        top = sy + row * 16
        expected = before.crop((sx - 58, top, sx + 22, top + 13))
        top = y + row * 16
        actual = after.crop((x - 58, top, x + 22, top + 13))
        if expected.histogram()[0] < 10 or expected.tobytes() != actual.tobytes():
            raise ValueError(('result pixels differ or empty', row + 1))
    print('matched all eight cell results')


providers = ['analysis', 'date', 'pricing']
libraries = ['lib'+p+'lo.so' for p in providers+['introspection','reflection']]


def costs(vm, blockmap, *, ordinary=False, pressure=False, split_binding=False):
    """Use the same marked CPU, RSS and UFS accounting for both runs."""
    here = Path(__file__).resolve().parent
    phase = runpy.run_path(str(here/'phase-cost251.py'))
    traffic = runpy.run_path(str(here/'suite-traffic251.py'))
    extra = [name+'-'+step for name in providers for step in ('hint','first','repeat')]
    # These are private instances of the readers. Keep their normal workload strict.
    if pressure and ordinary:
        raise ValueError('two different workloads')
    if ordinary or pressure:
        ram, role = 16, 'qualification'
    else:
        ram, role = 64, 'ui-development'
    if not ordinary:
        phase['edits']['calc'].extend(extra)
        traffic['stages']['edit'].extend(extra)
    settings = (vm/'test-mode.txt').read_text().splitlines()
    for key, value in [('ram_MiB', ram), ('role', role), ('disk_bytes_per_second', 4194304)]:
        if [s for s in settings if s.startswith(key+'=')] != [f'{key}={value}']:
            raise ValueError(('unexpected test profile', key))
    display = (vm/'results/calc-depth.txt').read_text().splitlines()
    for key, value in [('Memory size:', f'{ram} Megabytes'), ('depth of root window:', '8 planes')]:
        if [s.split(':',1)[1].strip() for s in display if s.strip().startswith(key)] != [value]:
            raise ValueError(('unexpected guest setting', key))
    samples = {}
    for mode in ('open','reopen'):
        phase['report'](vm, 'calc', mode, marked=True,
                        emit=lambda key,*fields:samples.__setitem__(key,fields))
    ranges = traffic['extents'](blockmap,False)
    names = {}
    for line in blockmap.read_text().splitlines():
        start,_,_,name = line.split('\t',3)
        names[int(start)] = name
    paths = [traffic['prefix']+'libreoffice/program/'+name for name in libraries]
    if set(paths)-set(names.values()):
        raise ValueError('missing providers in installation map')
    reads = {}
    spans = [(a,b,names[a]) for a,b,_ in ranges]
    groups = traffic['report'](vm, spans, ['calc'], False, emit=False,
                               on_checkpoint=reads.__setitem__)
    print('phase rss_KiB brk_KiB cpu_ms major read_B swap_B', *(Path(p).name for p in paths))
    for tag, (_,_,rss,brk,cpu,_,major,total,_) in samples.items():
        counts = reads[tag]
        if sum(counts.values()) != total:
            raise ValueError((tag,'inconsistent reads'))
        print(tag,rss,brk,cpu,major,total,counts['[swap]'],*(counts[p] for p in paths))

    if ordinary:
        # Include shutdown and the gap between processes. The open-start
        # marker is the baseline and may include unrelated CDE startup.
        totals = {Path(p).name:sum(group[p] for group in groups.values()) for p in paths}
        if any(totals.values()):
            raise ValueError(('unexpected ordinary Calc reads', totals))
        print('no provider, introspection or reflection reads during ordinary Calc workload')
        return

    check_requests(reads, paths, pressure=pressure, split_binding=split_binding)
    if pressure:
        prefix = traffic['prefix']+'libreoffice/program/'
        print('optional_B interval guest swap desktop calc monitored')
        for interval in ('hint','first','repeat','all'):
            subtotal = Counter()
            for tag in extra:
                if interval=='all' or tag.endswith('-'+interval):
                    subtotal.update(reads['calc-'+tag])
            print('optional_B', interval, sum(subtotal.values()), subtotal['[swap]'],
                  subtotal[prefix+'soffice.bin'], subtotal[prefix+'libsclo.so'],
                  sum(subtotal[p] for p in paths))
        clock = runpy.run_path(str(here/'frame_clock251.py'))
        for tag in extra:
            path = vm/'results'/('calc-'+tag+'.clock')
            # Hints can change between samples. Never treat a returning
            # frame as continuous, or either observation as input readiness.
            first = clock['bound'](path)
            sustained = clock['bound'](path,sustained=True)
            print('frame_s', tag,
                  first if first is not None else 'unresolved',
                  sustained if sustained is not None else 'unresolved')


def check_requests(reads, paths, *, pressure=False, split_binding=False):
    # For this cold, capped, traced run expect reads on demand. UFS reads
    # alone do not identify service creation or prove memory residency.
    for tag in ('calc-open', 'calc-first', 'calc-formula'):
        if any(reads[tag][p] for p in paths):
            raise ValueError(('unexpected early read', tag))
    # Only the first provider is cold. Previously used runtime pages
    # may be read again at any point on the 16 MiB machine.
    if split_binding:
        for path in paths[len(providers):]:
            if reads['calc-analysis-hint'][path]:
                raise ValueError(('early binding read', path))
            if not reads['calc-analysis-first'][path]:
                raise ValueError(('missing first binding read', path))
    for index, name in enumerate(providers):
        hint = 'calc-' + name + '-hint'
        if not reads[hint][paths[index]]:
            raise ValueError(('missing provider read', hint))
        for step in ('hint', 'first', 'repeat'):
            tag = 'calc-' + name + '-' + step
            if any(reads[tag][p] for p in paths[index+1:len(providers)]):
                raise ValueError(('unrequested provider read', tag))
        # A previously requested provider can fault back in at 16 MiB.
        # Count that traffic separately. Keep the original 64 MiB gate.
        reread = sum(reads['calc-' + name + '-repeat'][p] for p in paths)
        if pressure:
            print('repeat_provider_bytes',name,reread)
        elif reread:
            raise ValueError(('provider or reflection reread', name))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--pressure', action='store_true',
                      help='16 MiB optional workload including frame clocks and provider rereads')
    mode.add_argument('--ordinary', action='store_true',
                        help='check the standard 16 MiB run without add-in requests')
    parser.add_argument('--split-binding', action='store_true',
                        help='require cold introspection and reflection reads at execution only')
    parser.add_argument('vm', type=Path)
    parser.add_argument('ufs', type=Path)
    args = parser.parse_args()
    if args.split_binding and args.ordinary:
        parser.error('split binding requires the add-in exercise')
    results = args.vm/'results'
    if args.ordinary:
        here = Path(__file__).resolve().parent
        saved = runpy.run_path(str(here.parent/'media251/verify-saved.py'))
        saved['verify']((results/'calc.ods').read_bytes(), '.ods')
        cells = runpy.run_path(str(here/'check-cells251.py'))
        cells['verify'](results/'calc-save.png', results/'calc-reopen.png')
    else:
        check(results/'calc.ods')
        check_display(results)
    costs(args.vm, args.ufs, ordinary=args.ordinary, pressure=args.pressure,
          split_binding=args.split_binding)
