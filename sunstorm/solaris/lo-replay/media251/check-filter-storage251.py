"""Compare generated discovery loops to upstream with a counted provider."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here.parent/'filter-storage.py'))

support = r'''
#include <cassert>
#include <any>
#include <string>
#include <vector>
#include <mutex>
#include <map>
#include <iostream>
using sal_Int32 = int;
struct OUString : std::string {
    using std::string::string;
    bool isEmpty() const { return empty(); }
};
namespace css::uno { using Any=std::any; struct Exception {}; struct RuntimeException:Exception {}; }
namespace osl { using MutexGuard=std::lock_guard<std::mutex>; }
const OUString QUERY_CONSTVALUE_ALL="all", PROPNAME_DOCUMENTSERVICE="service", PROPNAME_FLAGS="flags";
int copies;
struct CacheItem {
    std::map<OUString,std::any> props;
    CacheItem()=default;
    CacheItem(const CacheItem& item):props(item.props){ ++copies; }
    std::any getValue(const OUString& k) const {
        return props.count(k)?props.at(k):std::any();
    }
    template<class T> T getUnpackedValueOrDefault(const OUString& k,T def) const {
        auto a=getValue(k);
        auto p=std::any_cast<T>(&a);
        return p?*p:def;
    }
};
struct FilterCache {
    enum EItemType { E_FILTER, E_TYPE };
    std::mutex m_aMutex;
    CacheItem item;
    bool fatal=false;
    int visits=0;
    std::vector<OUString> getItemNames(EItemType) {return {"one","absent","two","wrong","three"};}
    CacheItem& impl_getItem(EItemType,const OUString& n) {
        ++visits;
        if(fatal) throw css::uno::RuntimeException();
        if(n=="absent") throw css::uno::Exception();
        item.props.clear();
        if(n=="wrong") item.props["flags"]=OUString("bad");
        else {
            item.props["flags"]=(n=="two"?2:3);
            item.props["service"]=OUString(n=="two"?"Calc":"Writer");
        }
        return item;
    }
    CacheItem getItem(EItemType t,const OUString& n) {return impl_getItem(t,n);}
'''
main = r'''
int main(){
    FilterCache cache;
    assert(!cache.visits);
    for(auto s:{"","all","Writer","Calc","Draw"})
      for(int i=-1;i<=4;++i)
        for(int e=-1;e<=4;++e){
            auto a=oldQuery(&cache,s,i,e);
            int count=copies;
            auto b=newQuery(&cache,s,i,e);
            assert(a==b && count==copies);
        }
    assert(copies==720 && cache.visits==1800);
    cache.checkFilter251("one");
    auto s=cache.itemValue251(FilterCache::E_FILTER,"one","service");
    cache.checkFilter251("two");
    assert(std::any_cast<OUString>(s)=="Writer");
    try {cache.checkFilter251("absent");assert(false);} catch(const css::uno::Exception&){}
    cache.fatal=true;
    try {newQuery(&cache,"",0,0);assert(false);} catch(const css::uno::RuntimeException&){}
    cache.fatal=false;
    assert(cache.filterFlags251("one")==3);
    std::cout<<"180 queries matched, 720 full descriptor copies eliminated in fixture\n";
}
'''


def query(text, name):
    start=text.index('    std::vector<OUString> lFilterNames = pCache->getItemNames')
    end=text.index('\n}',start)
    return ('std::vector<OUString> '+name+'(FilterCache* pCache,OUString sDocumentService,'
            'int nIFlags,int nEFlags){std::mutex m; std::unique_lock aLock(m);\n'
            +text[start:end]+'\n}\n')


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    folder=root/ops['folder']
    folder.mkdir(parents=True)
    for file in ops['files']:
        (folder/file).write_bytes(subprocess.check_output(
            ['git','show','HEAD:'+str(ops['folder']/file)],cwd=here))
    original=query((folder/'filterfactory.cxx').read_text(),'oldQuery')
    ops['adapt'](root)
    header, cache, factory, detect=[(folder/file).read_text() for file in ops['files']]
    assert detect.count('.getItem(')==1 and factory.count('.getItem(')==1
    decl=header[header.index('        css::uno::Any itemValue251'):header.index('void checkFilter251(const OUString& name);')+len('void checkFilter251(const OUString& name);')]
    impl=cache[cache.index('css::uno::Any FilterCache::itemValue251'):cache.index('CacheItem& FilterCache::impl_getItem(')]
    program=support+decl+'\n};\n'+impl+original+query(factory,'newQuery')+main
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',root/'test'],
                   input=program,text=True,check=True)
    subprocess.run([root/'test'],check=True)
