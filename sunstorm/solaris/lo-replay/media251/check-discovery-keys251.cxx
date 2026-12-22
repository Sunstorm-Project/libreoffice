// SPDX-License-Identifier: MPL-2.0
// Build with the generated translation unit instead of xcuparser.o.
#include "xcuparser.cxx"
#include <cassert>
#include <string>

using namespace configmgr;
using List = css::uno::Sequence<OUString>;

static void keys(bool types)
{
    Data data;
    auto& roots = data.getComponents();
    OUString component = types ? u"org.openoffice.TypeDetection.Types"_ustr
                               : u"org.openoffice.TypeDetection.Filter"_ustr;
    OUString name = types ? u"Types"_ustr : u"Filters"_ustr;
    auto miss = [&](std::string_view token) {
        css::uno::Any out(sal_Int32(3));
        assert(!sharedKey251(data, types, token, out));
        assert(out.get<sal_Int32>() == 3);
    };
    roots.owner251 = &data;
    data.pending251.emplace(component, std::make_pair(u"file:///missing.xcu"_ustr, 1));
    miss("writer8");
    assert(data.pending251.count(component) && roots.empty());
    roots.owner251 = nullptr;
    data.pending251.clear();
    rtl::Reference<GroupNode> pending = new GroupNode(0, false, {});
    pending->deferFont251(&data, u"file:///missing.xcu"_ustr);
    roots[component] = pending;
    miss("writer8");
    assert(!pending->existing251());
    rtl::Reference<GroupNode> group = new GroupNode(0, false, {});
    roots[component] = group;
    auto& children = group->getMembers();
    miss("writer8");
    rtl::Reference<SetNode> deferred = new SetNode(0, {}, {});
    deferred->deferKeys251(&data, u"file:///missing.xcu"_ustr, 1);
    children[name] = deferred;
    miss("writer8");
    assert(!deferred->existing251());
    rtl::Reference<SetNode> set = new SetNode(0, {}, {});
    children[name] = set;
    auto& rows = set->getMembers();
    for (int i = 1; i <= 129; ++i) {
        std::string raw(i, 'a');
        auto key = OUString::fromUtf8(raw);
        rows[key] = new GroupNode(0, false, {});
    }
    for (int i = 1; i <= 128; ++i) {
        std::string raw(i, 'a');
        css::uno::Any out;
        assert(sharedKey251(data, types, raw, out));
        auto key = OUString::fromUtf8(raw);
        auto text = out.get<OUString>();
        assert(text == key && text.pData == rows.existing251(key)->first.pData);
        rows.erase(key);
        miss(raw);
        assert(text == key);
    }
    miss(std::string(129, 'a'));
    miss("");
    miss(std::string("a\0b", 3));
    miss("a\xc3\xa9");
    miss("\xff");
}

int main()
{
    keys(true);
    keys(false);
    ValueParser parser(1);
    for (unsigned n = 1; n <= 4096; ++n) {
        std::string text;
        for (auto v = n; v > 1; v >>= 1)
            text += (v & 1) ? ' ' : 'x';
        auto expected = parser.field251(TYPE_STRING_LIST,
            xmlreader::Span(text.data(),text.size()),false).get<List>();
        auto a = flagList251(parser, text).get<List>();
        auto b = flagList251(parser, text).get<List>();
        assert(a == expected && b == a);
        if (!text.empty()) {
            assert(a.getConstArray() == b.getConstArray());
            b.getArray()[0] = u"changed"_ustr;
            assert(flagList251(parser, text).get<List>() == expected);
        }
    }
    for (std::string text : {std::string(129,'y'), std::string("\xc3\xa9 x")}) {
        auto expected = parser.field251(TYPE_STRING_LIST,
            xmlreader::Span(text.data(),text.size()),false);
        assert(flagList251(parser,text) == expected);
    }
    std::puts("256 shared key lifetimes, pending branches and 4096 flag lists passed");
}
