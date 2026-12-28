# SPDX-License-Identifier: MPL-2.0
"""Compare both generated path resolvers with the upstream segment parser."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])/'configmgr/source'


def extract(text, marker):
    start = text.index(marker)
    return text[start:text.index('\n}', start)+2]


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ('access.hxx','access.cxx'):
        (root/name).write_bytes((src/name).read_bytes())
    runpy.run_path(str(here/'config-paths251.py'))['apply'](root)
    control = (root/'access.cxx').read_text()
    ops = runpy.run_path(str(here/'config-leaves251.py'))
    trial = ops['transform'](control)
    old, new = [extract(s, 'bool Access::resolve251(').replace('resolve251', name)
                for s, name in ((control,'before'),(trial,'after'))]
    segment = extract((src/'data.cxx').read_text(), 'sal_Int32 Data::parseSegment(')
    header, updated = ops['parser']((src/'data.hxx').read_text(),segment)
    helper = header[header.index('    static sal_Int32 scan251'):header.index('    static sal_Int32 parseSegment')]
    helper = helper.replace('sal_Int32 i = index;', '++scans; sal_Int32 i = index;')
    segment = segment.replace('    sal_Int32 i = index;', '    ++scans; ++parsed; sal_Int32 i = index;')
    updated = updated.replace('Data::parseSegment(', 'Data::trialSegment(').replace(
        '    sal_Int32 i = scanned', '    ++parsed; sal_Int32 i = scanned')
    new = new.replace('Data::parseSegment(', 'Data::trialSegment(')
    segment += '\n'+updated
    code = (here/'check-config-leaves251.cxx').read_text().replace('// SCAN',helper)
    for key, body in [('SEGMENT',segment),('CONTROL',old),('TRIAL',new)]:
        assert code.count('// '+key)==1
        code = code.replace('// '+key, body)
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',root/'compare'], input=code, text=True,check=True)
    subprocess.run([root/'compare'],check=True)
