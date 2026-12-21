// SPDX-License-Identifier: MPL-2.0
Data::DiscoveryStats251::~DiscoveryStats251()
{
    if (std::getenv("SST251_UI_TRACE") && (filters || types || direct))
        std::fprintf(stderr,
            "discovery251 filters=%u types=%u reuse=%u expanded=%u direct=%u\n",
            filters, types, reuse, expanded, direct);
}

// The group owns only one ordered projection. Any other query or mutation
// materializes the original layered record and discards the projection.
css::uno::Sequence<css::uno::Any> GroupNode::discovery251(
    css::uno::Sequence<OUString> const& names)
{
    if (!record251_ || !record251_->schema.is() || Node::staticized251()) return {};
    if (names.getLength() == 4) {
        if (templateName_ != u"org.openoffice.TypeDetection.Filter:Filter"
            || names[0] != u"Type" || names[1] != u"FilterService"
            || names[2] != u"DocumentService" || names[3] != u"Flags") return {};
    } else if (names.getLength() == 6) {
        if (templateName_ != u"org.openoffice.TypeDetection.Types:Type"
            || names[0] != u"PreferredFilter" || names[1] != u"DetectService"
            || names[2] != u"URLPattern" || names[3] != u"Extensions"
            || names[4] != u"Preferred" || names[5] != u"ClipboardFormat") return {};
    } else return {};
    if (record251_->loading)
        throw css::uno::RuntimeException(u"recursive registry record"_ustr);
    if (record251_->standard.hasElements())
        ++record251_->data->discovery251.reuse;
    else
        loadRecord251(&names);
    if (!record251_) return {};
    return record251_->standard;
}
