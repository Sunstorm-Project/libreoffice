// SPDX-License-Identifier: MPL-2.0
// Only a mapped schema replay can contain a scalar run. The replay owns
// a detached group until every entry and the enclosing span have passed.
void XcsParser::scalars251(xmlreader::XmlReader& reader)
{
    auto invalid = [] { throw css::uno::RuntimeException(u"invalid scalar declarations"_ustr); };
    if (!sourceFile251 || !reader.scalarRun251() || replay251 || elements_.size() < 2)
        invalid();
    auto text = reader.getAttributeValue(false);
    if (text.length <= 0 || text.length > 64 * 142)
        invalid();
    auto p = text.begin;
    auto end = p + text.length;
    auto& members = elements_.top().node->getMembers();
    unsigned count = 0;
    for (;;) {
        if (p == end || ++count > 64)
            invalid();
        // Lower case means nillable. An absent '=' denotes a void Any.
        char code = *p++;
        bool nillable = code >= 'a';
        Type kind = TYPE_ERROR;
        switch (code) {
            case 'b': case 'B': kind = TYPE_BOOLEAN; break;
            case 's': case 'S': kind = TYPE_STRING; break;
            case 'h': case 'H': kind = TYPE_SHORT; break;
            case 'i': case 'I': kind = TYPE_INT; break;
            default: invalid();
        }
        auto start = p;
        while (p != end && ((*p >= 'A' && *p <= 'Z') || (*p >= 'a' && *p <= 'z')
               || (*p >= '0' && *p <= '9') || *p == '-' || *p == '_' || *p == '.'))
            ++p;
        if (start == p || p - start > 128)
            invalid();
        auto name = valueParser_.shareName(xmlreader::Span(start, p - start));
        css::uno::Any value;
        if (p != end && *p == '=') {
            ++p;
            if (kind == TYPE_STRING) {
                value <<= OUString();
            } else if (kind == TYPE_BOOLEAN) {
                if (p == end || (*p != '0' && *p != '1'))
                    invalid();
                value <<= (*p++ == '1');
            } else {
                bool negative = p != end && *p == '-';
                if (negative) ++p;
                if (p == end || *p < '0' || *p > '9' ||
                    (*p == '0' && (negative || (p + 1 != end && p[1] != ' '))))
                    invalid();
                sal_uInt32 n = 0;
                while (p != end && *p >= '0' && *p <= '9') {
                    unsigned digit = *p++ - '0';
                    if (n > 214748364u || (n == 214748364u && digit > 7u + negative))
                        invalid();
                    n = 10 * n + digit;
                }
                if (kind == TYPE_SHORT && n > 32767u + negative) invalid();
                sal_Int32 number = negative ? -1 - static_cast<sal_Int32>(n - 1)
                                             : static_cast<sal_Int32>(n);
                if (kind == TYPE_SHORT) value <<= static_cast<sal_Int16>(number);
                else value <<= number;
            }
        }
        if (p != end && *p != ' ') invalid();
        rtl::Reference<Node> node(new PropertyNode(
            valueParser_.getLayer(), kind, nillable, std::move(value), false));
        shareDefault251(node);
        if (!members.insert(NodeMap::value_type(name, node)).second) invalid();
        if (p == end) break;
        ++p;
    }
    // The single empty element closes without pushing another parser frame.
    ignoring_ = 1;
}
