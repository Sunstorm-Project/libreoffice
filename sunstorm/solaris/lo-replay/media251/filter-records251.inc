// Included inside namespace configmgr. A member's outer identity and layer
// remain live. Only its property map waits for a consumer.
void GroupNode::loadRecord251()
{
    if (!record251_) return;
    auto& record = *record251_;
    if (record.loading)
        throw css::uno::RuntimeException(u"recursive filter record"_ustr);
    record.loading = true;
    try {
        // Apply all layers to a detached copy. Do not expose a half-parsed
        // configuration if a later overlay fails.
        auto node = record.schema->clone(true);
        node->setLayer(getLayer());
        for (auto* part = &record.first; part; part = part->next.get()) {
            rtl::Reference<XcuParser> parser(
                new XcuParser(part->layer, *record.data, nullptr, nullptr, nullptr));
            parser->recordTarget251 = node;
            rtl::Reference<ParseManager> manager(
                new ParseManager(*part->source, part->span, parser));
            if (!manager->parse(nullptr) || parser->recordTarget251.is())
                throw css::uno::RuntimeException(u"incomplete filter record"_ustr);
        }
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "record251 %s %d\n",
                OUStringToOString(record.first.source->reader.getUrl(), RTL_TEXTENCODING_UTF8).getStr(),
                record.first.span.length);
        members_.take251(node->getMembers());
    } catch (...) {
        record.loading = false;
        throw;
    }
    record251_.reset();
}

bool XcuParser::deferRecord251(xmlreader::XmlReader& reader, sal_Int32 size,
                             rtl::Reference<Node> const& tmpl, NodeMap& members,
                             NodeMap::iterator i, OUString const& name, Operation op,
                             int finalized, int mandatory)
{
    if (!sourceFile251 || &sourceFile251->reader != &reader || trackPath_
        || tmpl->kind() != Node::KIND_GROUP
        || (tmpl->getTemplateName() != u"org.openoffice.TypeDetection.Filter:Filter"
            && tmpl->getTemplateName() != u"org.openoffice.TypeDetection.Types:Type"))
        throw css::uno::RuntimeException(u"unexpected filter record source"_ustr);
    const int layer = valueParser_.getLayer();
    if (op == OPERATION_REPLACE) {
        xmlreader::Span span = reader.record251(size);
        if (!span.is()) throw css::uno::RuntimeException(u"invalid filter record span"_ustr);
        // Snapshot the schema at its original layer, once per parser.
        if (source251_ != tmpl) {
            seed251_ = tmpl->clone(true);
            if (!Node::staticized251())
                for (auto const& entry : seed251_->getMembers())
                    if (entry.second->kind() == Node::KIND_PROPERTY)
                        entry.second->markDefault251();
            source251_ = tmpl;
        }
        rtl::Reference<GroupNode> group(new GroupNode(
            layer, static_cast<GroupNode*>(tmpl.get())->isExtensible(), tmpl->getTemplateName()));
        group->setFinalized(finalized);
        group->setMandatory(mandatory);
        group->record251_.reset(new FilterRecord251{
            &data_, seed251_, {sourceFile251, span, layer, {}}, false});
        state_.push(State::Insert(group, name));
        recordModification(i == members.end());
        return true;
    }
    if (op != OPERATION_MODIFY)
        throw css::uno::RuntimeException(u"unexpected filter record operation"_ustr);
    if (i == members.end() || i->second->kind() != Node::KIND_GROUP)
        return false;
    auto& record = static_cast<GroupNode*>(i->second.get())->record251_;
    // A user change or earlier lookup may already have materialized this
    // group. In that case apply the language layer to the live members.
    if (!record) return false;
    auto span = reader.record251(size);
    if (!span.is()) throw css::uno::RuntimeException(u"invalid filter overlay span"_ustr);
    auto* part = &record->first;
    while (part->next) part = part->next.get();
    part->next.reset(new FilterPart251{sourceFile251, span, layer, {}});
    state_.push(State::Ignore(true));
    return true;
}
