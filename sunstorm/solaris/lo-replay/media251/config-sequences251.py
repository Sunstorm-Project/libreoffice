# SPDX-License-Identifier: MPL-2.0
"""Build configuration lists and binary values directly in their final UNO buffers."""
from pathlib import Path
from hashlib import sha256
import sys

lists = '''// Count non-overlapping separators. An empty span represents no items,
// while a trailing separator introduces a final empty item.
sal_Int32 listSize251(xmlreader::Span text, xmlreader::Span sep)
{
    if (!text.length)
        return 0;
    sal_Int32 count = 1;
    for (;;) {
        sal_Int32 i = rtl_str_indexOfStr_WithLength(text.begin, text.length, sep.begin, sep.length);
        if (i < 0)
            return count;
        if (count == SAL_MAX_INT32)
            throw css::uno::RuntimeException(u"configuration list too large"_ustr);
        ++count;
        text.begin += i + sep.length;
        text.length -= i + sep.length;
    }
}

template< typename T > css::uno::Any parseListValue(
    OString const & separator, xmlreader::Span const & text, ValueParser & parser)
{
    auto sep = separator.isEmpty() ? xmlreader::Span(RTL_CONSTASCII_STRINGPARAM(" "))
                                   : xmlreader::Span(separator.getStr(), separator.getLength());
    auto count = listSize251(text, sep);
    css::uno::Sequence<T> seq(count);
    auto out = seq.getArray();
    xmlreader::Span rest(text);
    for (sal_Int32 n = 0; n < count; ++n) {
        bool last = n == count - 1;
        sal_Int32 len = last ? rest.length : rtl_str_indexOfStr_WithLength(
            rest.begin, rest.length, sep.begin, sep.length);
        assert(len >= 0);
        out[n] = parsed251<T>(xmlreader::Span(rest.begin, len), parser);
        if (!last) {
            rest.begin += len + sep.length;
            rest.length -= len + sep.length;
        }
    }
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
