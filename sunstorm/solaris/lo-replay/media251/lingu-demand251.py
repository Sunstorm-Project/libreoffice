"""Build-only overlay for per-service language provider discovery."""
from pathlib import Path
import os
os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
import desktop251 as d
src=Path('/src/linguistic/source')
dst=d.m/'lingu-demand'
dst.mkdir(exist_ok=True)
header=(src/'lngsvcmgr.hxx').read_text()
assert header.count('void UpdateAll();')==1
(dst/'lngsvcmgr.hxx').write_text(header.replace('void UpdateAll();','''// Bit order matches the upstream service tables in UpdateAll.
    unsigned active251 = 0;
    void Ensure251(const OUString&);
    void UpdateAll(unsigned mask);'''))
code=(src/'lngsvcmgr.cxx').read_text()
assert code.count('    UpdateAll();')==2
code=code.replace('    UpdateAll();','''    // Writer checks HasGrammarChecker before requesting the iterator.
    active251 = std::getenv("SST251_LINGU_DEMAND") ? 2u : 15u;
    UpdateAll(active251);''',1).replace('    UpdateAll();','    UpdateAll(active251);')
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

void LngSvcMgr::UpdateAll(unsigned mask)''')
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
(dst/'lngsvcmgr.cxx').write_text('#include <cstdio>\n#include <cstdlib>\n'+code)
objects=d.liblists['liblnglo.so'].read_text()
for name in ('lngsvcmgr','spelldsp','hyphdsp'):
    if name!='lngsvcmgr':
        (dst/(name+'.cxx')).write_text((src/(name+'.cxx')).read_text())
    old='/tmp/check/workdir/CxxObject/linguistic/source/'+name+'.o'
    assert objects.count(old)==1
    objects=objects.replace(old,str(dst/(name+'.o')))
(dst/'objects.list').write_text(objects)
