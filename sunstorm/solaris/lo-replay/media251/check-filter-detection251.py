# SPDX-License-Identifier: MPL-2.0
"""Compare complete candidate lists on the same registry before and after batching."""
from pathlib import Path
import os
import runpy
import statistics
import subprocess
import sys


def render(tree, out):
    fixture = runpy.run_path(str(Path(__file__).with_name('check-filter-sharing251.py')))['fixture'](tree)
    head, setup = fixture.split('int main()\n{')
    tc = (tree/'typedetection.cxx').read_text()
    fc = (tree/'filtercache.cxx').read_text()
    current = 'FilterCache::collectTypes251(' in fc
    if current != (out.stem == 'shared'):
        raise ValueError('expected old and new source trees in order')
    priority = tc[tc.index('int getFlatTypeRank('):tc.index('#if DEBUG_TYPE_DETECTION', tc.index('int getFlatTypeRank('))]
    priority = priority.replace(
        '    // List formats', '    ++ranksCalled;\n    // List formats')
    sort = tc[tc.index('        // Properly prioritize'):tc.index('        OUString sLastChance;')]
    detect = tc[tc.index('bool TypeDetection::impl_getPreselectionForType('):tc.index('static bool isBrokenZIP(')]
    methods = ['getItemNames', 'getMatchingItemsByProps', 'getItem', 'impl_getItem', 'itemValue251']
    if current:
        methods += ['impl_lookup251', 'collectTypes251', 'typePatterns251']
    code = ''
    for name in methods:
        pos = fc.index('FilterCache::'+name+'(')
        code += fc[fc.rindex('\n', 0, pos):fc.index('\n}', pos)+2].replace('FilterCache::','')+'\n'
    code = code.replace('lEProps) const', 'lEProps = {}) const')
    test = Path(__file__).with_suffix('.cxx').read_text()
    if 'static void prioritize251(' in tc:
        helpers = tc[tc.index('static void prioritize251('):tc.index('OUString SAL_CALL TypeDetection::queryTypeByDescriptor(')]
        # Exercise the captured cancellation checks with the fixture's switch.
        tc = tc.replace('m_xTerminateListener->cancelled251()', 'm_bCancel')
        start = tc.index('    for (size_t index = 0; !m_bCancel; ++index)')
        loop = tc[start:tc.index('        OUString sFlatType = flatTypeInfo.sType;', start)]
        test = '#define SST251_URL_STAGE 1\n'+test.replace('// LOOP251', loop)
        detect = helpers + detect
    for label, body in [('PROVIDER', head), ('CACHE', code), ('RANK', priority),
                        ('DETECTION', detect.replace('TypeDetection::','')),
                        ('SORT', sort), ('SETUP', setup)]:
        test = test.replace('// '+label+'251', body)
    out.write_text(test)


def compare():
    samples = {}
    golden = None
    for iteration in range(6):
        for name in (('original','shared') if iteration % 2 == 0 else ('shared','original')):
            result = subprocess.run(['./test-'+name], capture_output=True,
                                    env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
            if result.returncode:
                sys.stderr.buffer.write(result.stderr)
                result.check_returncode()
            if golden is None:
                golden = result.stdout
            if not golden or result.stdout != golden:
                raise ValueError('candidate order or flags differ')
            for line in result.stderr.decode().splitlines():
                if line.startswith('query '):
                    _, case, calls, ranks, allocations, ms = line.split()
                    samples.setdefault((name, case), []).append((int(calls), int(ranks), int(allocations), float(ms)))
    for case in ('writer', 'calc', 'draw', 'custom', 'absent', 'restored', 'stream'):
        for name in ('original', 'shared'):
            rows = samples[name, case]
            if len(rows) != 6:
                raise ValueError(case)
            print(case, name, *[statistics.median(col) for col in zip(*rows)])
        for old, new in zip(samples['original', case], samples['shared', case]):
            if not (0 < new[0] < old[0] and 0 < new[1] < old[1] and new[2] < old[2]):
                raise ValueError((case, old, new))
    print('Matched', len(golden.splitlines()), 'candidate records including priority and flags')


if sys.argv[1:] == ['--compare']:
    compare()
else:
    render(*map(Path, sys.argv[1:]))
