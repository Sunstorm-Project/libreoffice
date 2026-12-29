# SPDX-License-Identifier: MPL-2.0
"""Compare stock probes with the existing full EditEngine list and iterator."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])
gen = runpy.run_path(str(here/'stock-corrections251.py'))
adapt = runpy.run_path(str(here/'input-demand251.py'))['autocorrect']
original = (src/'editeng/source/misc/svxacorr.cxx').read_text()
trial = gen['apply'](src,adapt(original))
header = (src/'include/editeng/svxacorr.hxx').read_text()
words = header[header.index('class EDITENG_DLLPUBLIC SvxAutocorrWord\n'):
               header.index('class EDITENG_DLLPUBLIC SvxAutoCorrectLanguageLists\n')]
words += trial[trial.index('static bool NonFieldWordDelim('):trial.index('\n}',trial.index('static bool IsWordDelim('))+2]
words += '\n'+trial[trial.index('// Keep the list sorted ...'):]
words = gen['once'](words,'auto page = new Page;', '''if (failPage && ++attempt == failPage) throw std::bad_alloc();
            ++requests251;
            auto page = new Page;''')
fixture = (here/'check-autocorrect251.cxx').read_text()
types = (here/'check-stock-corrections251.cxx').read_text()
support = types[types.index('using sal_Int8'):types.index('#include "generated.inc"')]
support = support.replace('using OUString = std::u16string_view;','').replace('operator OUString() const { return {buffer,N-1}; }','operator OUString() const { return OUString(buffer,N-1); }')
fixture = fixture[:fixture.index('static void imported()')].replace('#include "words.inc"',
    '''#include <cstring>
static unsigned failPage,attempt;
''' + support + gen['generate'](src) + '\n'+words)
with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    path = folder/'compare.cxx'
    path.write_text(fixture+(here/'check-stock-search251.inc').read_text())
    binary = folder/'compare'
    subprocess.run([os.environ.get('CXX','clang++'),'-std=c++20','-g','-O1',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    path,'-o',binary],check=True)
    subprocess.run([binary],check=True)
