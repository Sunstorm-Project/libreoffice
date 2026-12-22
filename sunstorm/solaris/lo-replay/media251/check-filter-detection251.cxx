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
    void prepareNamed251(EItemType,const OUString&,bool) { std::abort(); }
    void loadDiscovery251() {}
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
    impl_getAllFormatTypes(guard, parsed, desc, lFlatTypes);
    // SORT251
    auto ticks = std::clock()-start;
    assert(lFlatTypes.size() > 60);
    if (std::string_view(label) == "absent")
        assert(std::any_of(lFlatTypes.begin(),lFlatTypes.end(),
                           [](const auto& value){ return value.sType == "help-only"; }));
    std::fprintf(stderr,"query %s %u %u %u %.6f\n",label,cache.calls,ranksCalled,
                 requests-before,1000.0*ticks/CLOCKS_PER_SEC);
    for (auto const& row : lFlatTypes)
        std::printf("%s %s %d%d%d\n",label,OUStringToOString(row.sType,RTL_TEXTENCODING_UTF8).getStr(),
                    row.bMatchByPattern,row.bMatchByExtension,row.bPreselectedByDocumentService);
}
}

int main() {
    // SETUP251
    using namespace filter::config;
    auto& cache = GetTheFilterCache();
    for (auto const& name : filters.root->getElementNames())
        cache.filters.emplace(name,readRow(filters,name,true));
    for (auto const& name : types.root->getElementNames())
        cache.types.emplace(name,readRow(types,name,false));
    assert(cache.filters.size()==243 && cache.types.size()==185);
    const auto writer = u"com.sun.star.text.TextDocument"_ustr;
    const auto calc = u"com.sun.star.sheet.SpreadsheetDocument"_ustr;
    const auto draw = u"com.sun.star.drawing.DrawingDocument"_ustr;
    for (const auto& key : {u"writer8"_ustr,u"calc8"_ustr,u"draw8"_ustr}) {
        cache.urlMatches.clear();
        auto& row=cache.urlMatches.emplace_back();
        row.sType=key;
        row.bMatchByExtension=true;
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
    run("custom",calc,u"file:///x.odt"_ustr,u"deleted"_ustr);
    cache.absent=writer;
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
