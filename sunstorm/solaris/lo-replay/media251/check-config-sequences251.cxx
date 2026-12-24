// SPDX-License-Identifier: MPL-2.0
// Compile the actual parser in place of valueparser.o to exercise the
// internal arbitrary-separator path as well as the registry adapter.
#include "valueparser.cxx"
#include <cassert>
#include <cstdio>
#include <string>
#include <string_view>

using namespace configmgr;
using css::uno::Sequence;
using Bytes251 = Sequence<sal_Int8>;

int main()
{
    ValueParser parser(1);
    auto read = [&](configmgr::Type type, std::string_view text, const char* delimiter = "") {
        return configmgr::parseValue(OString(delimiter, std::char_traits<char>::length(delimiter)),
            xmlreader::Span(text.data(), text.size()), type, parser);
    };
    assert((read(TYPE_BOOLEAN_LIST, "true 0 1 false").get<Sequence<sal_Bool>>()
            == Sequence<sal_Bool>{1, 0, 1, 0}));
    assert((read(TYPE_SHORT_LIST, "-2 0x17").get<Sequence<sal_Int16>>()
            == Sequence<sal_Int16>{-2, 23}));
    assert((read(TYPE_INT_LIST, "0;-4;1234", ";").get<Sequence<sal_Int32>>()
            == Sequence<sal_Int32>{0, -4, 1234}));
    assert((read(TYPE_LONG_LIST, "-1 12345678912").get<Sequence<sal_Int64>>()
            == Sequence<sal_Int64>{-1, 12345678912LL}));
    assert((read(TYPE_DOUBLE_LIST, "1.5 -0.25").get<Sequence<double>>()
            == Sequence<double>{1.5, -0.25}));
    assert((read(TYPE_HEXBINARY, "009aFf").get<Bytes251>() == Bytes251{0, -102, -1}));
    assert((read(TYPE_HEXBINARY_LIST, "FF::aB00::", "::").get<Sequence<Bytes251>>()
            == Sequence<Bytes251>{Bytes251{-1}, Bytes251{-85, 0}, Bytes251{}}));
    auto words = read(TYPE_STRING_LIST, "é::é::::x::", "::").get<Sequence<OUString>>();
    assert((words == Sequence<OUString>{u"é"_ustr, u"é"_ustr, u""_ustr, u"x"_ustr, u""_ustr}));
    for (auto [kind, input] : {
            std::pair{TYPE_HEXBINARY, "0"}, {TYPE_HEXBINARY, "01xz"},
            {TYPE_HEXBINARY_LIST, "00 2"}, {TYPE_HEXBINARY_LIST, "abcd 00FF pp"},
            {TYPE_BOOLEAN_LIST, "true false bad"}, {TYPE_SHORT_LIST, "7 32768"}})
    {
        try { read(kind, input); assert(false); }
        catch (const css::uno::RuntimeException&) {}
    }
    unsigned cases = 0;
    for (const char* mark : {" ", ";", "::", "aaa"})
    {
        std::string_view sep(mark);
        for (unsigned n = 0; n < 4096; ++n)
        {
            std::string input;
            for (unsigned v = n; v > 1; v >>= 1)
                input += (v & 1) ? mark[0] : 'x';
            auto result = read(TYPE_STRING_LIST, input, mark).get<Sequence<OUString>>();
            sal_Int32 index = 0;
            if (!input.empty())
                for (std::string_view rest(input);;)
                {
                    auto pos = rest.find(sep);
                    assert(index < result.getLength());
                    assert(result[index++] == OUString::fromUtf8(rest.substr(0, pos)));
                    if (pos == std::string_view::npos) break;
                    rest.remove_prefix(pos + sep.size());
                }
            assert(index == result.getLength());
            ++cases;
        }
    }
    for (int n : {7, 8, 9, 10, 4096}) {
        std::string raw;
        for (int i = 0; i < n; ++i)
            raw += i % 2 ? "::" : "abc::";
        auto values = read(TYPE_STRING_LIST, raw, "::").get<Sequence<OUString>>();
        assert(values.getLength() == n + 1 && values[n].isEmpty());
        for (int i = 0; i < n; ++i)
            assert(values[i] == (i % 2 ? u""_ustr : u"abc"_ustr));
    }
    assert(words[3] == u"x"_ustr);
    std::printf("%u separator cases, seven list types and six rejected values passed\n", cases);
}
