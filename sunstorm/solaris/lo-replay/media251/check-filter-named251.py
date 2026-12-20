"""Exercise the generated named-lookup method with instrumented providers."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = (Path(sys.argv[1])/'filter/source/config/cache/filtercache.cxx').read_text()
start = source.index('void FilterCache::prepareNamed251(')
end = source.index('\n}', start) + 2
fixture = r'''
#include <cassert>
#include <map>
#include <string>
#include <stdexcept>
using OUString = std::u16string;
OUString operator""_ustr(const char16_t* s, size_t n){return OUString(s,n);}
namespace osl { struct MutexGuard { explicit MutexGuard(int&) {} }; }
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
       E_READ_ALL, E_READ_UPDATE };
const OUString PROPNAME_ENABLED=u"Enabled", PROPNAME_MEDIATYPE=u"MediaType";
struct CacheItem : std::map<OUString,int> {
    void update(const CacheItem& item){for(auto& [k,v]:item)(*this)[k]=v;}
};
struct FilterCache {
    int m_aMutex=0, m_eFillState=1, opens=0, reads=0;
    bool fail=false, remove=false;
    Provider root, entries;
    std::map<OUString, CacheItem> types, filters;
    FilterCache(){root.child=&entries;}
    auto& impl_getItemList(int type){return type==E_FILTER ? filters : types;}
    Provider* impl_openConfig(int){++opens;return &root;}
    CacheItem impl_loadItem(Ref ref,int type,const OUString& name,int mode){
        assert(ref.p==&entries);
        ++reads;
        assert(mode==(type==E_FILTER ? E_READ_ALL : E_READ_UPDATE));
        if(fail) throw css::uno::Exception(u"failed",nullptr);
        if(remove) types.erase(name);
        CacheItem value;
        value[type==E_FILTER ? PROPNAME_ENABLED : PROPNAME_MEDIATYPE]=42;
        return value;
    }
    void prepareNamed251(EItemType,const OUString&,bool);
};
'''
tests = r'''
int main(){
    OUString n=u"writer8";
    FilterCache c;
    c.types[n][u"Extensions"]=7;
    c.prepareNamed251(E_TYPE,n,false);
    assert(!c.opens);
    c.prepareNamed251(E_TYPE,n,true);
    c.prepareNamed251(E_TYPE,n,true);
    assert(c.reads==1 && c.types.at(n).at(u"Extensions")==7);
    assert(c.types.at(n).at(PROPNAME_MEDIATYPE)==42);
    c.filters[n][u"Legacy"]=1;
    c.prepareNamed251(E_FILTER,n,false);
    c.prepareNamed251(E_FILTER,n,true);
    assert(c.reads==2 && c.filters.at(n).size()==1);
    assert(c.filters.at(n).at(PROPNAME_ENABLED)==42);
    c.entries.exists=false;
    c.filters[u"old"][u"Legacy"]=1;
    c.prepareNamed251(E_FILTER,u"old",true);
    c.prepareNamed251(E_FILTER,u"absent",true);
    assert(c.reads==2 && c.filters.at(u"old").at(u"Legacy")==1);
    assert(!c.filters.count(u"absent"));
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
        assert(d.filters.empty());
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
                    '-x', 'c++', '-', '-o', exe], input=fixture+source[start:end]+tests,
                   text=True, check=True)
    subprocess.run([exe], check=True)
