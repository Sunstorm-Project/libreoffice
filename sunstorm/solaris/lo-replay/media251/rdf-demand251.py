"""Generate the Solaris deferred default document graph from upstream source."""
from pathlib import Path
import sys

src = Path(sys.argv[1]).read_text()


def replace(old, new):
    global src
    if src.count(old) != 1:
        raise SystemExit(f'unexpected upstream match count for {old!r}')
    src = src.replace(old, new)


replace('    DocumentMetadataAccess_Impl(\n', '''    enum { Pending = 1, Content = 2, Styles = 4, Building = 8 };
    unsigned pending251 = 0;
    void ensure251();
    DocumentMetadataAccess_Impl(
''')
replace('if (!addContentOrStylesFileImpl(i_rImpl, s_content))',
        'if ((i_rImpl.pending251 & DocumentMetadataAccess_Impl::Content) && !addContentOrStylesFileImpl(i_rImpl, s_content))')
replace('if (!addContentOrStylesFileImpl(i_rImpl, s_styles))',
        'if ((i_rImpl.pending251 & DocumentMetadataAccess_Impl::Styles) && !addContentOrStylesFileImpl(i_rImpl, s_styles))')
start = src.index('    m_pImpl->m_xRepository.set(rdf::Repository::create(')
end = src.index('\n}', start)
replace(src[start:end], '''    m_pImpl->pending251 = DocumentMetadataAccess_Impl::Pending
        | DocumentMetadataAccess_Impl::Content | DocumentMetadataAccess_Impl::Styles;
}

// SfxBaseModel guards access. Publish only a complete graph, even if a
// service factory reenters the model or throws during initialization.
void DocumentMetadataAccess_Impl::ensure251()
{
    if (!pending251)
        return;
    if (pending251 & Building)
        throw uno::RuntimeException();
    DocumentMetadataAccess_Impl next(m_xContext, m_rXmlIdRegistrySupplier);
    next.m_xBaseURI = m_xBaseURI;
    next.pending251 = pending251;
    pending251 |= Building;
    try {
        next.m_xRepository.set(rdf::Repository::create(m_xContext), uno::UNO_SET_THROW);
        init(next);
        m_xRepository = std::move(next.m_xRepository);
        m_xManifest = std::move(next.m_xManifest);
        pending251 = 0;
    } catch (...) {
        pending251 = next.pending251;
        throw;
    }''')
marker = '    initLoading(*m_pImpl, i_xStorage, i_xBaseURI, i_xHandler);'
replace(marker, '''    if (m_pImpl->pending251 & DocumentMetadataAccess_Impl::Building)
        throw uno::RuntimeException();
    if (!i_xStorage->hasByName(s_manifest)) {
        // Snapshot membership now. Never keep the storage alive for a later save.
        std::set<OUString> files;
        collectFilesFromStorage(i_xStorage, files);
        m_pImpl->m_xManifest.clear();
        m_pImpl->m_xRepository.clear();
        m_pImpl->m_xBaseURI = i_xBaseURI;
        m_pImpl->pending251 = DocumentMetadataAccess_Impl::Pending
            | (files.count(s_content) ? DocumentMetadataAccess_Impl::Content : 0)
            | (files.count(s_styles) ? DocumentMetadataAccess_Impl::Styles : 0);
        return;
    }
    m_pImpl->pending251 = 0;
''' + marker)
for method, before in {
    'getRDFRepository': 'OSL_ENSURE(',
    'getMetadataGraphsWithType': 'return ::comphelper::containerToSequence',
    'addMetadataFile': 'const uno::Reference<rdf::XURI> xGraphName',
    'importMetadataFile': 'const uno::Reference<rdf::XURI> xGraphName',
    'removeMetadataFile': 'try {',
    'addContentOrStylesFile': 'if (!addContentOrStylesFileImpl',
    'removeContentOrStylesFile': 'try {',
}.items():
    start = src.index('DocumentMetadataAccess::' + method + '(')
    body = src[start:src.index('\n}', start)]
    marker = '    ' + before
    if body.count(marker) != 1:
        raise SystemExit('unexpected upstream body for ' + method)
    guard = ""
    if method == 'getMetadataGraphsWithType':
        guard = """    // The pending manifest contains at most content.xml and styles.xml.
    // An unrelated metadata query cannot find a part in this state.
    // Calling an XURI can reenter the model, so check state again last.
    using State = DocumentMetadataAccess_Impl;
    if ((m_pImpl->pending251 & (State::Pending | State::Building)) == State::Pending)
    {
        const OUString type = i_xType->getStringValue();
        const bool content = type == getURI<rdf::URIs::ODF_CONTENTFILE>(m_pImpl->m_xContext)->getStringValue();
        const bool styles = type == getURI<rdf::URIs::ODF_STYLESFILE>(m_pImpl->m_xContext)->getStringValue();
        const auto flags = m_pImpl->pending251;
        if ((flags & (State::Pending | State::Building)) == State::Pending
            && !(content && (flags & State::Content)) && !(styles && (flags & State::Styles)))
            return {};
    }
"""
    replace(body, body.replace(marker, guard + '    m_pImpl->ensure251();\n' + marker))

replace('#include <string_view>', '''#include <string_view>
#include <cstring>
#include <comphelper/seqstream.hxx>
#include <com/sun/star/beans/UnknownPropertyException.hpp>''')
pos = src.index('/** import a metadata file into repository */')
src = src[:pos] + Path(__file__).with_name('rdf-default251.inc').read_text() + '\n' + src[pos:]

# Open once through the normal storage and interaction path. If the stream
# isn't a default graph, feed that same input to the repository.
replace('''    OUString const & i_rBaseURI)
{
    try {
        OUString dir;''', '''    OUString const & i_rBaseURI,
    bool *creating251 = nullptr)
{
    try {
        OUString dir;''')
replace('            const uno::Reference<io::XInputStream> xInStream(',
        '            uno::Reference<io::XInputStream> xInStream(')
anchor = '            const uno::Reference<rdf::XURI> xBaseURI(\n                rdf::URI::create(i_rImpl.m_xContext, i_rBaseURI));'
replace(anchor, '''            if (creating251) {
                const unsigned mask = readDefault251(xInStream);
                if (mask) {
                    i_rImpl.pending251 = mask;
                    return;
                }
                *creating251 = true;
                i_rImpl.m_xRepository.set(rdf::Repository::create(i_rImpl.m_xContext),
                        uno::UNO_SET_THROW);
                *creating251 = false;
            }
''' + anchor)
replace('''    // create repository
    i_rImpl.m_xRepository.clear();
    i_rImpl.m_xRepository.set(rdf::Repository::create(i_rImpl.m_xContext),
            uno::UNO_SET_THROW);''', '''    i_rImpl.m_xRepository.clear();
    bool creating251 = false;''')
replace('''        readStream(i_rImpl, i_xStorage, s_manifest, i_xBaseURI->getStringValue());''',
        '''        readStream(i_rImpl, i_xStorage, s_manifest, i_xBaseURI->getStringValue(), &creating251);
        if (i_rImpl.pending251)
            return;''')
replace('''        // no manifest.rdf: this is not an error in ODF < 1.2''',
        '''        if (creating251) throw;
        // no manifest.rdf: this is not an error in ODF < 1.2''')
replace('''        rterr <<= e;
    }

    // init manifest graph''', '''        if (creating251) throw;
        rterr <<= e;
    }

    // Storage errors still require the initialized graph before reporting
    // the exception or asking the interaction handler to retry.
    if (!i_rImpl.m_xRepository.is())
        i_rImpl.m_xRepository.set(rdf::Repository::create(i_rImpl.m_xContext),
                uno::UNO_SET_THROW);
    // init manifest graph''')
anchor = '    collectFilesFromStorage(i_xStorage, StgFiles);'
replace(anchor, anchor + '''
    if (m_pImpl->pending251) {
        // The normal loader retains existing statements and adds the
        // standard content files present in storage but absent in RDF.
        if (StgFiles.count(s_content)) m_pImpl->pending251 |= DocumentMetadataAccess_Impl::Content;
        if (StgFiles.count(s_styles)) m_pImpl->pending251 |= DocumentMetadataAccess_Impl::Styles;
        return;
    }''')
anchor = '        xStream->getOutputStream(), uno::UNO_SET_THROW );'
replace(anchor, anchor + '''
    if (i_rImpl.pending251) {
        xOutStream->writeBytes(encode251(i_rImpl.pending251));
        return;
    }''')
replace('    // export manifest\n', '''    if (m_pImpl->pending251 & DocumentMetadataAccess_Impl::Building)
        throw uno::RuntimeException();
    // export manifest
''')
replace('        writeStream(*m_pImpl, i_xStorage, xManifest, s_manifest, baseURI);',
        '''        writeStream(*m_pImpl, i_xStorage, xManifest, s_manifest, baseURI);
        if (m_pImpl->pending251)
            return;''')

Path(sys.argv[2]).write_text(src)
