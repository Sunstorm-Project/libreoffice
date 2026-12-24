"""Exercise the generated named-lookup method with instrumented providers."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = (Path(sys.argv[1])/'filter/source/config/cache/filtercache.cxx').read_text()

def method(name):
    result = 'bool' if name == 'loadMatching251' else 'void'
    start = source.index(result + ' FilterCache::' + name + '(')
    return source[start:source.index('\n}', start) + 2]


methods = '\n'.join(method(n) for n in ('load', 'impl_load', 'loadDiscovery251', 'loadMatching251', 'prepareNamed251'))
load_set = method('impl_loadSet')
begin = load_set.index('        CacheItemList::iterator pItem')
skip = load_set[begin:load_set.index('        switch(eOption)', begin)]
fields = source.split('m_aStandardProps[E_READ_STANDARD] =', 1)[1].split(';', 1)[0]
if fields.split('{', 1)[1].split('}', 1)[0].replace(',', ' ').split() != [
        'PROPNAME_TYPE', 'PROPNAME_FILTERSERVICE', 'PROPNAME_DOCUMENTSERVICE', 'PROPNAME_FLAGS']:
    raise ValueError('filter projection must match discovery queries and end in flags')
fixture = r'''
#include <cassert>
#include <vector>
#include <algorithm>
#include <span>
#include <map>
#include <string>
#include <stdexcept>
using OUString = std::u16string;
OUString operator""_ustr(const char16_t* s, size_t n){return OUString(s,n);}
namespace osl { struct MutexGuard { explicit MutexGuard(int&) {} }; }
namespace css::beans { struct NamedValue {OUString Name;}; }
namespace css::uno {
struct XInterface {};
struct Exception {
    std::string Message = "provider error";
    Exception(OUString, void*) {}
};
constexpr int UNO_QUERY_THROW = 0;
template<class T> struct Reference {
    T* p;
    Reference():p(nullptr){}
    Reference(T* value,int):p(value){if(!p) throw Exception(u"missing",nullptr);}
    T* operator->() const {return p;}
};
}
namespace css::document {
struct CorruptedFilterConfigurationException {
    CorruptedFilterConfigurationException(OUString, css::uno::Reference<css::uno::XInterface>,OUString){}
    CorruptedFilterConfigurationException(std::string, css::uno::Reference<css::uno::XInterface>,std::string){}
};
}
namespace css::container {
struct XNameAccess {
    XNameAccess* child = nullptr;
    int count = 0;
    bool exists = true, empty = false;
    XNameAccess* getByName(int){++count;return child;}
    bool hasElements(){return !empty;}
    bool hasByName(const OUString&){return exists;}
};
}
using Provider = css::container::XNameAccess;
using Ref = css::uno::Reference<Provider>;
using EItemType = int;
enum { E_TYPE, E_FILTER, E_CONTAINS_FILTERS=4, E_CONTAINS_TYPES=2,
       E_PROVIDER_FILTERS=5, E_PROVIDER_TYPES, CFGSET_FILTERS, CFGSET_TYPES,
       E_READ_ALL, E_READ_UPDATE, E_READ_STANDARD };
constexpr int E_CONTAINS_DISCOVERY251=64;
const OUString PROPNAME_NAME=u"Name";
const OUString PROPNAME_ENABLED=u"Enabled", PROPNAME_MEDIATYPE=u"MediaType";
struct CacheItem : std::map<OUString,int> {
    using std::map<OUString,int>::operator=;
    bool pendingType251() const { return empty(); }
    const int* lookup(const OUString& k) const {
        auto it=find(k);
        return it==end()?nullptr:&it->second;
    }
    void update(const CacheItem& item){for(auto& [k,v]:item)(*this)[k]=v;}
};
#define SAL_INFO(a,b) ((void)0)
using sal_Int32 = int;
using EFillState = int;
enum { E_CONTAINS_METADATA251=32, E_CONTAINS_STANDARD=1, E_CONTAINS_NOTHING=0,
       E_CONTAINS_FRAMELOADERS=8, E_CONTAINS_CONTENTHANDLERS=16,
       E_FRAMELOADER, E_CONTENTHANDLER, E_PROVIDER_OTHERS,
       CFGDIRECTKEY_OFFICELOCALE, DEFAULT_OFFICELOCALE };
struct Locale {
    bool isEmpty() const {return false;}
    void operator=(int){}
};
struct Config { void operator>>=(Locale&){} };
struct FilterCache {
    Locale m_sActLocale;
    int m_lTypes=0, filterSets=0, m_lFrameLoaders=0, m_lContentHandlers=0;
    int metadata=0, standard=0, optional=0, full=0, validations=0;
    bool invalid=false;
    Config impl_getDirectCFGValue(int){return {};}
    void impl_readOldFormat(){++metadata;}
    void impl_loadSet(Ref,int type,int mode,int* count){
        ++*count;
        if(type==E_TYPE){
            if(mode==E_READ_STANDARD) ++standard;
            else if(mode==E_READ_UPDATE) ++optional;
            else if(mode==E_READ_ALL) ++full;
            else assert(false);
        }
    }
    using CacheItemList = std::map<OUString,CacheItem>;
    CacheItemList m_lFilters;
    void loadDiscovery251();
    unsigned directories=0;
    void loadTypeNames251(){
        if (!(m_eFillState & (E_CONTAINS_STANDARD | 128))){
            load(E_CONTAINS_METADATA251);
            ++directories;
            m_eFillState |= 128;
        }
    }
    void invalidateTypes251(){++invalidations;}
    unsigned invalidations=0;
    bool loadMatching251(EItemType, std::span<const css::beans::NamedValue>);
    using Fields = std::map<int,std::vector<OUString>>;
    Fields m_aStandardProps{{E_READ_STANDARD,{u"Type",u"FilterService",u"DocumentService",u"Flags"}}};
    Fields m_aTypeProps{{E_READ_STANDARD,{u"PreferredFilter",u"DetectService",u"URLPattern",
                                        u"Extensions",u"Preferred",u"ClipboardFormat"}}};
    void impl_loadSet(Ref,int eType,int eOption,CacheItemList* pCache){
        ++filterSets;
        if(entries.empty) return;
        for (OUString rItem : {u"writer8",u"calc8",u"draw8"}){
            PROJECT_SKIP
            if(eOption==E_READ_STANDARD)
                (*pCache)[rItem]={{u"Type",1}};
            else {
                assert(eOption==E_READ_ALL);
                (*pCache)[rItem]={{PROPNAME_NAME,1},{PROPNAME_ENABLED,42}};
            }
        }
    }
    void impl_validateAndOptimize(){++validations;if(invalid) throw std::runtime_error("bad");}
    void load(EFillState);
    void impl_load(EFillState);
    int m_aMutex=0, m_eFillState=1, opens=0, reads=0;
    bool fail=false, remove=false;
    Provider root, entries;
    std::map<OUString, CacheItem> types;
    FilterCache(){root.child=&entries;}
    auto& impl_getItemList(int type){return type==E_FILTER ? m_lFilters : types;}
    Provider* impl_openConfig(int){++opens;return &root;}
    CacheItem impl_loadItem(Ref ref,int type,const OUString& name,int mode){
        assert(ref.p==&entries);
        ++reads;
        assert(mode==((type==E_FILTER || types.at(name).empty()) ? E_READ_ALL : E_READ_UPDATE));
        if(fail) throw css::uno::Exception(u"failed",nullptr);
        if(remove) types.erase(name);
        CacheItem value;
        if(mode==E_READ_ALL) value[PROPNAME_NAME]=1;
        if(type==E_TYPE && mode==E_READ_ALL) value[u"Extensions"]=9;
        value[type==E_FILTER ? PROPNAME_ENABLED : PROPNAME_MEDIATYPE]=42;
        return value;
    }
    void prepareNamed251(EItemType,const OUString&,bool);
};
'''
fixture = fixture.replace('PROJECT_SKIP', skip)
tests = r'''
int main(){
    OUString n=u"writer8";
    FilterCache cold;
    cold.m_eFillState=0;
    cold.load(E_CONTAINS_METADATA251);
    cold.load(E_CONTAINS_METADATA251);
    assert(cold.metadata==1 && !cold.opens && !cold.validations);
    cold.prepareNamed251(E_FILTER,n,true);
    cold.prepareNamed251(E_FILTER,n,true);
    assert(cold.reads==1 && cold.opens==1 && !cold.m_lTypes && !cold.filterSets);
    cold.load(E_CONTAINS_TYPES);
    cold.load(E_CONTAINS_STANDARD);
    cold.load(E_CONTAINS_TYPES);
    assert(cold.full==1 && cold.m_lTypes==1 && cold.validations==1 && cold.invalidations==1);
    cold.load(E_CONTAINS_FILTERS);
    cold.load(E_CONTAINS_FILTERS);
    assert(cold.m_lTypes==1 && cold.filterSets==1 && cold.metadata==1);
    cold.loadDiscovery251();
    assert(cold.filterSets==1);
    FilterCache search;
    search.m_eFillState=0;
    using css::beans::NamedValue;
    NamedValue byModule[]={{u"DocumentService"}};
    NamedValue byType[]={{u"DocumentService"},{u"Type"},{u"Flags"}};
    NamedValue byName[]={{u"Name"}};
    NamedValue extra[]={{u"Type"},{u"UIName"}};
    NamedValue extension[]={{u"Extensions"}};
    assert(!search.loadMatching251(E_FILTER,extra));
    assert(!search.loadMatching251(E_FILTER,byName));
    assert(!search.loadMatching251(E_FRAMELOADER,{}));
    assert(!search.opens);
    assert(search.loadMatching251(E_FILTER,byModule));
    assert(search.loadMatching251(E_FILTER,byType));
    assert(search.filterSets==1 && !search.m_lTypes);
    assert(search.loadMatching251(E_TYPE,extension));
    assert(search.loadMatching251(E_TYPE,byName));
    assert(search.standard==1 && !search.full && !search.optional);
    FilterCache list;
    list.m_eFillState=0;
    list.prepareNamed251(E_FILTER,n,true);
    list.loadDiscovery251();
    list.loadDiscovery251();
    assert(list.filterSets==1 && !list.m_lTypes && list.m_lFilters.size()==3);
    assert(list.m_lFilters.at(n).count(PROPNAME_ENABLED));
    list.prepareNamed251(E_FILTER,u"calc8",false);
    assert(list.reads==1 && !list.m_lFilters.at(u"calc8").count(PROPNAME_ENABLED));
    list.prepareNamed251(E_FILTER,u"calc8",true);
    list.prepareNamed251(E_FILTER,u"calc8",true);
    assert(list.reads==2 && list.m_lFilters.at(u"calc8").count(PROPNAME_ENABLED));
    list.entries.exists=false;
    list.prepareNamed251(E_FILTER,u"draw8",true);
    assert(!list.m_lFilters.count(u"draw8"));
    list.entries.exists=true;
    list.load(E_CONTAINS_FILTERS);
    assert(list.filterSets==2 && list.m_lFilters.at(u"draw8").count(PROPNAME_ENABLED));
    FilterCache broken;
    broken.entries.empty=true;
    try {broken.loadDiscovery251();assert(false);}
    catch(const css::document::CorruptedFilterConfigurationException&){}
    broken.entries.empty=false;
    broken.loadDiscovery251();
    assert(broken.filterSets==2 && broken.m_lFilters.size()==3);
    FilterCache warm;
    warm.m_eFillState=0;
    warm.load(E_CONTAINS_STANDARD);
    warm.load(E_CONTAINS_TYPES);
    assert(warm.standard==1 && warm.optional==1 && !warm.full);
    FilterCache retry;
    retry.m_eFillState=0;
    retry.invalid=true;
    for(int i=0;i<2;++i){
        try {retry.load(E_CONTAINS_FRAMELOADERS);assert(false);}
        catch(const std::runtime_error&){}
        assert(retry.m_eFillState==(E_CONTAINS_METADATA251|128));
    }
    retry.invalid=false;
    retry.load(E_CONTAINS_FRAMELOADERS);
    assert(!retry.standard && retry.m_lFrameLoaders==3 && retry.metadata==1);
    assert(retry.directories==1 && retry.validations==3);
    for (int first : {E_CONTAINS_CONTENTHANDLERS,E_CONTAINS_FRAMELOADERS}) {
        FilterCache routes;
        routes.m_eFillState=0;
        routes.load(first);
        assert(routes.directories==unsigned(first==E_CONTAINS_FRAMELOADERS));
        for (int pass=0;pass<2;++pass) {
            routes.load(E_CONTAINS_CONTENTHANDLERS);
            routes.load(E_CONTAINS_FRAMELOADERS);
            routes.load(E_CONTAINS_FILTERS);
            assert(routes.loadMatching251(E_TYPE,{}));
        }
        assert(routes.m_lFrameLoaders==1 && routes.m_lContentHandlers==1);
        assert(routes.filterSets==1 && routes.directories==1 && !routes.m_lTypes);
        assert(routes.validations==1 && routes.metadata==1);
        routes.load(E_CONTAINS_TYPES);
        assert(routes.full==1 && routes.m_lTypes==1 && routes.validations==2);
    }
    FilterCache missing;
    missing.m_eFillState=0;
    missing.entries.empty=true;
    try {missing.load(E_CONTAINS_FILTERS);assert(false);}
    catch(const css::document::CorruptedFilterConfigurationException&){}
    assert(missing.m_eFillState==E_CONTAINS_METADATA251 && !missing.directories);
    missing.entries.empty=false;
    missing.load(E_CONTAINS_FILTERS);
    assert(missing.filterSets==2 && !missing.m_lTypes && !missing.validations);
    FilterCache coldDescriptor;
    coldDescriptor.types.try_emplace(n);
    coldDescriptor.fail=true;
    try {coldDescriptor.prepareNamed251(E_TYPE,n,true);assert(false);}
    catch(const css::document::CorruptedFilterConfigurationException&){}
    assert(coldDescriptor.types.at(n).pendingType251());
    coldDescriptor.fail=false;
    coldDescriptor.prepareNamed251(E_TYPE,n,true);
    coldDescriptor.prepareNamed251(E_TYPE,n,true);
    assert(coldDescriptor.reads==2 && coldDescriptor.types.at(n).at(u"Extensions")==9);
    assert(coldDescriptor.types.at(n).at(PROPNAME_MEDIATYPE)==42);
    FilterCache c;
    c.types[n][u"Extensions"]=7;
    c.prepareNamed251(E_TYPE,n,false);
    assert(!c.opens);
    c.prepareNamed251(E_TYPE,n,true);
    c.prepareNamed251(E_TYPE,n,true);
    assert(c.reads==1 && c.types.at(n).at(u"Extensions")==7);
    assert(c.types.at(n).at(PROPNAME_MEDIATYPE)==42);
    c.m_lFilters[n][u"Legacy"]=1;
    c.prepareNamed251(E_FILTER,n,false);
    c.prepareNamed251(E_FILTER,n,true);
    assert(c.reads==2 && c.m_lFilters.at(n).size()==2);
    assert(c.m_lFilters.at(n).at(PROPNAME_ENABLED)==42);
    c.entries.exists=false;
    c.m_lFilters[u"old"][u"Legacy"]=1;
    c.m_lFilters[u"old"][PROPNAME_NAME]=1;
    c.prepareNamed251(E_FILTER,u"old",true);
    c.prepareNamed251(E_FILTER,u"absent",true);
    assert(c.reads==2 && c.m_lFilters.at(u"old").at(u"Legacy")==1);
    assert(!c.m_lFilters.count(u"absent"));
    c.m_eFillState=7;
    int opens=c.opens;
    c.prepareNamed251(E_FILTER,u"new",true);
    c.prepareNamed251(E_TYPE,u"new",true);
    assert(c.opens==opens);
    for(int scenario=0;scenario<3;++scenario){
        FilterCache d;
        d.root.child=scenario==0 ? nullptr : &d.entries;
        d.entries.empty=scenario==1;
        d.fail=scenario==2;
        try {d.prepareNamed251(E_FILTER,n,true);assert(false);}
        catch(const css::document::CorruptedFilterConfigurationException&){}
        assert(d.m_lFilters.empty());
    }
    FilterCache e;
    e.types[n][u"Extensions"]=1;
    e.remove=true;
    e.prepareNamed251(E_TYPE,n,true);
    assert(e.types.empty());
}
'''
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'named'
    subprocess.run(['g++', '-std=c++20', '-fsanitize=address,undefined', '-no-pie',
                    '-x', 'c++', '-', '-o', exe], input=fixture+methods+tests,
                   text=True, check=True)
    subprocess.run([exe], check=True)
