"""Reuse exact ASCII registry strings before allocating UTF-16 storage."""
from hashlib import sha256
from pathlib import Path
import sys


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('review configuration parser near ' + old[:64])
    return text.replace(old, new)


helper = r'''
// Four entries per bucket, most recently used first. Keep the existing
// parser-local storage and move references only on misses and older hits.
static OUString promote251(OUString * bucket, unsigned slot, OUString value)
{
    for (; slot; --slot)
        bucket[slot] = std::move(bucket[slot - 1]);
    bucket[0] = std::move(value);
    return bucket[0];
}

// Same length seed and unsigned recurrence as RTL hashCode_WithLength.
// No XML pointer survives this call. Always validate non-ASCII through
// the original decoder, including malformed and truncated sequences.
static OUString sharedText251(xmlreader::Span const & text, OUString * cache,
                              unsigned mask, sal_Int32 limit)
{
    if (text.length <= 0 || text.length > 3 * limit)
        return text.convertFromUtf8();
    unsigned hash = static_cast<unsigned>(text.length);
    for (sal_Int32 i = 0; i < text.length; ++i)
    {
        unsigned c = static_cast<unsigned char>(text.begin[i]);
        if (c >= 128)
        {
            OUString value = text.convertFromUtf8();
            if (value.isEmpty() || value.getLength() > limit)
                return value;
            auto bucket = cache + 4 * (static_cast<unsigned>(value.hashCode()) & mask);
            for (unsigned j = 0; j < 4; ++j)
                if (bucket[j] == value)
                    return j ? promote251(bucket, j, std::move(bucket[j])) : bucket[0];
            return promote251(bucket, 3, std::move(value));
        }
        hash = hash * 37U + c;
    }
    if (text.length > limit)
        return text.convertFromUtf8();
    auto bucket = cache + 4 * (hash & mask);
    for (unsigned j = 0; j < 4; ++j)
    {
        auto & prior = bucket[j];
        if (prior.getLength() != text.length)
            continue;
        const auto * chars = prior.getStr();
        sal_Int32 i = 0;
        while (i < text.length && chars[i] == text.begin[i])
            ++i;
        if (i == text.length)
            return j ? promote251(bucket, j, std::move(prior)) : prior;
    }
    return promote251(bucket, 3, text.convertFromUtf8());
}

OUString ValueParser::shareName(xmlreader::Span const & text)
{
    return sharedText251(text, recentNames_, 15, 128);
}

OUString ValueParser::shareValue(xmlreader::Span const & text)
{
    return sharedText251(text, recentValues_, 31, 1024);
}
'''


def generate(root):
    header = root / 'valueparser.hxx'
    # These two edits replace whole blocks of the private generated parser.
    # Stop for review if the prerequisite overlay or upstream changes them.
    for name, expected in (
        ('valueparser.hxx', '203c073aaacfa0327a65fd597a1a2f67c253bbcb206a47c82326242d46bedea7'),
        ('valueparser.cxx', '50035092b50bb4dc92dd99940d372c0e2d80497f95576320b99e5e0f7f092568'),
    ):
        if sha256((root/name).read_bytes()).hexdigest() != expected:
            raise ValueError('review parser input ' + name)
    h = header.read_text()
    start = h.index('    void shareValue(OUString & value)')
    stop = h.index('    Type type_;', start)
    if 'recentNames_[64]' not in h or 'recentValues_[128]' not in h:
        raise ValueError('review cache dimensions')
    h = h[:start] + '''    OUString shareValue(xmlreader::Span const & text);
    OUString shareName(xmlreader::Span const & text);

''' + h[stop:]
    source = root / 'valueparser.cxx'
    s = change(source.read_text(), 'namespace configmgr {', 'namespace configmgr {\n' + helper)
    s = change(s, '''bool parseValue(xmlreader::Span const & text, OUString * value) {
    assert(text.is() && value != nullptr);
    *value = text.convertFromUtf8();
    return true;
}''', '')
    start = s.index('    T val;\n    if (!parseValue(text, &val))')
    stop = s.index('\n}', start)
    s = s[:start] + '    return css::uno::Any(parsed251<T>(text, parser));' + s[stop:]
    at = s.index('template< typename T > css::uno::Any parseSingleValue')
    s = s[:at] + '''template<typename T> T parsed251(xmlreader::Span const & text, ValueParser & parser)
{
    if constexpr (std::is_same_v<T, OUString>)
        return parser.shareValue(text);
    else
    {
        T val;
        if (!parseValue(text, &val))
            throw css::uno::RuntimeException(u"invalid value"_ustr);
        return val;
    }
}

''' + s[at:]
    start = s.index('            T val;\n            if (!parseValue(')
    stop = s.index('            if (i < 0)', start)
    s = s[:start] + '''            seq.push_back(parsed251<T>(
                xmlreader::Span(t.begin, i == -1 ? t.length : i), parser));
''' + s[stop:]
    edits = {header: h, source: s}
    for file in ('xcsparser.cxx', 'xcuparser.cxx'):
        path = root / file
        edits[path] = change(path.read_text(),
            'valueParser_.shareName(reader.getAttributeValue(false).convertFromUtf8())',
            'valueParser_.shareName(reader.getAttributeValue(false))', 4)
    for path, data in edits.items():
        path.write_text(data)


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
