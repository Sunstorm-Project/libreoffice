# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated C++ UI storage paths using counting storage providers."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here/'ui-storage251.py'))
block = recipe['block']


def render(src):
    units = {}
    for name, edit in recipe['edits'].items():
        text = (src/'framework/source'/(name+'.cxx')).read_text()
        units[Path(name).name] = edit(text)
    module = units['moduleuiconfigurationmanager']
    doc = units['uiconfigurationmanager']
    supplier = units['moduleuicfgsupplier']
    for s, kind in ((module, 'ModuleUIConfigurationManager'), (doc, 'UIConfigurationManager')):
        reset = block(s, 'void SAL_CALL '+kind+'::reset()', '->removeElement(')
        assert reset.index('ensureStorage251(i);') < reset.index('->getElementNames()')
        assert 'ensureStorage251(nElementType);' in block(
            s, 'void '+kind+'::impl_preloadUIElementTypeList(', 'xElementTypeStorage =')
    assert 'getElementNames()' not in supplier
    assert 'sRelPathBuf' not in units['presethandler']
    assert 'impl_preloadUIElementTypeList( i );' in block(
        doc, 'bool UIConfigurationManager::hasMacroCalls()', 'getShortCutManager();')
    init = block(module, '    m_aShortName251 =', '    // initialize root storages')
    methods = block(module, 'void ModuleUIConfigurationManager::connectType251(',
                    'ModuleUIConfigurationManager::ModuleUIConfigurationManager(')
    find = block(module, 'ModuleUIConfigurationManager::UIElementData*  ModuleUIConfigurationManager::impl_findUIElementData(',
                 'void ModuleUIConfigurationManager::impl_storeElementTypeData')
    bind = block(doc, '    for (sal_Int16 i = 1; i < css::ui::UIElementType::COUNT; ++i)\n    {\n        auto& entry', '\n}\n')
    open_doc = block(doc, 'void UIConfigurationManager::ensureStorage251(', 'UIConfigurationManager::UIConfigurationManager(')
    lookup = block(supplier, '{\n    std::unique_lock g(m_aMutex);\n    /* SAFE AREA', '\n\n}\n')
    lookup = lookup.replace('css::ui::ModuleUIConfigurationManager::createDefault', 'Creator::createDefault')
    lookup = lookup.replace('sShort.isEmpty()', 'sShort.empty()')
    return preamble + init + '\n}\n};\n' + methods + find + document + bind + '\n}\n};\n' + open_doc + supplier_mock + lookup + supplier_tests + tests


preamble = r'''
#include <cassert>
#include <memory>
#include <stdexcept>
#include <unordered_map>
#include <iostream>
using sal_Int16 = short;
struct OUString {
    int id;
    OUString(int i=0):id(i){}
    bool isEmpty() const {return !id;}
    operator int() const {return id;}
};
namespace css {
namespace container {struct NoSuchElementException{};}
namespace embed {struct InvalidStorageException{};struct StorageWrappedTargetException{};struct XStorage{};}
namespace lang {struct IllegalArgumentException{};}
namespace io {struct IOException{};}
namespace ui {struct UIElementType {enum {UNKNOWN, MENUBAR, POPUPMENU, TOOLBAR, STATUSBAR, COUNT=8};};}
namespace uno {
template<class T> struct Reference {
    int value;
    Reference(int n=0):value(n){}
    Reference(Reference other,int):value(other.value){}
    bool is()const{return value!=0;}
    void clear(){value=0;}
    Reference* operator->(){return this;}
    bool hasByName(int n);
    Reference getByName(int n){return value*100+n;}
    void operator>>=(Reference& r)const{r=*this;}
    Reference openStorageElement(int n,int mode);
};
}
}
using css::uno::Reference;
using css::embed::XStorage;
using XNameAccess=XStorage;
enum {UNO_QUERY_THROW, RESOURCETYPE_MENUBAR, RESOURCETYPE_POPUPMENU, RESOURCETYPE_TOOLBAR, RESOURCETYPE_STATUSBAR};
namespace ElementModes {enum {READ=1};}
constexpr int UIELEMENTTYPENAMES[]={0,1,2,3,4,5,6,7};
int probes[8], opens[8], connects[8], failure, absent;
template<> bool Reference<XStorage>::hasByName(int i){
    ++probes[i];
    if (failure==i) throw std::runtime_error("lookup");
    return absent!=i;
}
template<> Reference<XStorage> Reference<XStorage>::openStorageElement(int i,int mode){
    assert(i>0 && mode==ElementModes::READ);
    ++opens[i];
    if(failure==i) throw std::runtime_error("open");
    if(absent==i) throw css::container::NoSuchElementException();
    return value*100+i;
}
struct PresetHandler {
    int n=0;
    enum {E_MODULES};
    explicit PresetHandler(int){}
    void connectToResource(int mode,int i,int name,Reference<XStorage> root){
        assert(mode==E_MODULES && name==42 && !root.is() && i>0 && i<5);
        ++connects[i];
        if(failure==-i) throw std::runtime_error("connect");
        n=i;
    }
    Reference<XStorage> getWorkingStorageUser() {return 300+n;}
};
struct ModuleUIConfigurationManager {
    struct UIElementData {bool bDefault=false;Reference<XStorage> xSettings;};
    using UIElementDataHashMap=std::unordered_map<int,UIElementData>;
    struct Entry {int nElementType=0;Reference<XStorage> xStorage;UIElementDataHashMap aElementsHashMap;};
    enum Layer {LAYER_USERDEFINED,LAYER_DEFAULT};
    Entry m_aUIElements[2][8];
    int lists[2]{},loads[2]{},m_xContext=1;
    OUString m_aShortName251;
    Reference<XStorage> m_xUserConfigStorage=1,m_xDefaultConfigStorage=2;
    std::unique_ptr<PresetHandler> m_pStorageHandler[8];
    void connectType251(sal_Int16);
    void ensureStorage251(sal_Int16);
    UIElementData* impl_findUIElementData(const OUString&,sal_Int16,bool);
    void impl_preloadUIElementTypeList(Layer l,int i){ensureStorage251(i);++lists[l];}
    void impl_requestUIElementData(int,Layer l,UIElementData& d){++loads[l];d.xSettings=5;}
    ModuleUIConfigurationManager(){
        OUString aModuleShortName(42);
'''

document = r'''
struct UIConfigurationManager {
    struct Entry {int nElementType=0; bool bPending251=false,bModified=false,bShouldReloadRWOnStore=false;
                  Reference<XStorage> xStorage;};
    Entry m_aUIElements[8];
    Reference<XStorage> m_xDocConfigStorage;
    bool m_bReadOnly=false;
    void ensureStorage251(sal_Int16);
    void bind(int root,bool ro){
        m_xDocConfigStorage=root;
        m_bReadOnly=ro;
'''

supplier_mock = r'''
#include <mutex>
#include <vector>
#include <string>
namespace module_test {
using OUString=std::string;
struct Exception{};
struct NoSuchElementException:Exception {};
using XModuleUIConfigurationManager2=int;
using XUIConfigurationManager=int;
struct PropertyValue {OUString Name,Value;};
template<class T> using Sequence=std::vector<T>;
void operator>>=(const OUString& value,OUString& out){out=value;}
struct Props {
    OUString shortName;
    void operator>>=(Sequence<PropertyValue>& out){
        out={{"Other","other"},{"ooSetupFactoryShortName",shortName}};
    }
};
struct Provider {
    int reads=0;
    bool alive=true;
    bool is()const{return alive;}
    Provider* operator->(){return this;}
    Props getByName(const OUString& name) {
        ++reads;
        if(name=="missing") throw Exception();
        return {name};
    }
};
struct Creator {
    inline static int count=0;
    inline static bool fail=false;
    static Reference<int> createDefault(int,const OUString& name,const OUString& id) {
        assert(name==id);
        if(fail) throw Exception();
        return ++count;
    }
};
struct Supplier {
    std::mutex m_aMutex;
    Provider m_xModuleMgr;
    int m_xContext=0;
    using ModuleToModuleCfgMgr=std::unordered_map<OUString,Reference<int>>;
    ModuleToModuleCfgMgr m_aModuleToModuleUICfgMgrMap;
    Reference<int> get(const OUString& sModuleIdentifier)
'''
supplier_tests = r'''
};
void check() {
    Supplier s;
    for(auto n:{"missing",""}) {
        try {s.get(n);assert(false);} catch(const NoSuchElementException&){}
    }
    Creator::fail=true;
    try {s.get("writer");assert(false);} catch(const Exception&){}
    assert(s.m_aModuleToModuleUICfgMgrMap.empty());
    Creator::fail=false;
    for(int i=0;i<2;++i) {
        assert(s.get("writer").value==1);
        assert(s.get("calc").value==2);
        assert(s.get("draw").value==3);
    }
    assert(s.m_xModuleMgr.reads==6 && Creator::count==3);
    s.m_aModuleToModuleUICfgMgrMap.clear();
    s.m_xModuleMgr.alive=false;
    try {s.get("writer");assert(false);} catch(const NoSuchElementException&){}
}
}
'''

tests = r'''
int main(){
    module_test::check();
    ModuleUIConfigurationManager m;
    assert(connects[1]==1);
    for(int i=2;i<8;++i) assert(!connects[i]);
    m.ensureStorage251(0);
    m.ensureStorage251(1);
    assert(connects[1]==1 && probes[1]==1 && !probes[0]);
    failure=-3;
    try {m.ensureStorage251(3);assert(false);} catch(const std::runtime_error&){}
    assert(!m.m_pStorageHandler[3] && !probes[3]);
    failure=3;
    try {m.ensureStorage251(3);assert(false);} catch(const std::runtime_error&){}
    failure=0;
    m.ensureStorage251(3);
    assert(connects[3]==2 && probes[3]==2);
    auto& user=m.m_aUIElements[0][3].aElementsHashMap[8];
    auto& shared=m.m_aUIElements[1][3].aElementsHashMap[8];
    for(int repeat=0; repeat<2; ++repeat)
        assert(m.impl_findUIElementData(8,3,true)==&user);
    assert(m.loads[0]==1 && !m.lists[1] && !m.loads[1]);
    user.bDefault=true;
    assert(m.impl_findUIElementData(8,3,false)==&shared && !m.loads[1]);
    assert(m.impl_findUIElementData(8,3,true)==&shared && m.loads[1]==1);
    assert(!m.impl_findUIElementData(9,3,true));
    assert(connects[3]==2 && probes[3]==2 && !connects[2] && !probes[2]);
    absent=2;
    for (int i=1;i<8;++i) {
        m.ensureStorage251(i);
        m.ensureStorage251(i);
        assert(connects[i]==(i==3?2:i<5?1:0));
        assert(probes[i]==(i==3?2:1));
        assert(m.m_aUIElements[1][i].xStorage.value==(i==2?0:200+i));
        assert(m.m_aUIElements[0][i].xStorage.value==(i<5?300+i:0));
    }
    // Exercise all subsets, provider absence, read-only rebinding and reset.
    for(int mask=0;mask<128;++mask) {
        UIConfigurationManager d;
        for (auto& n:opens) n=0;
        d.bind(4,false);
        for(int i=1;i<8;++i) {
            assert(opens[i]==0);
            if (!(mask & (1<<(i-1)))) continue;
            d.ensureStorage251(i);
            d.ensureStorage251(i);
            assert(opens[i]==1 && d.m_aUIElements[i].bShouldReloadRWOnStore);
            assert(d.m_aUIElements[i].xStorage.value==(i==2?0:400+i));
        }
        d.bind(5,true);
        for(int i=1;i<8;++i) {
            auto& entry=d.m_aUIElements[i];
            assert(!entry.xStorage.is() && !entry.bShouldReloadRWOnStore);
            assert(opens[i]==((mask>>(i-1))&1));
            d.ensureStorage251(i);
            assert(opens[i]==1+((mask>>(i-1))&1));
            assert(entry.xStorage.value==(i==2?0:500+i));
        }
        d.bind(0,true);
        for(int i=1;i<8;++i) {
            d.ensureStorage251(i);
            assert(!d.m_aUIElements[i].xStorage.is() && opens[i]==1+((mask>>(i-1))&1));
        }
    }
    UIConfigurationManager d;
    d.bind(6,false);
    failure=4;
    try {d.ensureStorage251(4);assert(false);} catch(const std::runtime_error&){}
    failure=0;
    d.ensureStorage251(4);
    assert(d.m_aUIElements[4].xStorage.value==604);
    std::cout<<"128 document subsets, override precedence, preset reuse and error recovery passed\n";
}
'''

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        program = Path(tmp)/'probe'
        source = program.with_suffix('.cxx')
        source.write_text(render(Path(sys.argv[1])))
        subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror', source, '-o', program],
                       check=True)
        subprocess.run([program], check=True)
