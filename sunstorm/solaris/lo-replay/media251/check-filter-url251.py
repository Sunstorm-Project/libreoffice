# SPDX-License-Identifier: MPL-2.0
"""Compare live URL discovery to an independent full-descriptor index."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
cache, out = map(Path, sys.argv[1:])
source = (cache/'filtercache.cxx').read_text()
fixture = runpy.run_path(str(here/'check-filter-sharing251.py'))['fixture'](cache)
head, setup = fixture.split('int main()\n{')
parts = []
for method in ('hasType251', 'registerURL251', 'loadTypeNames251', 'loadURL251', 'ensureType251'):
    start = source.index(('bool' if method == 'hasType251' else 'void')+' FilterCache::'+method+'(')
    parts.append(source[start:source.index('\n}', start)+2].replace('FilterCache::', ''))
body = (here/'check-filter-url251.inc').read_text()
out.write_text(head + body.replace('// EXTENSION251', (here/'filter-extensions251.inc').read_text())
               .replace('// METHODS251', '\n'.join(parts)).replace('// SETUP251', setup))
