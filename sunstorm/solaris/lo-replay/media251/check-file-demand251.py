# SPDX-License-Identifier: MPL-2.0
"""Check UCP demand boundaries and exercise generated initialization with racing callers."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
src = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as temp:
    out = Path(temp)/'file'
    runpy.run_path(str(here/'file-properties251.py'))['overlay'](src,out)
    b = (out/'filtask.cxx').read_text()
    bc = (out/'bc.cxx').read_text()


def method(text, signature):
    start = text.index(signature)
    return text[start:text.index('\n}',start)+2]


prior = (src/'filtask.cxx').read_text()
ctor = method(prior,'TaskManager::TaskManager(')
assert 'Store::create(' in ctor and ctor.count('m_aDefaultProperties.insert(')==15
assert (src/'bc.cxx').read_text().count('->insertDefaultProperties(')==2
assert 'insertDefaultProperties(' not in bc and bc.count('->registerNotifier(')==2
assert 'm_sCommandInfo' not in method(b,'TaskManager::TaskManager(')
assert method(b,'TaskManager::info_c(').count('/* Name')==9
assert b.count('prepareProperties251();')==9
for name in ('TaskManager','startTask','registerNotifier','open','page','ls'):
    body = method(b,'TaskManager::'+name+'(')
    for word in ('Store::create(', 'prepareProperties251(', 'insertDefaultProperties('):
        assert word not in body
for name in ('info_p','associate','deassociate','getv','setv','copy','move','remove'):
    body = method(b,'TaskManager::'+name+'(')
    assert body.split('\n{\n',1)[1].startswith('    prepareProperties251();')
    if name in ('info_p','associate','deassociate','getv','setv'):
        assert 'propertiesFor251(aGuard, aUnqPath)' in body
assert 'refresh251 = true' in method(b,'TaskManager::registerNotifier(')
assert method(b,'TaskManager::insertDefaultProperties(').count('refresh251 = false')==2
prepare = method(b,'void TaskManager::prepareProperties251()')
schema = prepare[prepare.index('    // Title'):prepare.index('    m_aDefaultProperties =')]
assert schema.rstrip()==ctor[ctor.index('    // Title'):ctor.index('    if(bWithConfig)')].replace('m_aDefaultProperties.insert(', 'schema.insert(').rstrip()
code = r"""
#include <atomic>
#include <cassert>
#include <mutex>
#include <thread>
#include <vector>
#include <map>
using OUString=int;
constexpr const char16_t* operator""_ustr(const char16_t* s,std::size_t){return s;}
using XPropertySetRegistry=int;
namespace uno {
struct RuntimeException {explicit RuntimeException(const char16_t*) {}};
template<class T> struct Reference {
    int value=0;
    void operator=(int n){value=n;}
    bool is() const {return value!=0;}
};
}
namespace ucb {
struct Store {
    static inline std::atomic<int> calls=0;
    static inline int error=0;
    static Store* create(int context) {
        assert(context==42);
        ++calls;
        if(error==1)throw 1;
        static Store s;
        return &s;
    }
    int createPropertySetRegistry(int){return error==3?0:81;}
};
}
struct TaskManager {
    int m_xContext=42;
    std::atomic<bool> propertiesReady251{false};
    std::mutex m_aMutex;
    bool withConfig251=true,fail=false;
    int builds=0,reads=0;
    using PropertySet=std::vector<int>;
    PropertySet m_aDefaultProperties;
    uno::Reference<int> m_xFileRegistry;
    void prepareProperties251();
    struct Data {bool refresh251=true;PropertySet properties;};
    using ContentMap=std::map<int,Data>;
    ContentMap m_aContent;
    ContentMap::iterator propertiesFor251(std::unique_lock<std::mutex>&, const int&);
    ContentMap::iterator insertDefaultProperties(std::unique_lock<std::mutex>& g,int path){
        assert(g.owns_lock());++reads;
        if(fail)throw 7;
        auto it=m_aContent.try_emplace(path).first;
        it->second.properties=m_aDefaultProperties;
        it->second.refresh251=false;
        return it;
    }
};
""" + prepare.replace(schema,'''    if(fail)throw 2;
    ++builds;
    schema.push_back(99);
''') + '\n' + method(b,'TaskManager::ContentMap::iterator TaskManager::propertiesFor251(') + """
int main(){
    TaskManager local;
    local.withConfig251=false;
    local.prepareProperties251();
    assert(local.builds==1 && ucb::Store::calls==0 && !local.m_xFileRegistry.value);
    TaskManager manager;
    for(int i:{1,2,3}){
        manager.fail=i==2;
        ucb::Store::error=i;
        try {manager.prepareProperties251();assert(false);} catch(int e){assert(e==i && i!=3);}
        catch(const uno::RuntimeException&){assert(i==3);}
        assert(!manager.propertiesReady251 && manager.m_aDefaultProperties.empty());
        assert(!manager.m_xFileRegistry.value);
    }
    ucb::Store::error=0;
    std::vector<std::thread> workers;
    for(int i=0;i<12;++i) workers.emplace_back([&]{
        for(int j=0;j<500;++j){
            manager.prepareProperties251();
            assert(manager.m_xFileRegistry.value==81 && manager.m_aDefaultProperties.at(0)==99);
        }
    });
    for(auto& worker:workers)worker.join();
    int count=ucb::Store::calls;
    manager.prepareProperties251();
    assert(count>=4 && count<=15 && count==ucb::Store::calls && manager.builds==1);
    std::unique_lock guard(manager.m_aMutex);
    auto it=manager.propertiesFor251(guard,9);
    assert(manager.propertiesFor251(guard,9)==it && manager.reads==1);
    it->second.refresh251=true;
    manager.fail=true;
    try {manager.propertiesFor251(guard,9);assert(false);} catch(int e){assert(e==7);}
    assert(it->second.refresh251);
    manager.fail=false;
    assert(manager.propertiesFor251(guard,9)==it && manager.reads==3 && !it->second.refresh251);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'demand'
    subprocess.run(['clang++','-std=c++20','-pthread','-Wall','-Werror','-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('UCP first use, disabled configuration, publication, failure, refresh and retry passed')
