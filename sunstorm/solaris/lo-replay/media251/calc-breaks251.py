"""Generate a private Calc overlay. Rebuild consumers with the same headers."""
from pathlib import Path
import shutil
import sys


def edit(data, old, new):
    if data.count(old) != 1:
        raise ValueError(old)
    return data.replace(old, new)


def generate(sc, out):
    out.mkdir()
    src = sc/'source/core/data'
    inc = sc/'inc'
    table = (inc/'table.hxx').read_text()
    iterator = (inc/'dociter.hxx').read_text()
    page = (src/'table5.cxx').read_text()
    body = (src/'dociter.cxx').read_text()
    header = '#pragma once\n\n#include "calc-breaks251.hxx"'
    table = edit(table, '#pragma once', header)
    iterator = edit(iterator, '#pragma once', header)
    for axis, kind in [('Row', 'SCROW'), ('Col', 'SCCOL')]:
        name = 'ma'+axis+'PageBreaks'
        old = '::std::set<'+kind+'>'
        new = 'SstPageBreaks<'+kind+'>'
        table = edit(table, old+' '*22+name+';', new+' '+name+';')
        for op in ('sizeof', 'alignof'):
            table += f'\nstatic_assert({op}({new}) == {op}({old}));\n'
        page = edit(page, f'rBreaks = {name};', f'{name}.copyTo(rBreaks);')
    page = edit(page, '''std::set<SCROW>::iterator low = maRowPageBreaks.lower_bound(nStartRow);
    std::set<SCROW>::iterator high = maRowPageBreaks.upper_bound(nEndRow);
    maRowPageBreaks.erase(low, high);''', 'maRowPageBreaks.erase(nStartRow, nEndRow);')
    page = edit(page, 'std::set<SCROW> aRowBreaks = maRowPageBreaks;',
                'std::set<SCROW> aRowBreaks;\n    maRowPageBreaks.copyTo(aRowBreaks);')
    iterator = edit(iterator, 'ScRowBreakIterator(::std::set<SCROW>& rBreaks);',
                    'ScRowBreakIterator(const SstPageBreaks<SCROW>& rBreaks);')
    iterator = edit(iterator, '''::std::set<SCROW>& mrBreaks;
    ::std::set<SCROW>::const_iterator maItr;
    ::std::set<SCROW>::const_iterator maEnd;''', '''const SstPageBreaks<SCROW>& mrBreaks;
    std::size_t mnRun;
    SCROW mnCurrent;''')
    body = edit(body, '''ScRowBreakIterator::ScRowBreakIterator(std::set<SCROW>& rBreaks) :
    mrBreaks(rBreaks),
    maItr(rBreaks.begin()), maEnd(rBreaks.end())''',
                '''ScRowBreakIterator::ScRowBreakIterator(const SstPageBreaks<SCROW>& rBreaks) :
    mrBreaks(rBreaks), mnRun(0), mnCurrent(rBreaks.first())''')
    body = edit(body, '''maItr = mrBreaks.begin();
    return maItr == maEnd ? NOT_FOUND : *maItr;''', '''mnRun = 0;
    mnCurrent = mrBreaks.first();
    return mnCurrent;''')
    body = edit(body, '''++maItr;
    return maItr == maEnd ? NOT_FOUND : *maItr;''',
                '''mnCurrent = mrBreaks.next(mnRun, mnCurrent);
    return mnCurrent;''')
    for name, data in [('table.hxx', table), ('dociter.hxx', iterator),
                       ('dociter.cxx', body), ('table5.cxx', page)]:
        (out/name).write_text(data)
    shutil.copyfile(Path(__file__).with_name('calc-breaks251.hxx'), out/'calc-breaks251.hxx')


def apply(sc):
    # A fresh replay builds every consumer with the new headers.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as scratch:
        out = Path(scratch)/'overlay'
        generate(sc, out)
        for f in out.iterdir():
            folder = sc/('inc' if f.suffix == '.hxx' else 'source/core/data')
            if f.name == 'calc-breaks251.hxx' and (folder/f.name).exists():
                raise FileExistsError(folder/f.name)
        for f in out.iterdir():
            folder = sc/('inc' if f.suffix == '.hxx' else 'source/core/data')
            shutil.copyfile(f, folder/f.name)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--apply':
        apply(Path(sys.argv[2]))
    else:
        generate(*map(Path, sys.argv[1:]))
