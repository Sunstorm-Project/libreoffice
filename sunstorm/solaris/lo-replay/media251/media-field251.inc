// SPDX-License-Identifier: MPL-2.0
// The package encoder validates unique property names, unescaped scalar
// text and label-only later records. MediaType is outside the six routing
// columns. Borrow its value from the validated body only for a MIME query.
static css::uno::Sequence<css::uno::Any> mediaField251(FilterRecord251& record)
{
    const auto& part = record.first;
    auto& schema = part.context->schema->getMembers();
    auto node = schema.defaultField251(u"MediaType"_ustr);
    if (!node || node->kind() != Node::KIND_PROPERTY) return {};
    auto prop = static_cast<PropertyNode const*>(node);
    if (prop->getStaticType() != TYPE_STRING || !prop->localValue251()) return {};

    std::string_view body(part.span.begin, part.span.length);
    constexpr std::string_view key = R"(<prop oor:name="MediaType")";
    // Keep the same libc imports as the SPARC registry reader.
    while (!body.empty() && !body.starts_with(key)) body.remove_prefix(1);
    if (!body.empty()) body.remove_prefix(key.size());
    auto layer = part.context->layer;
    auto finalLayer = prop->getFinalized();
    css::uno::Sequence<css::uno::Any> result(1);
    if (body.empty() || body.starts_with("/>")
        || prop->getLayer() > layer || (finalLayer != Data::NO_LAYER && finalLayer <= layer))
    {
        result.getArray()[0] = *prop->localValue251();
    }
    else
    {
        constexpr std::string_view prefix = "><value>";
        if (!body.starts_with(prefix)) badFields251();
        body.remove_prefix(prefix.size());
        size_t size = 0;
        while (size < body.size() && body[size] != '<')
        {
            char c = body[size++];
            if (c == '&' || c == '\r' || c == '\n' || c == '\t') badFields251();
        }
        if (size > 65535 || !body.substr(size).starts_with("</value></prop>"))
            badFields251();
        ValueParser parser(layer);
        auto& pool = part.context->data->recordText251;
        parser.text251 = pool.take();
        result.getArray()[0] = parser.field251(TYPE_STRING,
            xmlreader::Span(body.data(), static_cast<sal_Int32>(size)), false);
        pool.put(std::move(parser.text251));
    }
    markTypeRead251("media", ++part.context->data->discovery251.media);
    return result;
}
