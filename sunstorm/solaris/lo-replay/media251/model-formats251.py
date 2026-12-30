# SPDX-License-Identifier: MPL-2.0
"""Keep UNO metadata discovery separate from document number format creation."""
from hashlib import sha256
from pathlib import Path

lengths = Path('/tmp/units434.6ohwoF7s')
settings = Path('/tmp/options478.TXyYdN5F')
writer = 'sw/source/uibase/uno/unotxdoc'
calc = 'sc/source/ui/unoobj/docuno'
inputs = {
    writer: (settings/'candidate4/objects',
             '450f1ffe5fbecbf4e2cac8642aef8ee817f82e4abae3a93d91fed39ce724fc53',
             '944677ce3ed7ec8d1f3936c113c7b8dde3f392aed9590ba77c41e95d6df48e42'),
    calc: (lengths/'trial',
           'a6033a28ea107a7576cf666b6cc7c36a6d0403e3776a28dad25b2e5667820d57',
           'd5e29ec1002d8c4f0dbfcf11d52c56a297384516effe4daa733de4aaf7bffe52'),
}


def validate_supplier(src):
    # The allowlist depends on both the aggregate's interface list and
    # its single tunnel ID. Review changes before narrowing discovery.
    for path, digest in (
            ('include/svl/numuno.hxx', 'c0155612ab3772e5747b37f9d51453f51ddd47036d3533d3db15262696328d19'),
            ('svl/source/numbers/numuno.cxx', '268b0201fcfb400b2a2e6c3e113e0023377864132f347ef1bf735231d9899e21')):
        if sha256((src/path).read_bytes()).hexdigest() != digest:
            raise ValueError(('review number supplier interfaces and tunnel', path))


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review document supplier path', old))
    return text.replace(old, new)


def transform(stem, text):
    if sha256(text.encode()).hexdigest() != inputs[stem][2]:
        raise ValueError(('review document model', stem))
    # XInterface, XWeak, XTypeProvider and XUnoTunnel belong to the
    # document itself. XAggregation still needs the real delegated object.
    start = text.index('        && rType != cppu::UnoType<css::document::XDocumentEventBroadcaster>')
    end = text.index('\n    {', start)
    text = replace(text, text[start:end], '''        && (rType == cppu::UnoType<css::util::XNumberFormatsSupplier>::get()
            || rType == cppu::UnoType<css::uno::XAggregation>::get()))''')
    # Ask the actual implementation for its ordered types once, independent
    # of any particular document. Never attach this probe to the live model.
    if stem == writer:
        # Writer already owns the concrete supplier. Going back through
        # the delegator to retrieve that same object is unnecessary.
        text = replace(text, '''    GetNumberFormatter();
    auto xNumTunnel = comphelper::query_aggregation<XUnoTunnel>(m_xNumFormatAgg);
    return (xNumTunnel.is()) ? xNumTunnel->getSomething(rId) : 0;''', '''    if (!comphelper::isUnoTunnelId<SvNumberFormatsSupplierObj>(rId))
        return 0;

    GetNumberFormatter();
    return m_xNumFormatAgg.is() ? m_xNumFormatAgg->getSomething(rId) : 0;''')
        text = replace(text, '''    else
    {
        auto xNumTunnel = comphelper::query_aggregation<XUnoTunnel>(m_xNumFormatAgg);
        auto pNumFormat = comphelper::getFromUnoTunnel<SvNumberFormatsSupplierObj>(xNumTunnel);
        OSL_ENSURE(pNumFormat, "No number formatter available");
        if (pNumFormat && !pNumFormat->GetNumberFormatter())
            pNumFormat->SetNumberFormatter(GetDocOrThrow().GetNumberFormatter());
    }''', '''    else if (!m_xNumFormatAgg->GetNumberFormatter())
        m_xNumFormatAgg->SetNumberFormatter(GetDocOrThrow().GetNumberFormatter());''')
        text = replace(text, '''    if (auto xNumTunnel = comphelper::query_aggregation<XUnoTunnel>(m_xNumFormatAgg))
    {
        auto pNumFormat = comphelper::getFromUnoTunnel<SvNumberFormatsSupplierObj>(xNumTunnel);
        OSL_ENSURE(pNumFormat, "No number formatter available");
        if (pNumFormat)
            pNumFormat->SetNumberFormatter(nullptr);
    }''', '''    if (m_xNumFormatAgg.is())
        m_xNumFormatAgg->SetNumberFormatter(nullptr);''')
        begin = text.index('    GetNumberFormatter();', text.index('SwXTextDocument::getTypes()'))
        end = text.index('    return comphelper::concatSequences(', begin)
        return replace(text, text[begin:end], '''    if (m_xNumFormatAgg.is() || (m_pDocShell && m_pDocShell->GetDoc()))
    {
        static const auto aSupplierTypes = [] {
            rtl::Reference<SvNumberFormatsSupplierObj> xProbe(new SvNumberFormatsSupplierObj(nullptr));
            return xProbe->getTypes();
        }();
        aNumTypes = aSupplierTypes;
    }
''')
    text = replace(text, '''    if ( GetFormatter().is() )
    {
        const uno::Type& rTunnelType''', '''    if ( comphelper::isUnoTunnelId<SvNumberFormatsSupplierObj>(rId) && GetFormatter().is() )
    {
        const uno::Type& rTunnelType''')
    begin = text.index('        if ( GetFormatter().is() )', text.index('ScModelObj::getTypes()'))
    end = text.index('        return comphelper::concatSequences(', begin)
    return replace(text, text[begin:end], '''        if (pDocShell || xNumberAgg.is())
        {
            rtl::Reference<SvNumberFormatsSupplierObj> xProbe(new SvNumberFormatsSupplierObj(nullptr));
            aAggTypes = xProbe->getTypes();
        }
''')
