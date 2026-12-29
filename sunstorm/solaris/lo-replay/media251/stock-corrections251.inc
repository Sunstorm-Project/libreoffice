// SPDX-License-Identifier: MPL-2.0
// The stream must match every byte including the final line feed and EOF.
// No list mutation or service initialization before the comparison finishes.
template<typename Stream, std::size_t N, std::size_t M>
bool matches(Stream& input, const char (&data)[N], const sal_uInt16 (&ids)[M], bool pairs)
{
    uno::Sequence<sal_Int8> buffer;
    sal_Int32 pos = 0;
    auto consume = [&](std::string_view bytes) {
        while (!bytes.empty())
        {
            if (pos == buffer.getLength())
            {
                if (!input.readBytes(buffer,4096))
                    return false;
                pos = 0;
            }
            auto n = std::min(bytes.size(), std::size_t(buffer.getLength()-pos));
            if (std::memcmp(buffer.getConstArray()+pos, bytes.data(), n))
                return false;
            bytes.remove_prefix(n);
            pos += n;
        }
        return true;
    };
    if (!consume("<block-list:block-list xmlns:block-list=\"http://openoffice.org/2001/block-list\">"))
        return false;
    const char* next = data;
    auto field = [&](sal_uInt16 id) {
        unsigned n = static_cast<unsigned char>(*next++);
        if (n & 128)
        {
            n -= 128;
            next += n;
            return consume({next-n, n});
        }
        if (!n)
            return true;
        assert(n <= 31 && n == (id >> 11));
        char ascii[31];
        const OUString value = word(id);
        for (unsigned j=0; j<n; ++j)
            ascii[j] = static_cast<char>(value[j]);
        return consume({ascii,n});
    };
    for (std::size_t i=0; i<M; )
        if (!consume("<block-list:block block-list:abbreviated-name=\"") || !field(ids[i++])
            || (pairs && (!consume("\" block-list:name=\"") || !field(ids[i++]))) || !consume("\"/>"))
            return false;
    assert(next == data+N-1);
    return consume("</block-list:block-list>\n") && pos == buffer.getLength()
           && !input.readBytes(buffer,1);
}

template<typename List> void words(List& list)
{
    static_assert(std::size(DocumentListIds)%2==0);
    for (std::size_t i=0; i<std::size(DocumentListIds); i+=2)
        if (DocumentListIds[i] && DocumentListIds[i+1])
            list.LoadEntry(word(DocumentListIds[i]),word(DocumentListIds[i+1]),true);
}

template<typename Stream, typename List, std::size_t N, std::size_t M>
bool exceptions(Stream& input, List& list, const char (&data)[N], const sal_uInt16 (&ids)[M])
{
    if (!matches(input,data,ids,false))
        return false;
    for (auto id : ids)
        if (id)
            list.insert(word(id));
    return true;
}

// Binary search within the exact UTF-16 length group. All wildcard
// shortcuts live in group zero, including the literal spelling of .*.
static bool contains251(std::u16string_view key)
{
    if (key.empty() || key.size() >= 32)
        return false;
    const auto group = key.starts_with(u".*") || key.ends_with(u".*") ? 0 : key.size();
    unsigned first = boundaries[group], last = boundaries[group+1];
    while (first < last)
    {
        auto mid = first + (last-first)/2;
        auto id = DocumentListIds[2*(candidates[mid]&0x7fff)];
        int order = std::u16string_view(word(id)).compare(key);
        if (!order)
            return true;
        if (order < 0)
            first = mid+1;
        else
            last = mid;
    }
    return false;
}
