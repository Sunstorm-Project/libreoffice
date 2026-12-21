// SPDX-License-Identifier: MPL-2.0
// The package index is relative to the start of the original XML body.
// Nothing from the borrowed span survives this call except owned UNO values.
static void badFields251()
{
    throw css::uno::RuntimeException(u"invalid registry field index"_ustr);
}

static unsigned fieldNumber251(std::string_view& cursor)
{
    unsigned n = 0, digits = 0;
    while (!cursor.empty() && cursor.front() >= '0' && cursor.front() <= '9') {
        if (++digits > 5 || (digits > 1 && !n)) badFields251();
        n = n * 10 + (cursor.front() - '0');
        cursor.remove_prefix(1);
    }
    if (!digits || n > 65535) badFields251();
    return n;
}

static bool standardFields251(FilterRecord251& record, css::uno::Sequence<OUString> const& keys)
{
    // Descriptors and custom schemas need the ordinary layered resolver.
    PropertyNode const* defaults[6];
    auto& schema = record.schema->getMembers();
    for (sal_Int32 i = 0; i < keys.getLength(); ++i) {
        auto p = schema.defaultField251(keys[i]);
        if (!p || p->kind() != Node::KIND_PROPERTY) return false;
        defaults[i] = static_cast<PropertyNode const*>(p);
        if (!defaults[i]->localValue251()) return false;
        Type expected = keys.getLength() == 4
            ? (i == 3 ? TYPE_STRING_LIST : TYPE_STRING)
            : (i == 2 || i == 3 ? TYPE_STRING_LIST : i == 4 ? TYPE_BOOLEAN : TYPE_STRING);
        if (defaults[i]->getStaticType() != expected) return false;
    }
    auto const& part = record.first;
    std::string_view xml(part.span.begin, part.span.length);
    constexpr std::string_view tag = " sst-fields251=\"";
    while (!xml.empty() && !xml.starts_with(tag)) xml.remove_prefix(1);
    if (xml.empty()) badFields251();
    xml.remove_prefix(tag.size());
    std::size_t end = 0;
    while (end + 1 < xml.size() && !xml.substr(end).starts_with("\">")) ++end;
    if (end + 1 >= xml.size() || end > 96) badFields251();
    auto fields = xml.substr(0, end);
    xml.remove_prefix(end + 2);
    auto length = fieldNumber251(fields);
    if (length + 7 != xml.size() || xml.substr(length) != "</node>") badFields251();
    xml = xml.substr(0, length);

    ValueParser parser(part.layer);
    parser.text251 = record.data->recordText251.take();
    css::uno::Sequence<css::uno::Any> values(keys.getLength());
    auto out = values.getArray();
    for (sal_Int32 i = 0; i < keys.getLength(); ++i) {
        if (fields.empty() || fields.front() != ':') badFields251();
        fields.remove_prefix(1);
        auto start = fieldNumber251(fields);
        if (fields.empty()) badFields251();
        char separator = fields.front();
        if (separator != ',' && !(separator == ';' && keys[i] == u"Extensions"))
            badFields251();
        fields.remove_prefix(1);
        auto size = fieldNumber251(fields);
        auto prop = defaults[i];
        if (!start) {
            if (size || separator != ',') badFields251();
        } else {
            std::string_view prefix = separator == ';' ? "<value oor:separator=\";\">" : "<value>";
            if (start < prefix.size() || start + size > length
                || xml.substr(start - prefix.size(), prefix.size()) != prefix
                || !xml.substr(start + size).starts_with("</value></prop>")) badFields251();
            for (char c : xml.substr(start, size))
                if (c == '<' || c == '&' || c == '\r' || c == '\n' || c == '\t') badFields251();
        }
        auto finalLayer = prop->getFinalized();
        if (!start || prop->getLayer() > part.layer
            || (finalLayer != Data::NO_LAYER && finalLayer <= part.layer))
            out[i] = *prop->localValue251();
        else
            out[i] = parser.field251(prop->getStaticType(), xmlreader::Span(xml.data()+start, size),
                                     separator == ';');
    }
    if (!fields.empty()) badFields251();
    record.data->recordText251.put(std::move(parser.text251));
    record.standard = std::move(values);
    ++record.data->discovery251.indexed;
    return true;
}
