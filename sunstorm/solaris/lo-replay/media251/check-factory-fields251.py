# SPDX-License-Identifier: MPL-2.0
"""Exercise the desktop's actual factory and consumer bodies with counting providers."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here/'factory-fields251.py'))
span = recipe['span']


def records(registry):
    name = '{http://openoffice.org/2001/registry}name'
    keys = ['ooSetupFactory'+key for key in
            ('CommandConfigRef', 'CmdCategoryConfigRef', 'WindowStateConfigRef')]
    rows = {}
    for file in sorted(registry.glob('*.xcd')):
        if keys[0].encode() not in file.read_bytes():
            continue
        for node in ET.parse(file).iter('node'):
            props = {p.get(name): p.findtext('value') for p in node.findall('prop')}
            if keys[0] in props:
                assert node.get(name) not in rows
                rows[node.get(name)] = [props[k] for k in keys]
    assert len(rows) == 21
    return ''.join('    add('+', '.join('u"'+item+'"_ustr' for item in (module, *values))+');\n'
                   for module, values in rows.items()
                   if all(s and s.replace('.', '').isalnum() and s.isascii() for s in (module, *values)))


def render(src, registry, trial):
    base = src/'framework/source'
    w = (base/'uiconfiguration/windowstateconfiguration.cxx').read_text()
    c = (base/'uielement/uicommanddescription.cxx').read_text()
    c = runpy.run_path(str(here/'command-index251.py'))['patch'](c)
    m = (base/'services/modulemanager.cxx').read_text()
    extra = ''
    if trial:
        w = recipe['windows'](w)
        c = recipe['commands'](c)
        m = recipe['manager'](m)
        extra = span(m, recipe['signature'], 'extern "C" SAL_DLLPUBLIC_EXPORT')
        extra += recipe['lookup']
    win = span(w, 'WindowStateConfiguration::WindowStateConfiguration(', '// XElementAccess')
    cmd = span(c, 'void UICommandDescription::ensureGenericUICommandsForLanguage(', '// XElementAccess')
    rows = records(registry)
    assert rows.count('add(') == 21
    return (preamble + extra + declarations + win + '\nnamespace framework {\n' + cmd +
            '\n}\n' + tests.replace('@data', rows).replace('@trial', str(int(trial))))


preamble = r'''
#include <any>
#include <cassert>
#include <iostream>
#include <map>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>
#include <utility>
#define SAL_CALL
#define SAL_DLLPRIVATE
using sal_Bool = bool;
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const { return empty(); }
    bool startsWith(const OUString& s) const { return find(s)==0; }
    bool equalsAscii(const char* key) const {
        return *this==OUString(key,key+std::char_traits<char>::length(key));
    }
};
bool operator==(const OUString& lhs, const char* rhs){return lhs.equalsAscii(rhs);}
OUString operator""_ustr(const char16_t* s, size_t n) { return OUString(s,n); }
template<class T> using Sequence = std::vector<T>;
template<class T> struct Reference {
    std::shared_ptr<T> p;
    Reference() = default;
    Reference(T* q):p(q){}
    T* get() const { return p.get(); }
    T* operator->() const { return get(); }
    bool is() const { return get()!=nullptr; }
    void set(Reference r){ p=r.p; }
};
struct Any {
    std::any a;
    Any() = default;
    template<class T> Any(T v):a(v){}
    template<class T> bool operator>>=(T& t) const {
        if(auto p=std::any_cast<T>(&a)) { t=*p; return true; }
        return false;
    }
    template<class T> void operator<<=(T t){ a=t; }
    void clear(){ a.reset(); }
};
struct PropertyValue { OUString Name; Any Value; };
struct NoSuchElementException{};
struct XComponentContext{};
struct XNameAccess {
    OUString file;
    explicit XNameAccess(OUString f):file(f){}
    virtual ~XNameAccess() = default;
    Any getByName(const OUString& key){ return Any(key); }
};
using Provider=Reference<XNameAccess>;
namespace css {
namespace uno { using ::Any; using ::Sequence; using ::Reference; struct RuntimeException{}; }
namespace beans { using ::PropertyValue; }
namespace frame { struct XModuleManager2 {
    virtual ~XModuleManager2()=default;
    virtual Any getByName(const OUString&)=0;
    virtual bool hasByName(const OUString&)=0;
    virtual Sequence<OUString> getElementNames()=0;
}; }
}
namespace comphelper {
template<typename T> Sequence<OUString> mapKeysToSequence(const T& m){
    Sequence<OUString> names;
    for(const auto& it:m) names.push_back(it.first);
    return names;
}
struct SequenceAsHashMap {
    std::map<OUString,Any> map;
    SequenceAsHashMap(Any a){
        Sequence<PropertyValue> v;
        assert(a >>= v);
        for(auto& p:v)map[p.Name]=p.Value;
    }
    Any getValue(OUString k){return map[k];}
};
}
int lists=0, descriptors=0, fields=0, instances=0;
bool failRead=false, failCreate=false, failList=false;
struct Row {
    std::map<OUString,Any> props;
    bool hasByName(const OUString& k){return props.count(k);}
    Any getByName(const OUString& k){
        ++fields;
        if(failRead) throw css::uno::RuntimeException();
        return props.at(k);
    }
};
using Manager=Reference<css::frame::XModuleManager2>;
struct ModuleManager : css::frame::XModuleManager2 {
    std::map<OUString,Row> rows;
    static Manager create(Reference<XComponentContext>);
    bool hasByName(const OUString& k) override {return rows.count(k);}
    Row* factory251(const OUString& k){return &rows.at(k);}
    Sequence<OUString> getElementNames() override {
        ++lists;
        if(failList) throw css::uno::RuntimeException();
        return comphelper::mapKeysToSequence(rows);
    }
    Any getByName(const OUString& k) override {
        ++descriptors;
        Sequence<PropertyValue> v;
        auto& row=rows.at(k);
        for(auto& p:row.props)v.push_back({p.first,row.getByName(p.first)});
        return Any(v);
    }
};
Reference<ModuleManager> local=new ModuleManager;
Manager ModuleManager::create(Reference<XComponentContext>){Manager m; m.p=local.p; return m;}
struct External:css::frame::XModuleManager2{
    bool hasByName(const OUString&) override{return true;}
    Sequence<OUString> getElementNames() override{return {};}
    Any getByName(const OUString& k) override{
        if(k==u"bad")return Any(0);
        return Any(Sequence<PropertyValue>{{k,1},{k,2}});
    }
};
'''

declarations = r'''
using Context=Reference<XComponentContext>;
using Files=std::map<OUString,OUString>;
using Resources=std::map<OUString,Provider>;
using Names=Sequence<OUString>;
using LanguageTag=int;
int lang=1;
struct SvtSysLocale{const int& GetUILanguageTag() const{return lang;}};
struct ConfigurationAccess_WindowState:XNameAccess{
    ConfigurationAccess_WindowState(OUString f, Context):XNameAccess(f){
        if(failCreate)throw css::uno::RuntimeException();
        ++instances;
    }
};
struct ConfigurationAccess_UICommand:XNameAccess{
    Provider parent;
    ConfigurationAccess_UICommand(OUString f, Provider p, Context):XNameAccess(f),parent(p){
        if(failCreate)throw css::uno::RuntimeException();
        ++instances;
    }
};
struct WindowStateConfiguration {
    std::mutex m_aMutex;
    Context m_xContext;
    Manager m_xModules251;
    using ModuleToWindowStateFileMap=Files;
    using ModuleToWindowStateConfigHashMap=Resources;
    Files m_aModuleToFileHashMap;
    Resources m_aModuleToWindowStateHashMap;
    WindowStateConfiguration(const Context&);
    ~WindowStateConfiguration();
    Any getByName(const OUString&);
    Names getElementNames();
    bool hasByName(const OUString&);
};
namespace framework {
const OUString PRIVATE_RESOURCE_URL=u"private:";
struct UICommandDescription {
    std::mutex m_aMutex;
    OUString m_aPrivateResourceURL;
    Context m_xContext;
    Manager m_xModuleManager;
    using ModuleToCommandFileMap=Files;
    using UICommandsHashMap=Resources;
    Files m_aModuleToCommandFileMap;
    std::map<int,Resources> m_aUICommandsHashMap;
    std::map<int,Provider> m_xGenericUICommands;
    UICommandDescription(const Context&);
    UICommandDescription(const Context&,bool);
    ~UICommandDescription();
    void impl_fillElements(const char*);
    void ensureGenericUICommandsForLanguage(const int&);
    Any getByName(const OUString&);
    Names getElementNames();
    bool hasByName(const OUString&);
};
}
'''

tests = r'''
Provider provider(Any a){
    Provider result;
    assert((a >>= result) && result.is());
    return result;
}
void add(OUString name, OUString cmd, OUString cat, OUString win){
    local->rows[name].props={
        {u"ooSetupFactoryCommandConfigRef",cmd},
        {u"ooSetupFactoryCmdCategoryConfigRef",cat},
        {u"ooSetupFactoryWindowStateConfigRef",win}};
}
int main(){
    Context ctx;
    using framework::UICommandDescription;
    const OUString writer=u"com.sun.star.text.TextDocument";
    const OUString calc=u"com.sun.star.sheet.SpreadsheetDocument";
    const OUString draw=u"com.sun.star.drawing.DrawingDocument";
@data
    WindowStateConfiguration w(ctx);
    UICommandDescription c(ctx);
    std::cout<<"constructor lists/descriptors/fields "<<lists<<"/"<<descriptors<<"/"<<fields<<"\n";
    assert(lists==(@trial ? 0:2) && descriptors==(@trial ? 0:42) && fields==(@trial ? 0:126));
    if(@trial) assert(!instances);
    assert(c.hasByName(writer) && w.hasByName(writer));
    if(@trial) assert(!instances && !lists && fields==2);
    auto c1=provider(c.getByName(writer)),w1=provider(w.getByName(writer));
    assert(c1->file==u"WriterCommands" && w1->file==u"WriterWindowState");
    int reads=fields, count=instances;
    for(int i=0;i<100;++i){
        assert(provider(c.getByName(writer)).get()==c1.get());
        assert(provider(w.getByName(writer)).get()==w1.get());
    }
    assert(fields==reads && instances==count);
    assert(provider(c.getByName(u"com.sun.star.text.WebDocument")).get()==c1.get());
    assert(provider(w.getByName(u"com.sun.star.sdb.ViewDesign")).get()==
           provider(w.getByName(u"com.sun.star.sdb.QueryDesign")).get());
    assert(!c.hasByName(u"absent") && !w.hasByName(u"absent"));
    try{c.getByName(u"absent");assert(false);}catch(NoSuchElementException&){}
    try{w.getByName(u"absent");assert(false);}catch(NoSuchElementException&){}
    OUString key;
    assert((c.getByName(u"private:query") >>= key) && key==u"private:query");
    if(@trial){
        failRead=true;
        try{w.hasByName(calc);assert(false);}catch(css::uno::RuntimeException&){}
        try{c.hasByName(calc);assert(false);}catch(css::uno::RuntimeException&){}
        failRead=false;
        local->rows[calc].props[u"ooSetupFactoryWindowStateConfigRef"]=OUString(u"custom");
        local->rows[calc].props[u"ooSetupFactoryCommandConfigRef"]=OUString(u"CustomCommands");
        failCreate=true;
        try{w.getByName(calc);assert(false);}catch(css::uno::RuntimeException&){}
        try{c.getByName(calc);assert(false);}catch(css::uno::RuntimeException&){}
        failCreate=false;
        assert(provider(w.getByName(calc))->file==u"custom");
        assert(provider(c.getByName(calc))->file==u"CustomCommands");
        failList=true;
        assert(w.getElementNames().size()==4);
        try{c.getElementNames();assert(false);}catch(css::uno::RuntimeException&){}
        failList=false;
    }
    assert(c.getElementNames().size()==21 && w.getElementNames().size()==21);
    assert(provider(c.getByName(draw))->file==u"DrawImpressCommands");
    lang=2;
    assert(provider(c.getByName(writer)).get()!=c1.get());
    lang=1;
    assert(provider(c.getByName(writer)).get()==c1.get());
    UICommandDescription categories(ctx,true);
    categories.m_aModuleToCommandFileMap.emplace(u"generic",u"GenericCategories");
    categories.m_xGenericUICommands[lang]=new XNameAccess(u"GenericCategories");
    int before=fields;
    categories.impl_fillElements("ooSetupFactoryCmdCategoryConfigRef");
    if(@trial)assert(fields==before);
    auto generic=provider(categories.getByName(u"generic"));
    assert(generic->file==u"GenericCategories");
    assert(provider(categories.getByName(writer)).get()==generic.get());
    assert(categories.getElementNames().size()==22);
    for(auto& row:local->rows){
        auto& p=row.second.props;
        OUString expected;
        assert(p.at(u"ooSetupFactoryCommandConfigRef") >>= expected);
        assert(provider(c.getByName(row.first))->file==expected);
        assert(p.at(u"ooSetupFactoryWindowStateConfigRef") >>= expected);
        assert(provider(w.getByName(row.first))->file==expected);
    }
#if @trial
    local->rows[u"empty"]={};
    assert(!w.hasByName(u"empty") && c.hasByName(u"empty"));
    add(u"other",u"GenericCommands",u"GenericCategories",u"other");
    assert(provider(c.getByName(u"other")).get()==c.m_xGenericUICommands.at(lang).get());
    External ext;
    Any first, second;
    int reads251=fields, descriptions251=descriptors;
    framework::factoryPair251(local.get(),writer,u"ooSetupFactoryCommandConfigRef",
                              u"ooSetupFactoryWindowStateConfigRef",first,second);
    assert(fields==reads251+2 && descriptors==descriptions251);
    assert(first.a.has_value() && second.a.has_value());
    framework::factoryPair251(&ext,u"k",u"k",u"missing",first,second);
    int duplicate251=0;
    assert((first >>= duplicate251) && duplicate251==2 && !second.a.has_value());
    Any a;
    int n=0;
    assert(!framework::factoryField251(&ext,u"bad",u"k",a));
    assert(framework::factoryField251(&ext,u"k",u"k",a) && (a >>= n) && n==1);
    assert(framework::factoryField251(&ext,u"k",u"k",a,true) && (a >>= n) && n==2);
    assert(framework::factoryField251(&ext,u"k",u"missing",a) && !a.a.has_value());
#endif
    std::cout<<"21 modules, repeated access, aliases, language and category checks passed\n";
}
'''


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for trial in (False, True):
            program = Path(tmp)/('trial' if trial else 'control')
            source = program.with_suffix('.cxx')
            source.write_text(render(Path(sys.argv[1]), Path(sys.argv[2]), trial))
            subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
                            source, '-o', program], check=True)
            subprocess.run([program], check=True)
