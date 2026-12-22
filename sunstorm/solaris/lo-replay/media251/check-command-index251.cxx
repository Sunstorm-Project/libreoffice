// SPDX-License-Identifier: MPL-2.0
// Host-side differential test. Use both catalogs from the same installation.
#include "command-index251.hxx"
#include <cassert>
#include <cstring>
#include <iostream>
#include <map>
#include <memory>
#include <cstdlib>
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
struct Sequence : Names
{
    using Names::Names;
    int getLength() const { return static_cast<int>(size()); }
    auto getArray() { return data(); }
};

// Exercise eviction, failure and retry while callers hold old results.
static void checkSlots()
{
    struct Result
    {
        unsigned id;
    };
    SstCommandCatalog::Recent<std::shared_ptr<Result>> cache;
    SstCommandCatalog::Entry entries[256]{};
    std::weak_ptr<Result> retained[256];
    std::shared_ptr<Result> held;
    for (unsigned i = 0; i < 256; ++i)
    {
        entries[i].key = static_cast<unsigned short>(i);
        auto value = cache.get(entries[i], [i] { return std::make_shared<Result>(Result{i}); });
        retained[i] = value;
        if (!i)
            held = value;
        assert(value->id == i);
        assert(value == cache.get(entries[i], []() -> std::shared_ptr<Result> { std::abort(); }));
    }
    assert(held->id == 0);
    held.reset();
    unsigned live = 0;
    for (const auto& p : retained)
        live += !p.expired();
    assert(live == 16);
    // Exactly the same key offset also occurs in other command tables.
    auto other = entries[255];
    try
    {
        cache.get(other, []() -> std::shared_ptr<Result> { throw 1; });
        std::abort();
    }
    catch (int) {}
    assert(!retained[255].expired());
    auto again = cache.get(other, [] { return std::make_shared<Result>(Result{256}); });
    assert(again->id == 256 && retained[255].expired());
}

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
        for (const auto& extra : {Sequence{}, Sequence{"first", "last", "first"}})
        {
            Names combined = actual;
            combined.insert(combined.end(), extra.begin(), extra.end());
            unsigned calls = 0;
            auto result = metadata.names(mask, extra, [&](auto key) { ++calls; return key; });
            assert(calls == actual.size() && result == combined);
        }
    }
    SstCommandCatalog::Recent<Info> recent;
    for (const auto& [key, original] : expected)
    {
        std::u16string query(key.begin(), key.end());
        const auto* entry = metadata.find(query);
        assert(entry && entry == catalog.find(query));
        unsigned decodes = 0;
        auto build = [&] {
            ++decodes;
            Info got{};
            catalog.decode(*entry, got, [](auto s) { return s; });
            return got;
        };
        assert(recent.get(*entry, build) == original);
        assert(recent.get(*entry, build) == original && decodes == 1);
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
    checkSlots();
    verify({u".GenericCommands/UserInterface/Commands"});
    verify({u".WriterCommands/UserInterface/Commands"});
    verify({u".CalcCommands/UserInterface/Commands"});
    verify({u".DrawImpressCommands/UserInterface/Commands"});
    assert(!indexed({u".ChartCommands/UserInterface/Commands"}).entries);
}
