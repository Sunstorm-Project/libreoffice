# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated locale discovery paths with counting services."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'locale-discovery251.py'))


def section(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    api['apply'](Path(sys.argv[1]), work, False)
    sysloc, wrapper, numbers = [(work/api[k]).read_text() for k in ('system','wrapper','numbers')]
    assert wrapper.count('xLD->getDateAcceptancePatterns(') == 1
    assert 'theInstalledLocales' not in numbers
    pieces = [
        section(wrapper,'namespace\n{\nconst Sequence<lang::Locale>& installedLocales251',
                '// static\nconst std::vector< LanguageType >&'),
        section(wrapper,'void LocaleDataWrapper::loadDateAcceptancePatterns(', '/* vim:'),
        section(numbers,'bool SvNumberFormatter::IsLocaleInstalled(', '// static'),
        section(sysloc,'class SvtSysLocale_Impl :', 'std::vector<OUString> SvtSysLocale_Impl::'),
    ]
    fixture = Path(__file__).with_suffix('.cxx').read_text()
    source = work/'fixture.cxx'
    source.write_text(fixture.replace('// GENERATED', '\n'.join(pieces)))
    subprocess.run(['c++','-std=c++17','-pthread','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all',str(source),'-o',str(work/'check')],check=True)
    subprocess.run([str(work/'check')],check=True,timeout=30)
    print('Locale enumeration, failure retry, concurrent first use, overrides and refresh passed')
