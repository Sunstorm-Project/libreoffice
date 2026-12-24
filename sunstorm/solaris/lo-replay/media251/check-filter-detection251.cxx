// SPDX-License-Identifier: MPL-2.0
// PROVIDER251
#include <com/sun/star/beans/NamedValue.hpp>
#include <com/sun/star/container/NoSuchElementException.hpp>
#include <com/sun/star/util/URL.hpp>
#include <tools/urlobj.hxx>
#include <tools/wldcrd.hxx>
#include <unotools/mediadescriptor.hxx>
#include <o3tl/string_view.hxx>
#include <osl/mutex.hxx>
#include <mutex>
#include <algorithm>

namespace filter::config {
using namespace com::sun::star;
static unsigned ranksCalled;
// RANK251

// Supply the configuration and URL boundaries around the generated methods.
struct FilterCache {
    enum EItemType { E_FILTER, E_TYPE, E_FRAMELOADER };
    enum { E_CONTAINS_STANDARD };
    mutable osl::Mutex m_aMutex;
    CacheItemList filters, types;
    FlatDetection urlMatches;
    OUString absent;
    unsigned calls = 0;
    bool fail = false;
    CacheItemList& impl_getItemList(EItemType type) { return type == E_FILTER ? filters : types; }
    const CacheItemList& impl_getItemList(EItemType type) const { return type == E_FILTER ? filters : types; }
    CacheItemList::iterator impl_loadItemOnDemand(EItemType, const OUString&) {
        throw css::container::NoSuchElementException();
    }
    void load(int) { std::abort(); }
    void ensureType251(const OUString& name) {
        auto row = types.find(name);
        assert(row == types.end() || row->second.lookup(PROPNAME_NAME));
    }
    void prepareNamed251(EItemType,const OUString&,bool) { std::abort(); }
    unsigned discovery = 0;
    Collection* source = nullptr;
    void loadDiscovery251() {
        ++discovery;
        if (source && filters.empty())
            for (const auto& key : source->root->getElementNames())
                filters.emplace(key, readRow(*source, key, true));
    }
    bool impl_isModuleInstalled(const OUString& service) {
        ++calls;
        if (fail) throw css::uno::RuntimeException();
        return absent.isEmpty() || service != absent;
    }
    void detectFlatForURL(const util::URL&, FlatDetection& dst) { dst = urlMatches; }
    // CACHE251
};
FilterCache& GetTheFilterCache() { static FilterCache cache; return cache; }
OUString impl_getTypeFromFilter(std::unique_lock<std::mutex>&, const OUString&);
// DETECTION251
#ifdef SST251_URL_STAGE
// Exercise the generated loop to the detector boundary with first or last
// success, or exhaust the list without accepting a type.
static void checkURL251(const util::URL& parsed, const comphelper::SequenceAsHashMap& desc,
                        const FlatDetection& expected, bool eligible)
{
    auto& cache = GetTheFilterCache();
    auto exercise = [&](size_t accept, bool cancel) {
        FlatDetection lFlatTypes;
        cache.calls = cache.discovery = ranksCalled = 0;
        auto before = requests;
        std::mutex m_aMutex;
        std::unique_lock lock(m_aMutex);
        bool delayed = impl_getAllFormatTypes(lock, parsed, desc, lFlatTypes);
        lock.unlock();
        assert(delayed == eligible);
        if (!delayed)
            return;
        assert(!cache.calls && !cache.discovery);
        // SORT251
        auto first = lFlatTypes.size();
        assert(first && first <= expected.size());
        size_t visited = 0;
        bool m_bCancel = false;
        // LOOP251
            assert(visited < expected.size());
            const auto& ref = expected[visited++];
            assert(ref.sType == flatTypeInfo.sType && ref.rank251 == flatTypeInfo.rank251
                   && ref.bMatchByPattern == flatTypeInfo.bMatchByPattern
                   && ref.bMatchByExtension == flatTypeInfo.bMatchByExtension
                   && ref.bPreselectedByDocumentService == flatTypeInfo.bPreselectedByDocumentService);
            if (visited == accept)
                break;
            m_bCancel = cancel;
        }
        assert(visited == (cancel ? 1 : accept ? accept : expected.size()));
        if (cancel || (accept && accept <= first))
            assert(!cache.discovery && !cache.calls && ranksCalled == first);
        else
            assert(cache.discovery == 1 && cache.calls);
        if (accept == 1)
            std::fprintf(stderr,"url-stage %zu of %zu ranked, %u module calls, %u allocations\n",
                         first, expected.size(), cache.calls, requests-before);
    };
    exercise(1, false);
    if (!eligible) return;
    exercise(0, true);
    exercise(0, false);
    exercise(expected.size(), false);
    cache.fail = true;
    exercise(1, false);
    try { exercise(0, false); std::abort(); }
    catch (const css::uno::RuntimeException&) {}
    cache.fail = false;
    exercise(0, false);
}
#endif

static void run(const char* label, const OUString& service, const OUString& url, const OUString& preferred = {}) {
    auto& cache = GetTheFilterCache();
    comphelper::SequenceAsHashMap desc;
    desc[utl::MediaDescriptor::PROP_DOCUMENTSERVICE] <<= service;
    desc[utl::MediaDescriptor::PROP_TYPENAME] <<= preferred;
    util::URL parsed;
    parsed.Main = parsed.Complete = url;
    std::mutex mutex;
    std::unique_lock guard(mutex);
    FlatDetection lFlatTypes;
    cache.calls = ranksCalled = 0;
    auto before = requests;
    auto start = std::clock();
#ifdef SST251_URL_STAGE
    bool delayed = impl_getAllFormatTypes(guard, parsed, desc, lFlatTypes);
    prioritize251(lFlatTypes);
    if (delayed) {
        FlatDetection rest = lFlatTypes;
        remainingCandidates251(rest);
        lFlatTypes.insert(lFlatTypes.end(), rest.begin(), rest.end());
    }
#else
    impl_getAllFormatTypes(guard, parsed, desc, lFlatTypes);
    // SORT251
#endif
    auto ticks = std::clock()-start;
    assert(lFlatTypes.size() > 60);
    if (std::string_view(label) == "absent")
        assert(std::any_of(lFlatTypes.begin(),lFlatTypes.end(),
                           [](const auto& value){ return value.sType == "help-only"; }));
    std::fprintf(stderr,"query %s %u %u %u %.6f\n",label,cache.calls,ranksCalled,
                 requests-before,1000.0*ticks/CLOCKS_PER_SEC);
#ifdef SST251_URL_STAGE
    if (cache.fail) std::abort();
    checkURL251(parsed, desc, lFlatTypes, service.isEmpty() && !cache.urlMatches.empty()
                && (preferred.isEmpty() || std::any_of(cache.urlMatches.begin(), cache.urlMatches.end(),
                    [&](const auto& match) { return match.sType == preferred; })));
#endif
    for (auto const& row : lFlatTypes)
        std::printf("%s %s %d%d%d\n",label,OUStringToOString(row.sType,RTL_TEXTENCODING_UTF8).getStr(),
                    row.bMatchByPattern,row.bMatchByExtension,row.bPreselectedByDocumentService);
}
}

int main() {
    // SETUP251
    using namespace filter::config;
    auto& cache = GetTheFilterCache();
    for (auto const& name : types.root->getElementNames())
        cache.types.emplace(name,readRow(types,name,false));
#ifdef SST251_URL_STAGE
    cache.source = &filters;
    {
        // Populate only the type index before probing the three URLs.
        std::mutex mutex;
        std::unique_lock lock(mutex);
        comphelper::SequenceAsHashMap desc;
        FlatDetection candidates;
        for (const auto& key : {u"writer8"_ustr,u"calc8"_ustr,u"draw8"_ustr}) {
            util::URL url;
            url.Main = url.Complete = key == "writer8" ? u"file:///a.odt"_ustr
                : key == "calc8" ? u"file:///b.ods"_ustr : u"file:///c.odg"_ustr;
            cache.urlMatches.clear();
            auto& match = cache.urlMatches.emplace_back();
            match.sType = key;
            match.bMatchByExtension = true;
            desc[utl::MediaDescriptor::PROP_TYPENAME] <<= OUString();
            assert(impl_getAllFormatTypes(lock, url, desc, candidates));
            assert(candidates.size()==1 && candidates.front().sType==key);
            desc[utl::MediaDescriptor::PROP_TYPENAME] <<= key;
            assert(impl_getAllFormatTypes(lock, url, desc, candidates));
            assert(candidates.size()==1 && candidates.front().sType==key);
            assert(!cache.calls && !cache.discovery && cache.filters.empty());
        }
        auto initial = requests;
        auto bytes = __sanitizer_get_current_allocated_bytes();
        cache.loadDiscovery251();
        auto retained = __sanitizer_get_current_allocated_bytes();
        auto count = requests;
        assert(cache.filters.size()==243 && retained>bytes && count>initial);
        cache.loadDiscovery251();
        assert(requests==count && __sanitizer_get_current_allocated_bytes()==retained);
        std::fprintf(stderr, "deferred rows %zu requests %u retained %zu\n",
                     cache.filters.size(), count-initial, retained-bytes);
    }
    cache.source = nullptr;
#else
    for (auto const& name : filters.root->getElementNames())
        cache.filters.emplace(name,readRow(filters,name,true));
#endif
    assert(cache.filters.size()==243 && cache.types.size()==185);
    const auto writer = u"com.sun.star.text.TextDocument"_ustr;
    const auto calc = u"com.sun.star.sheet.SpreadsheetDocument"_ustr;
    const auto draw = u"com.sun.star.drawing.DrawingDocument"_ustr;
    for (const auto& key : {u"writer8"_ustr,u"calc8"_ustr,u"draw8"_ustr}) {
        cache.urlMatches.clear();
        auto& row=cache.urlMatches.emplace_back();
        row.sType=key;
        row.bMatchByExtension=true;
        run("unselected", {}, u"file:///a"_ustr);
        run("preferred", {}, u"file:///a"_ustr, key);
        run("different", {}, u"file:///a"_ustr, key == "writer8" ? u"calc8"_ustr : u"writer8"_ustr);
        if (key=="writer8") run("writer",writer,u"file:///a.ODT"_ustr);
        if (key=="calc8") run("calc",calc,u"file:///b.ods"_ustr,key);
        if (key=="draw8") run("draw",draw,u"file:///c.odg"_ustr);
    }
    for (const auto& key : {u"custom"_ustr,u"deleted"_ustr,u"writer8"_ustr}) {
        for (const auto& svc : {writer,calc}) {
            CacheItem extra;
            extra[PROPNAME_DOCUMENTSERVICE] <<= svc;
            extra[PROPNAME_TYPE] <<= key;
            cache.filters[key+svc]=std::move(extra);
        }
    }
    CacheItem help;
    help[PROPNAME_DOCUMENTSERVICE] <<= writer;
    help[PROPNAME_TYPE] <<= u"help-only"_ustr;
    cache.filters[u"writer_web_HTML_help"_ustr]=std::move(help);
    cache.types[u"custom"_ustr] = cache.types.at(u"writer8"_ustr);
    cache.urlMatches.clear();
    for (auto key : {u"custom"_ustr,u"urlOnly"_ustr,u"writer8"_ustr}) {
        auto& a=cache.urlMatches.emplace_back();
        a.sType=key;
        a.bMatchByPattern=true;
        auto& b=cache.urlMatches.emplace_back();
        b.sType=key;
        b.bMatchByExtension=true;
    }
    run("overlap", {}, u"file:///x.odt"_ustr);
    run("custom",calc,u"file:///x.odt"_ustr,u"deleted"_ustr);
    cache.absent=writer;
    run("unavailable", {}, u"file:///x.odt"_ustr);
    run("absent",writer,u"file:///x.ods"_ustr);
    cache.absent.clear();
    cache.fail=true;
    try { run("failure",calc,u"private:stream"_ustr); std::abort(); }
    catch (const css::uno::RuntimeException&) {}
    cache.fail=false;
    run("restored",writer,u"file:///x.ods"_ustr);
    cache.urlMatches.clear();
    run("stream",{},u"private:stream"_ustr);
}
