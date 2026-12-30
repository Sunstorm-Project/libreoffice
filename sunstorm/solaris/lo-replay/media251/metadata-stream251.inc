// SPDX-License-Identifier: MPL-2.0
// The pending representation contains only plain text and statistics.
// Imported XML, list entries and linked attributes use the full document.
bool SfxDocumentMetaData::stream251(
    const css::uno::Reference<css::xml::sax::XDocumentHandler>& handler,
    const Namespaces251& namespaces)
{
    if (m_xDoc.is() || !handler.is() || !m_TemplateName.isEmpty()
        || !m_TemplateURL.isEmpty() || isValidDateTime(m_TemplateDate)
        || !m_AutoloadURL.isEmpty() || m_AutoloadSecs || !m_DefaultTarget.isEmpty())
        return false;

    // CDocument::serialize adds declarations permanently to its root.
    // Repeated ordinary saves share the same UNO sequence. A different
    // namespace environment requires reconciliation by the DOM provider.
    if (m_savedNS251.hasElements() && m_savedNS251 != namespaces)
        return false;
    bool office = false, meta = false, dc = false;
    if (!namespaces.hasElements() || namespaces.getLength() > 128)
        return false;
    for (const auto& ns : namespaces) {
        if (ns.First.isEmpty() || ns.First.indexOf(':') >= 0 || ns.Second.isEmpty() || ns.First == u"xml"
            || ns.First == u"xmlns" || !PendingMeta251::plain(ns.First)
            || !PendingMeta251::plain(ns.Second))
            return false;
        if (ns.First == u"office") office = ns.Second == s_nsODF;
        if (ns.First == u"meta") meta = ns.Second == s_nsODFMeta;
        if (ns.First == u"dc") dc = ns.Second == s_nsDC;
    }
    if (!office || !meta || !dc)
        return false;
    if (m_xUserDefined.is()) {
        css::uno::Reference<css::beans::XPropertySet> props(m_xUserDefined, css::uno::UNO_QUERY_THROW);
        if (props->getPropertySetInfo()->getProperties().hasElements())
            return false;
    }

    using Attributes = comphelper::AttributeList;
    rtl::Reference<Attributes> root = new Attributes;
    root->AddAttribute(u"xmlns:office"_ustr, s_nsODF);
    bool seenOffice = false;
    for (const auto& ns : namespaces) {
        if (ns.First == u"office") {
            if (seenOffice) return false;
            seenOffice = true;
        } else {
            OUString name = u"xmlns:"_ustr + ns.First;
            if (root->GetIndexByName(name) >= 0) return false;
            root->AddAttribute(name, ns.Second);
        }
    }
    root->AddAttribute(u"office:version"_ustr, u"1.0"_ustr);
    m_savedNS251 = namespaces;
    handler->startDocument();
    handler->startElement(u"office:document-meta"_ustr, root);
    handler->startElement(u"office:meta"_ustr, new Attributes);
    if (m_pending251) {
        for (const auto& [name, text] : m_pending251->elements) {
            rtl::Reference<Attributes> attrs = new Attributes;
            if (text.isEmpty()) {
                for (const auto& [key, value] : m_pending251->statistics) {
                    const auto index = attrs->GetIndexByName(key);
                    if (index < 0) attrs->AddAttribute(key, value);
                    else attrs->SetValueByIndex(index, value);
                }
            }
            handler->startElement(name, attrs);
            if (!text.isEmpty()) handler->characters(text);
            handler->endElement(name);
        }
    }
    handler->endElement(u"office:meta"_ustr);
    handler->endElement(u"office:document-meta"_ustr);
    handler->endDocument();
    return true;
}
