# SPDX-License-Identifier: MPL-2.0
"""Exercise generated listener lifetimes and cache operations with counted host doubles."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])
ops = runpy.run_path(str(here/'dictionary-demand251.py'))
drawing = runpy.run_path(str(here/'desktop-drawing251.py'))
cache = (src/'linguistic/source/iprcache.cxx').read_text()


def part(text, first, last):
    start = text.index(first)
    return text[start:text.index(last,start)]


def fixture(root, control):
    ops['apply'](src, root, control)
    h = (root/ops['header']).read_text()
    s = (root/'changed'/ops['unit']).read_text()
    original = (src/ops['unit']).read_text()
    # File search, profile data, dictionary activation and persistence
    # must keep the upstream implementation.
    for first,last in [('    // look for dictionaries','    const uno::Sequence< OUString > aActiveDics' if control else '    for (const OUString& rActiveDic'),
                       ('    for (const OUString& rActiveDic','    mxDicEvtLstnrHelper->EndCollectEvents();'),
                       ('void DicList::SaveDics()', 'OUString SAL_CALL DicList::getImplementationName'),
                       ('    DicList::dispose()', 'void SAL_CALL DicList::initialize')]:
        reference = original.replace('    const uno::Sequence< OUString > aActiveDics( aOpt.GetActiveDics() );\n','') if not control else original
        assert part(s,first,last)==part(reference,first,last)
    template = (here/'check-dictionary-demand251.cxx').read_text()
    for key,value in {
        'OPTIONS':'LinguOptions aOpt;' if 'LinguOptions    aOpt;' in h else '',
        'ACCESS':part(h,'    DictionaryVec_t &   GetOrCreateDicList()', '    void                SearchForDictionaries'),
        'LIFETIME':part(s,'DicList::DicList()', 'void DicList::SearchForDictionaries'),
        'LISTEN':part(s,'sal_Bool SAL_CALL DicList::addDictionaryListEventListener(', 'sal_Bool SAL_CALL DicList::removeDictionaryListEventListener('),
        'START':part(s,'void SAL_CALL DicList::initialize(', '    // look for dictionaries'),
        'CACHE':part(cache if control else drawing['spelling'](cache),'void SpellCache::Flush()', '}   // namespace linguistic')
    }.items():
        assert template.count('@'+key+'@')==1
        template = template.replace('@'+key+'@',value)
    exe = root/'test'
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all',f'-DCONTROL={int(control)}','-x','c++','-','-o',exe],
                   input=template,text=True,check=True)
    subprocess.run([exe],check=True)


with tempfile.TemporaryDirectory() as tmp:
    for control in (True,False):
        fixture(Path(tmp)/str(control),control)
