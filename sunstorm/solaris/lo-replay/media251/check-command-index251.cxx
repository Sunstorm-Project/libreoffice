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

// Derive the reference from the original sequential catalogs. An explicit
// module entry shadows generic experimental status. The transform lists
// are concatenated, so either catalog can supply the matching URL.
struct Flags
{
    std::optional<bool> experimental;
    unsigned transforms = 0;
};
using FlagMap = std::map<std::u16string, Flags>;
static FlagMap sequentialFlags(Module module)
{
    FlagMap flags;
    const char* p = sequential(module);
    while (*p)
    {
        auto next = [&] {
            std::string_view field(p);
            p += field.size() + 1;
            return field;
        };
        auto key = next();
        auto& flag = flags[std::u16string(key.begin(), key.end())];
        for (unsigned i = 0; i < 6; ++i)
            next(); // five strings and popup
        auto experimental = next();
        if (!flag.experimental.has_value())
            flag.experimental = experimental == "1";
        flag.transforms |= std::stoul(std::string(next())) & 6;
    }
    return flags;
}

static void verifyFlags(Module module)
{
    using Flag = SstCommandCatalog::Flag;
    Module generic{u".GenericCommands/UserInterface/Commands"};
    auto local = indexed(module);
    auto base = indexed(generic);
    local.values = base.values = nullptr;
    auto expected = sequentialFlags(module);
    auto defaults = sequentialFlags(generic);
    for (const auto& [name, flags] : defaults)
    {
        auto& row = expected[name];
        if (!row.experimental.has_value())
            row.experimental = flags.experimental;
        row.transforms |= flags.transforms;
    }
    expected[u".uno:UnknownCommand400"] = {};
    for (const auto& [name, row] : expected)
    {
        for (auto flag : {Flag::Experimental, Flag::Rotate, Flag::Mirror})
        {
            const bool want = flag == Flag::Experimental ? row.experimental.value_or(false)
                                                        : (row.transforms & unsigned(flag)) != 0;
            auto answer = local.flag(name, flag, [&] {
                return base.flag(name, flag, [] { return false; });
            });
            assert(answer && *answer == want);
        }
    }
    std::cout << expected.size() << " merged command flag triples\n";
}

static void verifyFlagPrecedence()
{
    using Flag = SstCommandCatalog::Flag;
    const SstCommandCatalog::Entry entry{0, 0, 2, 0};
    // One bucket and no fingerprint bits. Even a collision compares all bytes.
    const unsigned short order[] = {0, 65535, 4, 5, 0};
    const SstCommandCatalog local{"key", nullptr, &entry, order, 1, 1};
    auto unused = []() -> bool { std::abort(); };
    auto configured = [] { return std::optional<bool>{}; };
    assert(local.flag(u"key", Flag::Experimental, unused) == false);
    assert(local.flag(u"key", Flag::Rotate, unused) == true);
    assert(local.flag(u"key", Flag::Mirror, [] { return true; }) == true);
    assert(!local.flag(u"key", Flag::Mirror, configured).has_value());
    assert(!local.flag(u"other", Flag::Experimental, configured).has_value());
    try
    {
        local.flag(u"other", Flag::Rotate, []() -> bool { throw 1; });
        std::abort();
    }
    catch (int) {}
}

static void verify(Module module)
{
    verifyFlags(module);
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
    const unsigned buckets = catalog.order[0] + 1;
    assert(catalog.order[2] == 3 + buckets);
    assert(catalog.order[2 + buckets] == 3 + buckets + catalog.unique);
    for (unsigned i = 2; i < 2 + buckets; ++i)
    {
        assert(catalog.order[i] <= catalog.order[i + 1]);
        for (unsigned j = catalog.order[i]; j < catalog.order[i + 1]; ++j)
            assert((catalog.order[j] & catalog.order[1]) < catalog.count);
    }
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
        auto check = [&](const std::u16string& text) {
            auto found = metadata.find(text);
            auto it = expected.find(std::string(text.begin(), text.end()));
            assert((it != expected.end()) == (found != nullptr));
            if (found)
                assert(std::string_view(metadata.keys + found->key) == it->first);
        };
        for (std::size_t i = 0; i < query.size(); ++i)
        {
            auto changed = query;
            changed[i] ^= 1;
            check(changed);
            changed[i] = 0;
            assert(!metadata.find(changed));
            check(query.substr(0, i));
        }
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
    assert(!SstCommandCatalog{}.find(u"key"));
    checkSlots();
    verifyFlagPrecedence();
    verify({u".GenericCommands/UserInterface/Commands"});
    verify({u".WriterCommands/UserInterface/Commands"});
    verify({u".CalcCommands/UserInterface/Commands"});
    verify({u".DrawImpressCommands/UserInterface/Commands"});
    assert(!indexed({u".ChartCommands/UserInterface/Commands"}).entries);
}
