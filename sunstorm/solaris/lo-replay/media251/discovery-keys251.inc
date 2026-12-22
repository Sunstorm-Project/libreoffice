// SPDX-License-Identifier: MPL-2.0
// Reuse an existing immutable OUString, never the value or the group
// behind that name. Neither a deleted registration nor a pending layer
// changes the text of the reference. Never carry a row across a callback.
static bool sharedKey251(Data& data, bool type, std::string_view text, css::uno::Any& value)
{
    char16_t key[128];
    if (text.empty() || text.size() > std::size(key)) return false;
    for (size_t i = 0; i < text.size(); ++i) {
        auto c = static_cast<unsigned char>(text[i]);
        if (c == 0 || c >= 128) return false;
        key[i] = c;
    }
    auto root = data.getComponents().existing251(
        type ? u"org.openoffice.TypeDetection.Types" : u"org.openoffice.TypeDetection.Filter");
    if (!root || !root->second.is() || root->second->kind() != Node::KIND_GROUP) return false;
    auto members = static_cast<GroupNode*>(root->second.get())->existing251();
    if (!members) return false;
    auto set = members->existing251(type ? u"Types" : u"Filters");
    if (!set || !set->second.is() || set->second->kind() != Node::KIND_SET) return false;
    auto entries = static_cast<SetNode*>(set->second.get())->existing251();
    if (!entries) return false;
    auto found = entries->existing251(std::u16string_view(key, text.size()));
    if (!found) return false;
    value <<= found->first;
    return true;
}

// The names in a Flags field are an ordered, space-separated list.
// Keep only shared UNO sequences. Compare every byte on a hash hit,
// including leading, trailing and adjacent separators.
static bool sameFlags251(std::string_view raw, css::uno::Sequence<OUString> const& flags)
{
    if (!flags.hasElements()) return false;
    bool first = true;
    for (auto const& token : flags) {
        if (!first) {
            if (raw.empty() || raw.front() != ' ') return false;
            raw.remove_prefix(1);
        }
        first = false;
        auto size = static_cast<size_t>(token.getLength());
        if (size > raw.size()) return false;
        for (size_t i = 0; i < size; ++i)
            if (raw[i] != token.getStr()[i]) return false;
        raw.remove_prefix(size);
    }
    return raw.empty();
}

static css::uno::Any flagList251(ValueParser& parser, std::string_view raw)
{
    auto parse = [&] {
        return parser.field251(TYPE_STRING_LIST, xmlreader::Span(raw.data(), raw.size()), false);
    };
    if (raw.empty() || raw.size() > 128) return parse();
    unsigned h = 0;
    for (unsigned char c : raw) {
        if (c < 32 || c >= 127) return parse();
        h = h * 33 + c;
    }
    auto& slots = parser.text251.flags;
    if (!slots) slots = std::make_unique<RegistryText251::FlagLists>();
    auto& seq = slots->items[(h ^ (h >> 8)) % std::size(slots->items)];
    if (sameFlags251(raw, seq)) return css::uno::Any(seq);
    auto value = parse();
    value >>= seq;
    return value;
}
