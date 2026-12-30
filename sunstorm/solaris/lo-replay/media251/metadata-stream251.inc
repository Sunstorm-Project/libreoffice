// SPDX-License-Identifier: MPL-2.0
// Finish all eligibility checks before the first event. Imported and
// mixed XML stay in their original document, including unknown nodes.
bool SfxDocumentMetaData::stream251(
    const css::uno::Reference<css::xml::sax::XDocumentHandler>& handler,
    const Namespaces251& namespaces, const MetaExtras251& data)
{
    if (m_xDoc.is() || !handler.is())
        return false;

    // CDocument::serialize adds declarations permanently to its root.
    // Repeated ordinary saves share the same UNO sequence. A different
    // namespace environment requires reconciliation by the DOM provider.
    if (m_savedNS251.hasElements() && m_savedNS251 != namespaces)
        return false;
    bool office = false, meta = false, dc = false, xlink = false;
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
        if (ns.First == u"xlink") xlink = ns.Second == s_nsXLink;
    }
    if (!office || !meta || !dc)
        return false;
    const auto plainAttrs = [](const PendingMeta251::Pairs& attrs) {
        for (const auto& item : attrs)
            if (!PendingMeta251::plain(item.second)) return false;
        return true;
    };
    for (const auto& text : data.user.first)
        if (!PendingMeta251::plain(text)) return false;
    for (const auto& attrs : data.user.second)
        if (!plainAttrs(attrs)) return false;
    for (const auto& link : data.links)
        if (!link.second.empty() && (!xlink || !plainAttrs(link.second))) return false;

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
    auto emit = [&](const OUString& name, const OUString* text,
                    const PendingMeta251::Pairs* attributes) {
        rtl::Reference<Attributes> attrs = new Attributes;
        if (attributes) {
            for (const auto& [key, value] : *attributes) {
                const auto index = attrs->GetIndexByName(key);
                if (index < 0) attrs->AddAttribute(key, value);
                else attrs->SetValueByIndex(index, value);
            }
        }
        handler->startElement(name, attrs);
        if (text) handler->characters(*text);
        handler->endElement(name);
    };
    if (m_pending251) {
        for (const auto& entry : m_pending251->elements) {
            if (entry.values.hasElements()) {
                for (const auto& text : entry.values)
                    emit(entry.name, &text, nullptr);
            } else if (entry.text.isEmpty()) {
                emit(entry.name, nullptr, &m_pending251->statistics);
            } else {
                emit(entry.name, &entry.text, nullptr);
            }
        }
    }
    for (sal_Int32 i = 0; i < data.user.first.getLength(); ++i)
        emit(u"meta:user-defined"_ustr, &data.user.first[i], &data.user.second[i]);
    for (const auto& [name, attrs] : data.links)
        if (!attrs.empty()) emit(name, nullptr, &attrs);
    handler->endElement(u"office:meta"_ustr);
    handler->endElement(u"office:document-meta"_ustr);
    handler->endDocument();
    return true;
}
