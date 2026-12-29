// SPDX-License-Identifier: MPL-2.0
#include "filter-extensions251.inc"
#include <algorithm>
#include <fstream>
#include <string>

static void checkExtensions251()
{
    ExtensionIndex251 exact;
    OUString embedded(u"a\0b", 3);
    for (auto key : {u"Mov"_ustr, u"MOV"_ustr, u"long-λ"_ustr, embedded, OUString()})
        exact.add(key, u"one"_ustr, false, 2);
    exact.add(u"mov"_ustr, u"two"_ustr, true, 2);
    std::vector<OUString> found;
    exact.each(u"mov"_ustr, [&](auto const& name) { found.push_back(name); });
    assert((found == std::vector<OUString>{u"two"_ustr, u"one"_ustr}));
    found.clear();
    exact.subset({u"MOV"_ustr, u"Mov"_ustr, embedded, OUString(), u"long-λ"_ustr}, found);
    assert((found == std::vector<OUString>{u"one"_ustr}));
    found.clear();
    exact.subset({u"mov"_ustr, u"mov"_ustr}, found);
    assert((found == std::vector<OUString>{u"two"_ustr}));
    ExtensionIndex251 index;
    CacheItemRegistration reference;
    auto add = [&](OUString const& ext, OUString const& type, bool preferred) {
        OUString key = ext.toAsciiLowerCase();
        auto& types = reference[key];
        if (std::find(types.begin(), types.end(), type) == types.end())
            types.insert(preferred ? types.begin() : types.end(), type);
        index.add(ext, type, preferred, 185);
    };
    auto check = [&](ExtensionIndex251 const& copy) {
        for (auto const& [ext, expected] : reference)
        {
            std::vector<OUString> found;
            copy.each(ext, [&](auto const& name) { found.push_back(name); });
            assert(found == expected);
        }
        copy.each(u"missing-key"_ustr, [](auto const&) { std::abort(); });
    };
    check(index);
    if (auto file = std::getenv("SST251_EXTENSION_TEST"))
    {
        std::ifstream input(file);
        std::string key;
        int type, preferred;
        unsigned count = 0;
        while (input >> key >> type >> preferred)
        {
            add(OUString::fromUtf8(key), OUString::number(type), preferred != 0);
            ++count;
        }
        assert(input.eof() && count == 269 && reference.size() == 189);
        check(index);
    }
    add(u"XML"_ustr, u"first"_ustr, false);
    add(u"xml"_ustr, u"second"_ustr, true);
    add(u"XmL"_ustr, u"first"_ustr, true);
    add(u"xml"_ustr, u"third"_ustr, true);
    add(OUString(), OUString(), false);
    for (int n = 0; n < 4096; ++n)
    {
        OUString ext = OUString::number(n % 531);
        OUString type = OUString::number(n % 173);
        add(ext, type, n % 3 == 0);
        add(ext, type, n % 3 != 0);
    }
    ExtensionIndex251 clone(index);
    ExtensionIndex251 assigned;
    assigned = index;
    index.add(u"xml"_ustr, u"independent"_ustr, true, 185);
    check(clone);
    check(assigned);
    add(u"xml"_ustr, u"independent"_ustr, true);
    check(index);
    std::printf("Extension ordering, duplicates, growth and copies passed (%zu keys)\n",
                reference.size());
}
