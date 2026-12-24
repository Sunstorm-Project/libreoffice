# SPDX-License-Identifier: MPL-2.0
"""Build configuration lists and binary values directly in their final UNO buffers."""
from pathlib import Path
from hashlib import sha256
import sys

lists = '''// Count non-overlapping separators. An empty span represents no items,
// while a trailing separator introduces a final empty item.
class ListCursor251 {
    xmlreader::Span rest;
    xmlreader::Span sep;
    // Keep the first eight boundaries on the stack. Longer lists still
    // allocate only their final sequence, independent of input length.
    static constexpr sal_Int32 capacity = 8;
    sal_Int32 lengths[capacity];

    sal_Int32 find(xmlreader::Span text) const {
        return rtl_str_indexOfStr_WithLength(text.begin, text.length, sep.begin, sep.length);
    }

public:
    ListCursor251(xmlreader::Span text, OString const& separator)
        : rest(text), sep(separator.isEmpty() ? xmlreader::Span(RTL_CONSTASCII_STRINGPARAM(" "))
                                              : xmlreader::Span(separator.getStr(), separator.getLength()))
    {}

    sal_Int32 count() {
        auto text = rest;
        if (!text.length)
            return 0;
        sal_Int32 n = 0;
        for (;;) {
            auto len = find(text);
            if (n == SAL_MAX_INT32)
                throw css::uno::RuntimeException(u"configuration list too large"_ustr);
            if (len < 0)
                return n + 1;
            if (n < capacity)
                lengths[n] = len;
            ++n;
            text.begin += len + sep.length;
            text.length -= len + sep.length;
        }
    }

    xmlreader::Span next(sal_Int32 index, sal_Int32 count) {
        if (index == count - 1)
            return rest;
        auto len = index < capacity ? lengths[index] : find(rest);
        assert(len >= 0);
        xmlreader::Span token(rest.begin, len);
        rest.begin += len + sep.length;
        rest.length -= len + sep.length;
        return token;
    }
};

template< typename T > css::uno::Any parseListValue(
    OString const & separator, xmlreader::Span const & text, ValueParser & parser)
{
    ListCursor251 cursor(text, separator);
    auto count = cursor.count();
    css::uno::Sequence<T> seq(count);
    auto out = seq.getArray();
    for (sal_Int32 n = 0; n < count; ++n)
        out[n] = parsed251<T>(cursor.next(n, count), parser);
    return css::uno::Any(seq);
}

'''


def render(text):
    start = text.index('bool parseValue(\n    xmlreader::Span const & text, css::uno::Sequence< sal_Int8 > * value)')
    mid = text.index('template< typename T > css::uno::Any parseListValue(', start)
    end = text.index('css::uno::Any parseValue(', mid)
    if sha256(text[start:end].encode()).hexdigest() != 'aaf3b5971077475433ec0beb86ff765cfd27840802b612a25e32e74514d40c0d':
        raise ValueError('review binary and list parsing in valueparser.cxx')
    binary = text[start:mid].replace('std::vector< sal_Int8 > seq;',
        'css::uno::Sequence<sal_Int8> seq(text.length / 2);\n    auto out = seq.getArray();')
    binary = binary.replace('seq.push_back(static_cast< sal_Int8 >((n1 << 4) | n2));',
                            '*out++ = static_cast<sal_Int8>((n1 << 4) | n2);')
    binary = binary.replace('comphelper::containerToSequence(seq)', 'std::move(seq)')
    return text[:start] + binary + lists + text[end:]


if __name__ == '__main__':
    path = Path(sys.argv[1])/'valueparser.cxx'
    path.write_text(render(path.read_text()))
