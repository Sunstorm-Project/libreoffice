# SPDX-License-Identifier: MPL-2.0
"""Verify saved results after first and repeated requests to all three Calc add-ins."""
from pathlib import Path
import sys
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
    x, y = cells['verify'](saved, reopened)
    before, after = map(cells['bitmap'], (saved, reopened))
    for row in range(2, 8):
        # A3:A8 include both left-aligned strings and right-aligned numbers.
        top = 174 + row * 16
        expected = before.crop((42, top, 122, top + 13))
        top = y + row * 16
        actual = after.crop((x - 58, top, x + 22, top + 13))
        if expected.histogram()[0] < 10 or expected.tobytes() != actual.tobytes():
            raise ValueError(('result pixels differ or empty', row + 1))
    print('matched all eight cell results')


def costs(vm, blockmap):
    """Use the same marked CPU, RSS and UFS accounting for the extended run."""
    here = Path(__file__).resolve().parent
    phase = runpy.run_path(str(here/'phase-cost251.py'))
    traffic = runpy.run_path(str(here/'suite-traffic251.py'))
    providers = ['analysis', 'date', 'pricing']
    extra = [name+'-'+step for name in providers for step in ('hint','first','repeat')]
    # These are private instances of the readers. Keep their normal workload strict.
    phase['edits']['calc'].extend(extra)
    traffic['stages']['edit'].extend(extra)
    settings = (vm/'test-mode.txt').read_text().splitlines()
    for field in ('ram_MiB=64', 'role=ui-development', 'disk_bytes_per_second=4194304'):
        if field not in settings:
            raise ValueError(field)
    samples = {}
    for mode in ('open','reopen'):
        phase['report'](vm, 'calc', mode, marked=True,
                        emit=lambda key,*fields:samples.__setitem__(key,fields))
    ranges = traffic['extents'](blockmap,False)
    names = {}
    for line in blockmap.read_text().splitlines():
        start,_,_,name = line.split('\t',3)
        names[int(start)] = name
    paths = [traffic['prefix']+'libreoffice/program/lib'+p+'lo.so'
             for p in providers+['introspection','reflection']]
    if set(paths)-set(names.values()):
        raise ValueError('missing providers in installation map')
    reads = {}
    traffic['report'](vm, [(a,b,names[a]) for a,b,_ in ranges], ['calc'], False,
                      emit=False, on_checkpoint=lambda k,c:reads.update({k:c}))
    print('phase rss_KiB brk_KiB cpu_ms major read_B swap_B', *(Path(p).name for p in paths))
    for tag, (_,_,rss,brk,cpu,_,major,total,_) in samples.items():
        counts = reads[tag]
        if sum(counts.values()) != total:
            raise ValueError((tag,'inconsistent reads'))
        print(tag,rss,brk,cpu,major,total,counts['[swap]'],*(counts[p] for p in paths))


    # For this cold, capped, traced run expect reads on demand. UFS reads
    # alone do not identify service creation or prove memory residency.
    for tag in ('calc-open', 'calc-first', 'calc-formula'):
        if any(reads[tag][p] for p in paths):
            raise ValueError(('unexpected early read', tag))
    for index, name in enumerate(providers):
        hint = 'calc-' + name + '-hint'
        if not reads[hint][paths[index]]:
            raise ValueError(('missing provider read', hint))
        for step in ('hint', 'first', 'repeat'):
            tag = 'calc-' + name + '-' + step
            if any(reads[tag][p] for p in paths[index+1:len(providers)]):
                raise ValueError(('unrequested provider read', tag))
        if any(reads['calc-' + name + '-repeat'][p] for p in paths):
            raise ValueError(('provider or reflection reread', name))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: check-addins251.py vm ufs-map')
    vm, ufs = map(Path,sys.argv[1:])
    check(vm/'results/calc.ods')
    check_display(vm/'results')
    costs(vm,ufs)
