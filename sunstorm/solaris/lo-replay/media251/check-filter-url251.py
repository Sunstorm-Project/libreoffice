# SPDX-License-Identifier: MPL-2.0
"""Compare live URL discovery to an independent full-descriptor index."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
cache, out = map(Path, sys.argv[1:])
source = (cache/'filtercache.cxx').read_text()
detect = (cache/'typedetection.cxx').read_text()
start = detect.index('TypeDetection::queryTypeByURL(')
query = detect[start:detect.index('\n}', start)]
if (query.count('loadURL251(aURL.Main)') != 1 or detect.count('loadURL251(aURL.Main)') != 2
        or query.count('detectFlatForURL(') != 1 or 'E_CONTAINS_TYPES' in query):
    raise ValueError('URL misses must not load optional type fields or repeat detection')
fixture = runpy.run_path(str(here/'check-filter-sharing251.py'))['fixture'](cache)
head, setup = fixture.split('int main()\n{')
parts = []
for method in ('hasType251', 'matchTypeField251', 'registerURL251', 'loadTypeNames251', 'loadURL251', 'ensureType251'):
    start = source.index(('bool' if method in ('hasType251', 'matchTypeField251') else 'void')+' FilterCache::'+method+'(')
    parts.append(source[start:source.index('\n}', start)+2].replace('FilterCache::', ''))
start = source.index('    css::uno::Sequence<OUString> loaderTypes251;')
end = source.index('    OUString sLogOut', start)
loader = source[start:end]
if loader.count('rDefaultLoader[PROPNAME_TYPES]') != 1:
    raise ValueError('review synthetic loader assignment')
parts.append('void assignLoader(const OUString& sDefaultFrameLoader)\n{\n' + loader + '}')
body = (here/'check-filter-url251.inc').read_text()
out.write_text(head + body.replace('// EXTENSION251', (here/'filter-extensions251.inc').read_text())
               .replace('// METHODS251', '\n'.join(parts)).replace('// SETUP251', setup))
