// SPDX-License-Identifier: MPL-2.0
#include <com/sun/star/beans/NamedValue.hpp>
#include <com/sun/star/document/CorruptedFilterConfigurationException.hpp>
#include <osl/mutex.hxx>
#include <comphelper/sequence.hxx>
using filter::config::CacheItem;
#include <algorithm>
#include <utility>
using filter::config::CacheItemList;
using filter::config::CacheItemRegistration;

// The provider, registration loop, directory and row reader are the
// production implementations. No implicit request for all types is allowed.
struct URLProbe251 {
    // EXTENSION251
    using EFillState = int;
    enum { E_CONTAINS_STANDARD=1, E_CONTAINS_METADATA251=32, E_TYPE_NAMES251=128,
           E_URL_INDEX251=256, E_FACTORY_URL251=512, E_TYPE, E_PROVIDER_TYPES };
    const OUString CFGSET_TYPES = u"Types"_ustr;
    osl::Mutex m_aMutex;
    int m_eFillState = E_CONTAINS_METADATA251;
    unsigned m_typeRevision251 = 0, opens = 0, reads = 0;
    Collection* source = nullptr;
    Reference<css::uno::XInterface> package;
    CacheItemList m_lTypes, m_lFrameLoaders;
    ExtensionIndex251 m_lExtensions2Types;
    CacheItemRegistration m_lURLPattern2Types;
    bool m_typesChanged251 = true;
    void impl_validateAndOptimize() { std::abort(); }
    void load(int flag) { assert(flag == E_CONTAINS_METADATA251); }
    auto impl_openConfig(int kind) {
        assert(kind == E_PROVIDER_TYPES);
        ++opens;
        return package;
    }
    auto impl_standard251(const Reference<css::container::XNameAccess>&, int kind,
                          const OUString& name) {
        assert(kind == E_TYPE);
        ++reads;
        return readRow(*source, name, false);
    }
    auto getItemNames(int kind) {
        assert(kind == E_TYPE);
        std::vector<OUString> result;
        for (auto const& row : m_lTypes) result.push_back(row.first);
        return result;
    }
    // METHODS251
};

int main()
{
    // SETUP251
    URLProbe251 cache;
    cache.source = &types;
    rtl::Reference<RootAccess> root(new RootAccess(components,
        u"/org.openoffice.TypeDetection.Types"_ustr, u"en-US"_ustr, false));
    cache.package.set(static_cast<css::container::XNameAccess*>(root.get()), css::uno::UNO_QUERY_THROW);
    assert(cache.package.is());
    const auto base = properties();
    const auto typeNames = types.root->getElementNames();
    const auto absent = u"no-such-type-251"_ustr;
    assert(typeNames.getLength() == 185);
    assert(cache.hasType251(nullptr) && cache.hasType251(&typeNames[0]));
    assert(!cache.hasType251(&absent) && cache.m_lTypes.empty() && cache.reads == 0);
    const auto start = __sanitizer_get_current_allocated_bytes();
    cache.loadTypeNames251();
    const auto directory = __sanitizer_get_current_allocated_bytes() - start;
    assert(cache.m_lTypes.size() == 185 && cache.reads == 0);
    // The default loader receives every name except ones claimed by a
    // custom loader. Neither branch needs a single type property.
    {
        const auto fallbackName = u"DefaultLoader"_ustr;
        auto names = cache.getItemNames(URLProbe251::E_TYPE);
        auto checkOwner = [&]() {
            cache.assignLoader(fallbackName);
            Sequence<OUString> actual;
            assert(cache.m_lFrameLoaders.at(fallbackName).getValue(PROPNAME_TYPES) >>= actual);
            assert(std::equal(names.begin(), names.end(), actual.begin(), actual.end()));
            assert(cache.reads == 0 && properties() == base);
        };
        checkOwner();
        checkOwner();
        cache.m_lFrameLoaders[u"CustomLoader"_ustr].edit()[PROPNAME_TYPES]
            <<= Sequence<OUString>{names[3], names[3], absent, names.back()};
        names.pop_back();
        names.erase(names.begin()+3);
        checkOwner();
        cache.m_lFrameLoaders.clear();
    }
    // Force a provider failure before publication, then retry on the live set.
    const css::beans::NamedValue ods{PROPNAME_EXTENSIONS,
        css::uno::Any(Sequence<OUString>{u"ods"_ustr})};
    const css::beans::NamedValue clipboard{PROPNAME_CLIPBOARDFORMAT,
        css::uno::Any(u"StarWriter 8"_ustr)};
    const css::beans::NamedValue missingField{PROPNAME_CLIPBOARDFORMAT,
        css::uno::Any(absent)};
    const css::beans::NamedValue multiple{PROPNAME_EXTENSIONS,
        css::uno::Any(Sequence<OUString>{u"ods"_ustr, absent})};
    std::vector<OUString> matched{absent};
    auto good = cache.package;
    cache.package.set(static_cast<css::container::XNameAccess*>(filters.root.get()), css::uno::UNO_QUERY_THROW);
    try {
        cache.matchTypeField251(ods, matched);
        assert(false);
    } catch (const css::document::CorruptedFilterConfigurationException&) {}
    assert(matched.size() == 1 && matched.front() == absent);
    try {
        cache.loadURL251(u"private:factory/swriter"_ustr);
        assert(false);
    } catch (const css::document::CorruptedFilterConfigurationException&) {}
    assert(!(cache.m_eFillState & (URLProbe251::E_URL_INDEX251 | URLProbe251::E_FACTORY_URL251)));
    assert(cache.m_lURLPattern2Types.empty());
    cache.package = good;
    const css::beans::NamedValue mime{PROPNAME_MEDIATYPE,
        css::uno::Any(u"application/vnd.oasis.opendocument.text"_ustr)};
    const css::beans::NamedValue mimeAbsent{PROPNAME_MEDIATYPE, css::uno::Any(absent)};
    auto checkFields = [&] {
        std::vector<std::vector<OUString>> result;
        for (auto const* query : {&ods, &clipboard, &missingField, &multiple, &mime, &mimeAbsent}) {
            assert(cache.matchTypeField251(*query, matched));
            result.push_back(matched);
        }
        assert(!result[0].empty() && result[2].empty() && result[3].empty());
        assert(!result[4].empty() && result[5].empty());
        return result;
    };
    auto coldMatches = checkFields();
    assert(cache.reads == 0 && properties() == base);
    for (const auto& row : cache.m_lTypes) assert(row.second.pendingType251());
    size_t factoryBytes = 0;
    if (std::getenv("SST251_FACTORY_PROBE"))
    {
        cache.loadURL251(u"private:factory/swriter"_ustr);
        factoryBytes = __sanitizer_get_current_allocated_bytes() - start;
        auto opened = cache.opens;
        cache.loadURL251(u"private:factory/scalc"_ustr);
        cache.loadURL251(u"private:factory/sdraw"_ustr);
        assert(cache.opens == opened && cache.reads == 0);
        assert((cache.m_eFillState & URLProbe251::E_FACTORY_URL251) &&
               !(cache.m_eFillState & URLProbe251::E_URL_INDEX251));
        assert(cache.m_lURLPattern2Types.size() == 12);
        cache.m_lExtensions2Types.each(u"ods"_ustr, [](auto const&) { std::abort(); });
        assert(cache.matchTypeField251(ods, matched) && matched == coldMatches[0]);
        std::vector<OUString> order;
        for (const auto& row : cache.m_lURLPattern2Types) order.push_back(row.first);
        auto patterns = cache.m_lURLPattern2Types;
        cache.package.set(static_cast<css::container::XNameAccess*>(filters.root.get()),
                          css::uno::UNO_QUERY_THROW);
        try {
            cache.loadURL251(u"file:///tmp/sheet.ods"_ustr);
            assert(false);
        } catch (const css::document::CorruptedFilterConfigurationException&) {}
        assert(cache.m_lURLPattern2Types == patterns && !(cache.m_eFillState & URLProbe251::E_URL_INDEX251));
        cache.package = good;
        cache.loadURL251(u"private:factory/swriter?slot=21053"_ustr);
        assert(cache.m_lURLPattern2Types == patterns && (cache.m_eFillState & URLProbe251::E_URL_INDEX251));
        assert(!(cache.m_eFillState & URLProbe251::E_FACTORY_URL251));
        auto it = order.begin();
        for (const auto& row : cache.m_lURLPattern2Types) assert(*it++ == row.first);
        std::printf("Factory registration bytes %zu\n", factoryBytes);
        // An explicit empty suffix is a valid match even without a file name.
        URLProbe251::ExtensionIndex251 index;
        CacheItemRegistration custom;
        for (bool preferred : {false, true}) {
            cache.registerURL251(index, custom, preferred ? u"second"_ustr : u"first"_ustr,
                {u"ods"_ustr, OUString(), OUString()}, {u"private:*"_ustr}, preferred, 185, true);
        }
        std::vector<OUString> hits;
        index.each(OUString(), [&](const auto& type){ hits.push_back(type); });
        assert((hits == std::vector<OUString>{u"second"_ustr, u"first"_ustr}));
        assert(custom.at(u"private:*"_ustr) == hits);
        index.each(u"ods"_ustr, [](auto const&) { std::abort(); });
    }
    cache.loadURL251(u"file:///tmp/sheet.ods"_ustr);
    const auto retained = __sanitizer_get_current_allocated_bytes() - start;
    assert(factoryBytes < retained);
    const auto openedCount = cache.opens;
    cache.loadTypeNames251();
    cache.loadURL251(u"private:factory/sdraw"_ustr);
    cache.loadURL251(u"file:///tmp/sheet.ods"_ustr);
    assert(cache.opens == openedCount && properties() == base && cache.reads == 0);
    for (const auto& entry : cache.m_lTypes) assert(entry.second.pendingType251());
    for (auto const* query : {&ods, &multiple})
    {
        assert(cache.matchTypeField251(*query, matched));
        assert(matched == coldMatches[query == &ods ? 0 : 3]);
        assert(cache.opens == openedCount);
    }
    const auto first = cache.m_lTypes.begin()->first;
    cache.ensureType251(first);
    const auto selected = __sanitizer_get_current_allocated_bytes() - start;
    cache.ensureType251(first);
    assert(__sanitizer_get_current_allocated_bytes() - start == selected);
    assert(cache.opens == openedCount + 1);
    assert(cache.reads == 1 && !cache.m_lTypes.at(first).pendingType251());
    assert(checkFields() == coldMatches && cache.reads == 1);
    CacheItemList complete;
    for (const auto& name : types.root->getElementNames())
        complete.emplace(name, readRow(types, name, false));
    size_t index = 0;
    for (auto const* query : {&ods, &clipboard, &missingField, &multiple}) {
        std::vector<OUString> expected;
        for (const auto& name : cache.getItemNames(URLProbe251::E_TYPE))
            if (complete.at(name).matches(std::span(query, 1), true))
                expected.push_back(name);
        assert(expected == coldMatches.at(index++));
    }
    assert(checkFields() == coldMatches);
    // Requesting UIName forces the ordinary layered record reader. Compare
    // MIME matches with that path, independently of the projected fields.
    std::vector<OUString> expectedMedia;
    for (const auto& name : cache.getItemNames(URLProbe251::E_TYPE)) {
        auto fields = types.open(name)->getPropertyValues({PROPNAME_MEDIATYPE, u"UIName"_ustr});
        assert(fields.getLength() == 2);
        if (fields[0] == mime.Value) expectedMedia.push_back(name);
    }
    assert(expectedMedia == coldMatches[4]);
    assert(checkFields() == coldMatches);
    CacheItemRegistration suffixes, patterns;
    for (const auto& [name, row] : complete) {
        auto preferred = row.getUnpackedValueOrDefault(PROPNAME_PREFERRED, false);
        const OUString fields[] = {PROPNAME_EXTENSIONS, PROPNAME_URLPATTERN};
        for (auto const& field : fields) {
            Sequence<OUString> list;
            row.getValue(field) >>= list;
            for (auto const& key : std::as_const(list)) {
                auto& matches = field == PROPNAME_EXTENSIONS ?
                    suffixes[key.toAsciiLowerCase()] : patterns[key];
                if (std::find(matches.begin(), matches.end(), name) == matches.end())
                    matches.insert(preferred ? matches.begin() : matches.end(), name);
            }
        }
    }
    assert(suffixes.size() == 189 && patterns == cache.m_lURLPattern2Types);
    auto actual = cache.m_lURLPattern2Types.begin();
    for (const auto& pair : patterns) assert((actual++)->first == pair.first);
    const auto warmOpens = cache.opens;
    auto checkExact = [&](const Sequence<OUString>& wanted) {
        css::beans::NamedValue query{PROPNAME_EXTENSIONS, css::uno::Any(wanted)};
        std::vector<OUString> expected;
        for (const auto& name : cache.getItemNames(URLProbe251::E_TYPE))
            if (complete.at(name).matches(std::span(&query, 1), true))
                expected.push_back(name);
        assert(cache.matchTypeField251(query, matched));
        assert(matched == expected && cache.opens == warmOpens);
    };
    checkExact({u"MOV"_ustr});
    for (const auto& [ext, expected] : suffixes) {
        checkExact({ext});
        std::vector<OUString> found;
        cache.m_lExtensions2Types.each(ext, [&](auto const& key) { found.push_back(key); });
        assert(found == expected);
    }
    for (const auto& [name, row] : complete) {
        Sequence<OUString> fields;
        row.getValue(PROPNAME_EXTENSIONS) >>= fields;
        if (fields.getLength() > 1)
            checkExact(fields);
    }
    std::printf("Type directory, URL index and first descriptor %zu %zu %zu\n", directory, retained, selected);
    std::printf("URL directory %zu bytes, %zu suffixes, %zu patterns, %u selected rows\n",
                retained, suffixes.size(), patterns.size(), cache.reads);
    // Validate both read-only and editable providers, including denial
    // of property interfaces on sets. Query through XInterface so that
    // the compiler cannot elide the dispatch via a C++ base conversion.
    for (auto group : {&filters, &types})
    {
        Reference<css::uno::XInterface> set(
            static_cast<css::container::XNameAccess*>(group->root.get()), UNO_QUERY_THROW);
        auto selected = group->root->getElementNames()[0];
        Reference<css::uno::XInterface> item(group->root->getByName(selected), UNO_QUERY_THROW);
        for (const auto& object : {set, item})
        {
            Reference<css::container::XNameAccess> named(object, UNO_QUERY_THROW);
            Reference<css::container::XHierarchicalNameAccess> path(object, UNO_QUERY_THROW);
            Reference<css::beans::XMultiPropertySet> many(object, css::uno::UNO_QUERY);
            Reference<css::beans::XPropertySet> single(object, css::uno::UNO_QUERY);
            Reference<css::container::XNameReplace> update(object, css::uno::UNO_QUERY);
            assert(many.is() == (object == item) && single.is() == many.is());
            assert(update.is() == (group == &filters));
            assert(Reference<css::uno::XInterface>(named, UNO_QUERY_THROW) == object);
            assert(Reference<css::uno::XInterface>(path, UNO_QUERY_THROW) == object);
            if (many.is())
            {
                assert(Reference<css::uno::XInterface>(many, UNO_QUERY_THROW) == object);
                assert(Reference<css::uno::XInterface>(single, UNO_QUERY_THROW) == object);
            }
        }
    }
    if (std::getenv("SST251_QUERY_BENCH"))
    {
        Reference<css::uno::XInterface> item(types.root->getByName(first), UNO_QUERY_THROW);
        for (int i = 0; i < 5; ++i)
        {
            auto begin = std::clock();
            for (unsigned j = 0; j < 100000; ++j)
            {
                Reference<XMultiPropertySet> group(item, UNO_QUERY_THROW);
            }
            std::printf("100k property queries %.6f\n",
                        double(std::clock()-begin)/CLOCKS_PER_SEC);
        }
    }
}
