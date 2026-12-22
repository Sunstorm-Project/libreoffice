// SPDX-License-Identifier: MPL-2.0
// Only direct, independent defaults in a packaged module tree qualify.
// The node keeps its identity, layer and schema until its directory is used.
struct BranchData251 {
    rtl::Reference<RecordSource251> source;
    Data* data;
    OUString component;
    xmlreader::Span span;
    int layer;
    bool loading = false;
};

void Node::loadBranch251()
{
    auto request = metadata_->extra->branch;
    if (request->loading)
        throw css::uno::RuntimeException(u"recursive component defaults"_ustr);
    // The configuration lock protects the original. Obtain a detached
    // copy of its schema before starting the parser. Keep the request
    // available if either cloning or parsing throws.
    request->loading = true;
    try {
        branch251_ = false;
        auto& directory = getMembers();
        auto target = clone(true);
        branch251_ = true;
        rtl::Reference<XcuParser> parser(
            new XcuParser(request->layer, *request->data, nullptr, nullptr, nullptr));
        parser->recordTarget251 = target;
        parser->componentName_ = request->component;
        parser->valueParser_.text251 = request->data->recordText251.take();
        rtl::Reference<ParseManager> manager(
            new ParseManager(*request->source, request->span, parser));
        if (!manager->parse(nullptr) || parser->recordTarget251.is() || !parser->state_.empty())
            throw css::uno::RuntimeException(u"incomplete component defaults"_ustr);
        auto& ready = target->getMembers();
        request->data->recordText251.put(std::move(parser->valueParser_.text251));
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "defaults251 %s %d\n",
                OUStringToOString(request->source->reader.getUrl(), RTL_TEXTENCODING_UTF8).getStr(),
                request->span.length);
        directory.exchange251(ready);
        branch251_ = false;
        metadata_->extra->branch.reset();
        releaseEmptyMetadata();
    } catch (...) {
        branch251_ = true;
        request->loading = false;
        throw;
    }
}
