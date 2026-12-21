// SPDX-License-Identifier: MPL-2.0
// Host-side differential test. Use both catalogs from the same installation.
#include "command-index251.hxx"
#include <cassert>
#include <cstring>
#include <iostream>
#include <map>
#include <string>
#include <vector>

struct Module
{
    std::u16string_view suffix;
    bool endsWith(std::u16string_view text) const { return suffix == text; }
};

static const char* sequential(Module m_aConfigCmdAccess)
{
#include "command-table251.inc"
    return nullptr;
}

static SstCommandCatalog indexed(Module m_aConfigCmdAccess)
{
#include "command-index251.inc"
    return {};
}

struct Info
{
    std::string_view aLabel, aContextLabel, aPopupLabel, aTooltipLabel, aTargetURL;
    bool bPopup, bIsExperimental;
    int nProperties;
    bool operator==(const Info&) const = default;
};

using Names = std::vector<std::string_view>;
static void verify(Module module)
{
    const char* source = sequential(module);
    auto catalog = indexed(module);
    assert(source && catalog.entries);
    std::map<std::string, Info> expected;
    Names names[8];
    unsigned rows = 0;
    while (*source)
    {
        auto read = [&]() {
            std::string_view result(source);
            source += result.size() + 1;
            return result;
        };
        auto key = read();
        Info info{read(), read(), read(), read(), read(), read() == "1", read() == "1",
                  std::stoi(std::string(read()))};
        expected.emplace(key, info);
        ++rows;
        for (unsigned mask = 0; mask < 8; ++mask)
            if (mask ? (mask & info.nProperties) != 0 : !info.bPopup)
                names[mask].push_back(key);
    }
    assert(rows == catalog.count && expected.size() == catalog.unique);
    // Enumeration and misses must work even when labels are inaccessible.
    auto metadata = catalog;
    metadata.values = nullptr;
    for (unsigned mask = 0; mask < 8; ++mask)
    {
        Names actual;
        metadata.visit(mask, [&](std::string_view name, unsigned) { actual.push_back(name); });
        assert(actual == names[mask]);
    }
    for (const auto& [key, original] : expected)
    {
        std::u16string query(key.begin(), key.end());
        const auto* entry = metadata.find(query);
        assert(entry && entry == catalog.find(query));
        Info got{};
        catalog.decode(*entry, got, [](auto s) { return s; });
        assert(got == original);
        query.push_back(0);
        assert(!metadata.find(query));
        query.push_back(u'a');
        assert(!metadata.find(query));
        query.back() = u'\u2603';
        assert(!metadata.find(query));
    }
    assert(!metadata.find(u"") && !metadata.find(u"\u2603") &&
           !metadata.find(u".uno:NoSuchCommand318"));
    std::cout << rows << " records, " << expected.size() << " unique, "
              << names[0].size() << " names, " << names[1].size() << " icons\n";
}

int main()
{
    verify({u".GenericCommands/UserInterface/Commands"});
    verify({u".WriterCommands/UserInterface/Commands"});
    verify({u".CalcCommands/UserInterface/Commands"});
    verify({u".DrawImpressCommands/UserInterface/Commands"});
    assert(!indexed({u".ChartCommands/UserInterface/Commands"}).entries);
}
