// A null template distinguishes a schema group from a filter replacement.
// Build under a temporary component so that a bad value cannot install a
// partial map or consume the original record needed for a retry.
void GroupNode::loadSchema251(FilterRecord251& record)
{
    auto& part = record.first;
    if (part.next || !members_.empty() || members_.owner251)
        throw css::uno::RuntimeException(u"unexpected schema group owner"_ustr);
    rtl::Reference<XcsParser> parser(new XcsParser(part.layer, *record.data));
    parser->state_ = XcsParser::STATE_COMPONENT;
    parser->replay251 = true;
    rtl::Reference<GroupNode> root(new GroupNode(part.layer, false, u""_ustr));
    parser->elements_.emplace(root, u""_ustr);
    parser->valueParser_.text251 = record.data->recordText251.take();
    rtl::Reference<ParseManager> manager(new ParseManager(*part.source, part.span, parser));
    if (!manager->parse(nullptr) || parser->replay251
        || parser->elements_.size() != 1 || parser->state_ != XcsParser::STATE_COMPONENT
        || parser->elements_.top().node.get() != root.get())
        throw css::uno::RuntimeException(u"incomplete schema group"_ustr);
    auto& groups = root->getMembers();
    auto it = groups.begin();
    if (it == groups.end() || it->second->kind() != Node::KIND_GROUP)
        throw css::uno::RuntimeException(u"missing schema group"_ustr);
    auto* group = static_cast<GroupNode*>(it->second.get());
    if (++it != groups.end() || group->isExtensible() != isExtensible())
        throw css::uno::RuntimeException(u"unexpected schema group"_ustr);
    record.data->recordText251.put(std::move(parser->valueParser_.text251));
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "schema251 %s %s %d\n",
            OUStringToOString(part.source->reader.getUrl(), RTL_TEXTENCODING_UTF8).getStr(),
            OUStringToOString(groups.begin()->first, RTL_TEXTENCODING_UTF8).getStr(),
            part.span.length);
    members_.take251(group->getMembers());
}
