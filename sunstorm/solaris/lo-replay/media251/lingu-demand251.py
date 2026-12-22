"""Build-only overlay for per-service language provider discovery."""
from pathlib import Path
import os
import sys
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path, nargs='?')
parser.add_argument('--sources', type=Path, help='write all three sources from this tree')
args = parser.parse_args()
if args.sources and not args.output:
    parser.error('--sources requires an output directory')
root = args.sources or Path('/src')
src = root/'linguistic/source'
provider = root/'lingucomponent/source/spellcheck/languagetool'
impl=(provider/'languagetoolimp.cxx').read_text()
registration=(provider/'LanguageTool.component').read_text()
name='org.openoffice.lingu.LanguageToolGrammarChecker'
body=impl.split('LanguageToolGrammarChecker::getLocales()',1)[1].split('\n}',1)[0]
if (body.split('    SvtLinguConfig',1)[0].split() != '''
    {
        osl::MutexGuard aGuard(linguistic::GetLinguMutex());
        if (m_aSuppLocales.hasElements())
            return m_aSuppLocales;
        if (!LanguageToolCfg::IsEnabled::get())
            return m_aSuppLocales;
    '''.split()
        or 'using LanguageToolCfg = officecfg::Office::Linguistic::GrammarChecking::LanguageTool;' not in impl
        or f'<implementation name="{name}"' not in registration
        or f'return u"{name}"_ustr;' not in impl):
    raise ValueError('review LanguageTool factory and disabled locale behavior')
if args.output is None:
    os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
    import desktop251 as d
    dst=d.m/'lingu-demand'
else:
    dst=args.output
dst.mkdir(exist_ok=True)
header=(src/'lngsvcmgr.hxx').read_text()
assert header.count('void UpdateAll();')==1
(dst/'lngsvcmgr.hxx').write_text(header.replace('void UpdateAll();','''// Bit order matches the upstream service tables in UpdateAll.
    unsigned active251 = 0;
    void Ensure251(const OUString&);
    void UpdateAll(unsigned mask, bool initial = false);'''))
code=(src/'lngsvcmgr.cxx').read_text()
assert code.count('    UpdateAll();')==2
code=code.replace('    UpdateAll();','''    // Writer checks HasGrammarChecker before requesting the iterator.
    active251 = std::getenv("SST251_LINGU_DEMAND") ? 2u : 15u;
    UpdateAll(active251, active251 == 2u);''',1).replace('    UpdateAll();','    UpdateAll(active251);')
marker='void LngSvcMgr::UpdateAll()'
assert code.count(marker)==1
code=code.replace(marker,'''void LngSvcMgr::Ensure251(const OUString& service)
{
    unsigned bit = service == SN_SPELLCHECKER ? 1u : service == SN_HYPHENATOR ? 4u :
                   service == SN_THESAURUS ? 8u : 0u;
    if (bDisposing || !bit || (active251 & bit))
        return;
    // The upstream merge calls back into the query methods synchronously.
    active251 |= bit;
    try { UpdateAll(bit); }
    catch (...) { active251 &= ~bit; throw; }
}

// UNO exposes the registered name on its factory wrapper before the
// implementation is loaded. Do not cache the result across settings changes.
static bool disabledProofreader251()
{
    auto context = comphelper::getProcessComponentContext();
    uno::Reference<container::XContentEnumerationAccess> access(
        context->getServiceManager(), uno::UNO_QUERY);
    if (!access.is())
        return false;
    auto items = access->createContentEnumeration(SN_GRAMMARCHECKER);
    if (!items.is() || !items->hasMoreElements())
        return false;
    auto item = items->nextElement();
    if (items->hasMoreElements())
        return false;
    uno::Reference<lang::XServiceInfo> info(item, uno::UNO_QUERY);
    return info.is()
        && info->getImplementationName() == u"org.openoffice.lingu.LanguageToolGrammarChecker"_ustr
        && !officecfg::Office::Linguistic::GrammarChecking::LanguageTool::IsEnabled::get();
}

void LngSvcMgr::UpdateAll(unsigned mask, bool initial)''')
locales='        const Sequence< Locale > aAvailLocales( getAvailableLocales(aService) );'
if code.count(locales) != 1:
    raise ValueError('review provider discovery loop')
code=code.replace(locales,'''        // A fresh disabled LanguageTool returns no locales. Preserve
        // updates, explicit queries, configured services and the write loop.
        if (initial && aService == SN_GRAMMARCHECKER && !aNodeNames.hasElements()
            && disabledProofreader251())
            continue;
'''+locales)
loop='    for (int k = 0;  k < nNumServices;  ++k)\n    {'
assert code.count(loop)==2
code=code.replace(loop,loop+'\n        if (!(mask & (1u << k))) continue;')
code=code.replace('        OUString const & aService = apServices[k];','''        OUString const & aService = apServices[k];
        if (std::getenv("SST251_LINGU_TRACE"))
            std::fprintf(stderr, "lingu251 discover %d\\n", k);''')
# A notification can arrive before first use, including during discovery.
# Let the first getter initialize all configured locales in that case.
entries='    const uno::Sequence< OUString > aThesaurusListEntries( GetNodeNames( aThesaurusList ) );'
notify='            if (lcl_SeqHasString( aThesaurusListEntries, aKeyText ))'
assert code.count(entries)==code.count(notify)==1
code=code.replace(entries,'').replace(notify,'''            if (!mxThesDsp.is())
                continue;
            if (lcl_SeqHasString( GetNodeNames( aThesaurusList ), aKeyText ))''')
for method,service in [('getSpellChecker','SN_SPELLCHECKER'),('getHyphenator','SN_HYPHENATOR'),
        ('getThesaurus','SN_THESAURUS'),
        *[(name,'rServiceName') for name in ('getAvailableLocales','getAvailableServices','getConfiguredServices','setConfiguredServices')]]:
    at=code.index('LngSvcMgr::'+method+'(')
    guard='osl::MutexGuard aGuard( GetLinguMutex() );'
    end=code.index(guard,at)+len(guard)
    assert end-at<500
    code=code[:end]+f'''
    if (std::getenv("SST251_LINGU_TRACE") && !bDisposing &&
        (({service} == SN_SPELLCHECKER && !(active251 & 1)) ||
         ({service} == SN_HYPHENATOR && !(active251 & 4)) ||
         ({service} == SN_THESAURUS && !(active251 & 8))))
        std::fprintf(stderr, "lingu251 first {method}\\n");
    Ensure251({service});'''+code[end:]
(dst/'lngsvcmgr.cxx').write_text('#include <cstdio>\n#include <cstdlib>\n#include <officecfg/Office/Linguistic.hxx>\n'+code)
if args.output is None or args.sources:
    for name in ('spelldsp','hyphdsp'):
        (dst/(name+'.cxx')).write_bytes((src/(name+'.cxx')).read_bytes())
if args.output:
    sys.exit(0)
objects=d.liblists['liblnglo.so'].read_text()
for name in ('lngsvcmgr','spelldsp','hyphdsp'):
    old='/tmp/check/workdir/CxxObject/linguistic/source/'+name+'.o'
    assert objects.count(old)==1
    objects=objects.replace(old,str(dst/(name+'.o')))
(dst/'objects.list').write_text(objects)
