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
    'storeMetadataToStorage': '// export manifest',
}.items():
    start = src.index('DocumentMetadataAccess::' + method + '(')
    body = src[start:src.index('\n}', start)]
    marker = '    ' + before
    if body.count(marker) != 1:
        raise SystemExit('unexpected upstream body for ' + method)
    replace(body, body.replace(marker, '    m_pImpl->ensure251();\n' + marker))
Path(sys.argv[2]).write_text(src)
