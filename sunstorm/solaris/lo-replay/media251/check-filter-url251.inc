// SPDX-License-Identifier: MPL-2.0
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
           E_URL_INDEX251=256, E_TYPE, E_PROVIDER_TYPES };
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
    auto good = cache.package;
    cache.package.set(static_cast<css::container::XNameAccess*>(filters.root.get()), css::uno::UNO_QUERY_THROW);
    try {
        cache.loadURL251();
        assert(false);
    } catch (const css::document::CorruptedFilterConfigurationException&) {}
    assert(!(cache.m_eFillState & URLProbe251::E_URL_INDEX251));
    assert(cache.m_lURLPattern2Types.empty());
    cache.package = good;
    cache.loadURL251();
    const auto retained = __sanitizer_get_current_allocated_bytes() - start;
    const auto openedCount = cache.opens;
    cache.loadTypeNames251();
    cache.loadURL251();
    assert(cache.opens == openedCount && properties() == base && cache.reads == 0);
    for (const auto& entry : cache.m_lTypes) assert(entry.second.pendingType251());
    const auto first = cache.m_lTypes.begin()->first;
    Reference<css::container::XNameAccess> opened(
        cache.package, css::uno::UNO_QUERY_THROW);
    Reference<css::container::XNameAccess> entries(
        opened->getByName(cache.CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
    cache.ensureType251(first, &entries);
    cache.ensureType251(first, nullptr);
    assert(cache.opens == openedCount);
    assert(cache.reads == 1 && !cache.m_lTypes.at(first).pendingType251());
    CacheItemList complete;
    for (const auto& name : types.root->getElementNames())
        complete.emplace(name, readRow(types, name, false));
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
    for (const auto& [ext, expected] : suffixes) {
        std::vector<OUString> found;
        cache.m_lExtensions2Types.each(ext, [&](auto const& key) { found.push_back(key); });
        assert(found == expected);
    }
    std::printf("URL directory %zu bytes, %zu suffixes, %zu patterns, %u selected rows\n",
                retained, suffixes.size(), patterns.size(), cache.reads);
}
