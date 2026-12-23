// SPDX-License-Identifier: MPL-2.0
// Exercise the same value parser as the complete registry fixture.
#include "valueparser.hxx"
#include "data.hxx"
#include <cassert>
#include <cstdio>
#include <iostream>
#include <string>
#include <string_view>

using namespace configmgr;

static xmlreader::Span span(std::string_view bytes)
{
    return xmlreader::Span(bytes.data(), bytes.size());
}

static void verify(ValueParser& parser, std::string_view bytes)
{
    auto text = span(bytes);
    OUString expected = text.convertFromUtf8();
#ifdef SST251_CHECK_NAMES
    assert(Data::name251(expected) == expected);
#endif
    assert(parser.shareValue(text) == expected && parser.shareName(text) == expected);
}

int main()
{
    unsigned checked = 0, collisions = 0;
    ValueParser parser(1);
    std::string s;
    while (std::getline(std::cin, s)) {
        assert(!s.empty());
        OUString held;
        {
            ValueParser other(2);
            held = other.shareName(span(s));
            assert(held == span(s).convertFromUtf8());
            assert(!other.text251.names && !other.text251.values);
        }
        assert(held.pData == parser.shareValue(span(s)).pData);
        assert(held.pData == parser.shareName(span(s)).pData);
#ifdef SST251_CHECK_NAMES
        assert(Data::name251(held).pData == held.pData);
#endif
        ++checked;
        // The same polynomial hash and length, with different text.
        for (size_t i = 1; i < s.size(); ++i) {
            if (s[i-1] >= 126 || s[i] < 70) continue;
            std::string changed(s);
            ++changed[i-1];
            changed[i] -= 37;
            auto wanted = span(changed).convertFromUtf8();
            assert(held != wanted && held.hashCode() == wanted.hashCode());
            verify(parser, changed);
            ++collisions;
            break;
        }
        verify(parser, s + "-custom");
        assert(held == span(s).convertFromUtf8());
    }
    assert(std::cin.eof() && checked >= 428 && collisions > checked/2);
    verify(parser, "");
    verify(parser, "Résumé — 日本語");
    verify(parser, std::string_view("Filter\0Service", 14));
    for (int n : {127,128,129,1024,1025,4096})
        verify(parser, std::string(n,'X'));
    std::printf("%u static words and %u equal-hash changes passed\n", checked, collisions);
}
