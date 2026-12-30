# SPDX-License-Identifier: MPL-2.0
"""Compare both generated mapper bodies and scanner lifetimes on the host."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('number-formats251.py')))
src = Path(sys.argv[1])
header = (src/'i18npool/inc/numberformatcode.hxx').read_text()
mapper = (src/(api['mapper']+'.cxx')).read_text()
scanner = (src/api['scanner']).read_text()


def section(text,start,end):
    first = text.index(start)
    return text[first:text.index(end,first)]


def variant(name,h,m,s):
    fields = section(h,'    typedef std::pair','    const css::uno::Sequence')
    methods = section(m,'css::i18n::NumberFormatCode SAL_CALL','OUString SAL_CALL')
    ctor = section(s,'    xNFC = css::','    bConvertMode') if '    xNFC = css::' in s else ''
    lookup = section(s,'    i18n::NumberFormatCode aFormat =','    sNameStandardFormat =')
    init = section(s,'void ImpSvNumberformatScan::InitKeywords()', '/** Extract')
    return 'namespace '+name+''' {
struct NumberFormatCodeMapper {
    std::mutex maMutex;
    struct Reference { Data* ptr; bool is() const { return ptr!=nullptr; } Data* operator->() const { return ptr; } } m_xLocaleData;
''' + fields + section(h,'    const css::uno::Sequence','\n};') + '''
    explicit NumberFormatCodeMapper(Data& data):m_xLocaleData(&data) {}
    i18n::NumberFormatCode getDefault(short,short,const int&);
    i18n::NumberFormatCode getFormatCode(short,const int&);
    uno::Sequence<i18n::NumberFormatCode> getAllFormatCode(short,const int&);
    uno::Sequence<i18n::NumberFormatCode> getAllFormatCodes(const int&);
};
''' + methods + '''
struct ImpSvNumberformatScan {
    Context& mrCurrentLanguageData;
    mutable bool bKeywordsNeedInit=true;
    std::shared_ptr<i18n::NumberFormatMapper> xNFC;
    explicit ImpSvNumberformatScan(Context& rCurrentLanguageData)
        :mrCurrentLanguageData(rCurrentLanguageData) {
''' + ctor + '''
    }
    void SetDependentKeywords() {
        auto& aLoadedLocale = mrCurrentLanguageData;
        const short NF_NUMBER_STANDARD = 0;
''' + lookup + '''
        assert(aFormat.Index==aLoadedLocale.getLocale());
    }
    void InitKeywords() const;
};
''' + init + '\n}\n'


code = Path(__file__).with_suffix('.cxx').read_text()
code = code.replace('// MAPPERS',variant('before',header,mapper,scanner)
                    +variant('after',api['header'](header),api['formats'](mapper),api['scan'](scanner)))
with tempfile.TemporaryDirectory() as root:
    exe = Path(root)/'formats'
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
