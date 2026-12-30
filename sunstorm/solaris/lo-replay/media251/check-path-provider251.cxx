// SPDX-License-Identifier: MPL-2.0
// Source fragments are inserted by check-path-storage251.py.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <string_view>
#include <vector>
#include <utility>
using sal_Int32 = int;
using sal_Bool = unsigned char;
#define SAL_CALL
#define SAL_WARN_IF(...) ((void)0)
struct OUString : std::u16string {
    using std::u16string::u16string;
    OUString() = default;
    OUString(std::u16string const& s):std::u16string(s){}
    bool isEmpty() const {return empty();}
    int indexOf(char c) const {return int(find(c));}
    int indexOf(const char* token) const {
        assert(std::string_view(token)=="$(");
        return int(find(u"$("));
    }
};
struct OUStringBuffer {
    inline static int allocations = 0;
    OUString text;
    explicit OUStringBuffer(int){ ++allocations; }
    void append(OUString const& s){ text+=s; }
    void append(const char* s){ assert(std::string_view(s)==";");text+=u';'; }
    int getLength() const {return text.size();}
    OUString makeStringAndClear(){return text;}
};
namespace css::beans {
struct XProperty;
struct UnknownPropertyException {
    UnknownPropertyException()=default;
    explicit UnknownPropertyException(const OUString&){}
};
struct Property {OUString Name; int Handle=0, Type=0, Attributes=0;};
namespace PropertyAttribute { constexpr int BOUND=1, READONLY=2; }
}
using css::beans::UnknownPropertyException;
namespace css::uno {
struct Exception {};
struct RuntimeException : Exception {};
constexpr int UNO_QUERY = 1;
template<class T> struct Reference {
    Reference(T* ptr=nullptr, int=0): value(ptr) {}
    T* value=nullptr;
    bool is() const {return value!=nullptr;}
    T* operator->() const {assert(is()); return value;}
};
using Any=OUString;
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    auto getArray(){return this->data();}
    auto getConstArray() const {return this->data();}
    int getLength() const {return this->size();}
};
}
namespace css::container { struct NoSuchElementException : css::uno::Exception {}; }
namespace cppu {
template<class T> struct UnoType {static int get(){return std::is_same_v<T,OUString>?1:2;}};
struct OPropertyArrayHelper {
    inline static int builds=0;
    css::uno::Sequence<css::beans::Property> properties;
    OPropertyArrayHelper(const decltype(properties)& input, bool sorted):properties(input){
        assert(!sorted); ++builds;
        std::sort(properties.begin(),properties.end(),[](auto& a,auto& b){return a.Name<b.Name;});
    }
};
using IPropertyArrayHelper=OPropertyArrayHelper;
}
constexpr int IDGROUP_COUNT=4, IDGROUP_OLDSTYLE=0, IDGROUP_INTERNAL_PATHS=1, IDGROUP_USER_PATHS=2, IDGROUP_WRITE_PATH=3;
const OUString POSTFIX_INTERNAL_PATHS=u"_internal",POSTFIX_USER_PATHS=u"_user",POSTFIX_WRITE_PATH=u"_writable";
namespace css::util {
struct XStringSubstitution {
    int forward=0, reverse=0;
    OUString substituteVariables(const OUString& value, bool required) {
        assert(!required);
        ++forward;
        if(value==u"$(work)") return u"file:///work";
        return value;
    }
    OUString reSubstituteVariables(const OUString& value) {
        ++reverse;
        if(value==u"file:///work") return u"$(work)";
        return value;
    }
};
}
namespace css::beans {
struct XProperty {
    bool locked = false;
    Property getAsProperty() const {
        Property p;
        if (locked) p.Attributes=PropertyAttribute::READONLY;
        return p;
    }
};
}
namespace css::container {
struct XNameAccess {
    css::uno::Sequence<OUString> names;
    auto getElementNames() const {return names;}
    std::function<bool()> exists;
    std::function<css::beans::XProperty*(const OUString&)> read;
    bool hasByName(const OUString&) {return exists();}
    css::beans::XProperty* getByName(const OUString& name) {return read(name);}
};
}
struct PathSettings {
    struct PathInfo {
        OUString sPathName;
        bool bIsReadonly;
        std::vector<OUString> lInternalPaths,lUserPaths;
        OUString sWritePath;
        bool pending251=false, bIsSinglePath=false, unopened251=false;
    };
    std::map<OUString,PathInfo> m_lPaths;
    enum EChangeOp {E_UNDEFINED,E_ADDED,E_CHANGED,E_REMOVED};
    OUString configured, oldWrite, newWrite;
    int notifications=0, directories=0, metadata=0;
    bool observing251=false, failDirectory=false;
    void observe251(std::unique_lock<std::mutex>&);
    void impl_readAll(std::unique_lock<std::mutex>&);
    EChangeOp impl_updatePath(std::unique_lock<std::mutex>&,const OUString&,bool);
    PathInfo impl_readNewFormat(std::unique_lock<std::mutex>& g,const OUString& name){
        if(configured.empty()) throw css::container::NoSuchElementException();
        assert(g.owns_lock());
        ++directories;
        if(failDirectory) throw css::uno::RuntimeException();
        return {name,true,{},{},configured};
    }
    void impl_notifyPropListener(std::unique_lock<std::mutex>& g,const OUString& name,
                                 const PathInfo* previous,const PathInfo* next){
        assert(g.owns_lock());
        ++notifications;
        m_lPaths.erase(name);
        oldWrite=previous ? previous->sWritePath : OUString();
        newWrite=next ? next->sWritePath : OUString();
    }
    int revision251=0, migrations=0;
    enum {Normal,Missing,Failure,Refresh,Remove} mode=Normal;
    std::vector<OUString> impl_readOldFormat(std::unique_lock<std::mutex>& g, OUString const& name){
        assert(g.owns_lock());
        ++migrations;
        auto action=mode;
        mode=Normal;
        if(action==Failure) throw css::uno::RuntimeException();
        if(action==Missing) throw css::uno::Exception();
        if(action==Refresh || action==Remove){
            ++revision251;
            if(action==Refresh) m_lPaths.at(name).sWritePath=u"new";
            else m_lPaths.erase(name);
        }
        if(name==u"Legacy") return {u"$(work)"};
        return {};
    }
    static void impl_mergeOldUserPaths(PathInfo&, const std::vector<OUString>&);
    void resolve251(std::unique_lock<std::mutex>&,PathInfo&);
    PathInfo* lookup251(std::unique_lock<std::mutex>&,OUString);
    PathInfo* impl_getPathAccess(std::unique_lock<std::mutex>&,sal_Int32);
    const PathInfo* impl_getPathAccessConst(std::unique_lock<std::mutex>&,sal_Int32) const;
    css::util::XStringSubstitution service;
    int requests=0;
    css::uno::Reference<css::util::XStringSubstitution>
    fa_getSubstitution(std::unique_lock<std::mutex>& g){
        assert(g.owns_lock());
        ++requests;
        return {&service};
    }
    void expand251(std::unique_lock<std::mutex>&,std::vector<OUString>&);
    void impl_subst(std::unique_lock<std::mutex>&,PathInfo&,bool);
    css::uno::Sequence<OUString> m_pathNames;
    int infoRevision251=0;
    css::beans::XProperty prop;
    std::function<void()> duringMetadata;
    css::container::XNameAccess config{{},
        [this]{return !configured.empty();},
        [this](const OUString& key){
            ++metadata;
            if (duringMetadata) {
                auto fn = std::move(duringMetadata);
                duringMetadata = nullptr;
                fn();
            }
            prop.locked=m_lPaths.at(key).bIsReadonly;
            return &prop;
        }};
    css::uno::Reference<css::container::XNameAccess> m_xCfgNew{&config};
    auto fa_getCfgNew(std::unique_lock<std::mutex>& g){assert(g.owns_lock());return m_xCfgNew;}
    static bool readOnly251(const css::uno::Reference<css::container::XNameAccess>&, const OUString&);
    std::mutex m_infoMutex251,m_aMutex;
    std::unique_ptr<cppu::OPropertyArrayHelper> m_pPropHelp;
    cppu::IPropertyArrayHelper& getInfoHelper();
    void impl_rebuildPropertyDescriptor(std::unique_lock<std::mutex>&);
    OUString getPropertyValue(OUString const&);
    static OUString impl_convertPath2OldStyle(const PathInfo&);
    int directHandle=-1;
    OUString impl_getPathValue(std::unique_lock<std::mutex>& g, int handle){
        assert(g.owns_lock());
        directHandle=handle;
        const auto* path=impl_getPathAccessConst(g, handle);
        assert(path);
        switch(handle%4){
            case 0: return impl_convertPath2OldStyle(*path);
            case 1: return path->lInternalPaths.at(0);
            case 2: return path->lUserPaths.at(0);
            default:return path->sWritePath;
        }
    }
    OUString getPropertyValueImpl(std::unique_lock<std::mutex>& g,const OUString& name){
        assert(g.owns_lock());
        for (auto& p:getInfoHelper().properties) if (p.Name==name) return p.Name;
        throw UnknownPropertyException(name);
    }
};
// GENERATED_PROVIDER
static OUString baseline(const PathSettings::PathInfo& rPath) {
// ORIGINAL_JOIN
}
int main(){
    {
        PathSettings settings;
        std::unique_lock g(settings.m_aMutex);
        settings.configured=u"$(work)";
        assert(settings.impl_updatePath(g,u"Work",false)==PathSettings::E_ADDED);
        assert(!settings.requests && !settings.migrations && !settings.notifications);
        assert(!settings.directories && settings.metadata==0);
        settings.observe251(g);
        settings.observe251(g);
        assert(settings.directories==1 && !settings.migrations);
        settings.configured=u"changed";
        assert(settings.impl_updatePath(g,u"Work",true)==PathSettings::E_CHANGED);
        assert(settings.oldWrite==u"file:///work" && settings.newWrite==u"changed");
        assert(settings.lookup251(g,u"Work")->sWritePath==u"changed" && settings.migrations==2);
        settings.configured.clear();
        assert(settings.impl_updatePath(g,u"Work",true)==PathSettings::E_REMOVED);
        assert(settings.oldWrite==u"changed" && settings.newWrite.empty() && settings.m_lPaths.empty());
        settings.configured=u"$(work)";
        assert(settings.impl_updatePath(g,u"Work",true)==PathSettings::E_ADDED);
        assert(settings.notifications==3 && settings.oldWrite.empty() && settings.newWrite==u"file:///work");
    }
    {
        PathSettings settings;
        std::unique_lock g(settings.m_aMutex);
        settings.configured=u"initial";
        for(auto name:{u"Writer",u"Calc",u"Draw",u"Removed"})
            settings.impl_updatePath(g,name,false);
        settings.impl_rebuildPropertyDescriptor(g);
        assert(!settings.metadata);
        settings.getInfoHelper();
        settings.getInfoHelper();
        assert(settings.directories==0 && settings.metadata==4);
        settings.configured.clear();
        assert(settings.impl_updatePath(g,u"Removed",true)==PathSettings::E_REMOVED);
        settings.configured=u"live";
        settings.impl_updatePath(g,u"Calc",true);
        assert(!settings.notifications && !settings.directories && !settings.migrations);
        settings.failDirectory=true;
        try { settings.lookup251(g,u"Calc"); assert(false); }
        catch(const css::uno::RuntimeException&) {}
        assert(settings.m_lPaths.at(u"Calc").unopened251);
        settings.failDirectory=false;
        for(int i=0;i<3;++i) assert(settings.lookup251(g,u"Calc")->sWritePath==u"live");
        assert(settings.directories==2 && settings.migrations==1);
        assert(settings.m_lPaths.at(u"Writer").unopened251);
        settings.observe251(g);
        assert(settings.directories==4 && settings.migrations==1);
        settings.configured=u"next";
        settings.impl_updatePath(g,u"Draw",true);
        assert(settings.oldWrite==u"live" && settings.newWrite==u"next");
        settings.config.names={u"Calc",u"Draw",u"Writer"};
        settings.configured=u"reset";
        settings.impl_readAll(g);
        assert(settings.directories==8 && settings.notifications==1);
        for(auto const& entry:settings.m_lPaths)
            assert(entry.second.sWritePath==u"reset" && entry.second.pending251);
    }
    {
        PathSettings settings;
        std::unique_lock g(settings.m_aMutex);
        settings.configured=u"first";
        settings.impl_updatePath(g,u"Writer",false);
        settings.failDirectory=true;
        try { settings.observe251(g); assert(false); }
        catch(const css::uno::RuntimeException&) {}
        assert(!settings.observing251 && !settings.notifications);
        settings.configured=u"updated";
        settings.impl_updatePath(g,u"Writer",true);
        settings.failDirectory=false;
        settings.observe251(g);
        assert(settings.observing251 && !settings.migrations);
        settings.configured=u"last";
        settings.impl_updatePath(g,u"Writer",true);
        assert(settings.oldWrite==u"updated" && settings.newWrite==u"last");
    }
    {
        PathSettings s;
        std::unique_lock g(s.m_aMutex);
        s.configured=u"target";
        for(int i=0;i<28;++i)
            s.config.names.emplace_back(1,char16_t('A'+i));
        s.impl_readAll(g);
        assert(s.m_lPaths.size()==28 && s.m_pathNames.size()==28 && s.revision251==28);
        assert(!s.directories && !s.migrations && !s.metadata && !s.notifications);
        for(auto const& [name,entry]:s.m_lPaths)
            assert(entry.sPathName==name && entry.unopened251 && entry.pending251);
        for(int i=0;i<8;++i)
            for(int repeat=0;repeat<2;++repeat)
                assert(s.lookup251(g,OUString(1,char16_t('A'+i)))->sWritePath==u"target");
        assert(!s.metadata && s.directories==8 && !s.m_pPropHelp);
        s.duringMetadata=[] {throw css::container::NoSuchElementException();};
        try {s.getInfoHelper();assert(false);} catch(css::container::NoSuchElementException const&) {}
        assert(!s.m_pPropHelp);
        s.duringMetadata=[&] {
            s.m_lPaths.erase(u"A");
            s.impl_rebuildPropertyDescriptor(g);
            throw css::container::NoSuchElementException();
        };
        assert(s.getInfoHelper().properties.size()==108);
        assert(s.metadata==29 && s.directories==8);
        s.impl_rebuildPropertyDescriptor(g);
        s.duringMetadata=[&] {
            s.impl_updatePath(g,u"Added",false);
            s.impl_rebuildPropertyDescriptor(g);
        };
        assert(s.getInfoHelper().properties.size()==112);
        assert(s.metadata==29+27+28);
        s.getInfoHelper();
        assert(s.metadata==29+27+28);
        s.impl_rebuildPropertyDescriptor(g);
        s.m_xCfgNew={};
        try{s.getInfoHelper();assert(false);}catch(css::uno::RuntimeException const&){}
        assert(!s.m_pPropHelp);
        s.m_xCfgNew={&s.config};
        assert(s.getInfoHelper().properties.size()==112);
    }
    const int priorBuilds=cppu::OPropertyArrayHelper::builds;
    PathSettings provider;
    {
        std::unique_lock g(provider.m_aMutex);
        PathSettings::PathInfo path{u"Work",false,{u"file:///a$b"},{},u""};
        provider.impl_subst(g,path,false);
        assert(provider.requests==0 && provider.service.forward==0);
        path.lUserPaths={u"$(work)",u"$(unknown)",u"file:///literal",u"$("};
        path.sWritePath=u"$(work)";
        provider.impl_subst(g,path,false);
        assert(provider.service.forward==4 && path.sWritePath==u"file:///work");
        assert(path.lUserPaths[0]==path.sWritePath && path.lUserPaths[1]==u"$(unknown)");
        assert(path.lUserPaths[2]==u"file:///literal" && path.lUserPaths[3]==u"$(");
        provider.impl_subst(g,path,true);
        assert(provider.service.reverse==6 && path.sWritePath==u"$(work)");
        assert(path.lUserPaths[0]==path.sWritePath && path.lInternalPaths[0]==u"file:///a$b");
    }
    auto refresh=[&]{
        std::unique_lock g(provider.m_aMutex);
        provider.impl_rebuildPropertyDescriptor(g);
        assert(!provider.m_pPropHelp);
    };
    auto insert=[&](OUString name,bool locked,OUString value){
        provider.m_lPaths[name]={name,locked,{},{},value,true};
    };
    insert(u"Work",false,u"working");
    insert(u"Template",true,u"templates");
    refresh();
    assert(!provider.migrations);
    for (int n=0;n<3;++n) {
        assert(provider.getPropertyValue(u"Work")==u"working");
        try { provider.getPropertyValue(u"Basic"); assert(false); }
        catch(UnknownPropertyException const&) {}
    }
    assert(!provider.m_pPropHelp && !OUStringBuffer::allocations);
    assert(provider.migrations==1 && provider.m_lPaths.at(u"Template").pending251);
    for(int pass=0;pass<3;++pass){
        if(pass==1)insert(u"Addin",false,u"plugins");
        if(pass==2)provider.m_lPaths.erase(u"Template");
        refresh();
        assert(provider.getPropertyValue(u"Work")==u"working");
        assert(!provider.m_pPropHelp);
        assert(provider.getPropertyValue(u"Work_writable")==u"working");
        assert(!provider.m_pPropHelp);
        auto& info=provider.getInfoHelper();
        assert(cppu::OPropertyArrayHelper::builds==priorBuilds+pass+1);
        assert(info.properties.size()==4*provider.m_lPaths.size());
        for(auto const& field:info.properties){
            auto const& key=provider.m_pathNames.at(field.Handle/4);
            int group=field.Handle%4;
            assert((field.Name==key+std::array<OUString,4>({u"",u"_internal",u"_user",u"_writable"})[group]));
            assert(field.Type==(group==1||group==2?2:1));
            assert(field.Attributes==((group==1||provider.m_lPaths.at(key).bIsReadonly)?3:1));
        }
    }
    assert(provider.migrations==1);
    insert(u"Legacy",false,u"other");
    provider.m_lPaths.at(u"Legacy").bIsSinglePath=true;
    refresh();
    {
        std::unique_lock g(provider.m_aMutex);
        assert(!provider.impl_getPathAccess(g,-1));
        assert(!provider.impl_getPathAccessConst(g,4*provider.m_pathNames.getLength()));
        for(int i=0;i<provider.m_pathNames.getLength();++i){
            if(provider.m_pathNames[i]!=u"Legacy") continue;
            for(int j=0;j<4;++j)
                assert(provider.impl_getPathAccessConst(g,4*i+j)->sWritePath==u"file:///work");
        }
    }
    assert(provider.getPropertyValue(u"Legacy")==u"file:///work" && provider.migrations==2);
    insert(u"Probe",false,u"$(work)");
    provider.mode=PathSettings::Failure;
    try {provider.getPropertyValue(u"Probe");assert(false);} catch(css::uno::RuntimeException const&){}
    assert(provider.m_lPaths.at(u"Probe").pending251 && provider.m_lPaths.at(u"Probe").sWritePath==u"$(work)");
    provider.mode=PathSettings::Missing;
    assert(provider.getPropertyValue(u"Probe")==u"file:///work");
    insert(u"Probe",false,u"old");
    provider.mode=PathSettings::Refresh;
    assert(provider.getPropertyValue(u"Probe")==u"new");
    insert(u"Probe",false,u"old");
    provider.mode=PathSettings::Remove;
    try {provider.getPropertyValue(u"Probe");assert(false);} catch(UnknownPropertyException const&){}
    using List=std::vector<OUString>;
    std::array<List,6> lists={List{},List{u""},List{u"x"},List{u"",u"x"},List{u"x",u""},List{u"x",u"y"}};
    for(auto& left:lists)for(auto& right:lists)for(auto write:{u"",u"w"}){
        PathSettings::PathInfo path{u"Work",false,left,right,write};
        assert(provider.impl_convertPath2OldStyle(path)==baseline(path));
    }
    {
        PathSettings s;
        for(auto key:{u"Work",u"Work_Ext",u"_",u"Nested_user",u"Custom_writable"})
            s.m_lPaths[key]={key,false,{u"internal"},{u"user"},key};
        auto update=[&]{std::unique_lock g(s.m_aMutex); s.impl_rebuildPropertyDescriptor(g);};
        update();
        for(int i=0;i<s.m_pathNames.getLength();++i){
            auto key=s.m_pathNames.at(i);
            for(int n=0;n<3;++n){
                assert(s.getPropertyValue(key+u"_internal")==u"internal" && s.directHandle==i*4+1);
                assert(s.getPropertyValue(key+u"_user")==u"user" && s.directHandle==i*4+2);
                assert(s.getPropertyValue(key+u"_writable")==key && s.directHandle==i*4+3);
            }
        }
        for(auto missing:{u"Work_unknown",u"Work_",u"work_internal",u"Absent_user",u"Work_user_extra"}){
            try{s.getPropertyValue(missing);assert(false);}catch(UnknownPropertyException const&){}
        }
        s.getPropertyValue(u"Nested_user");
        assert(s.directHandle%4==0 && !s.m_pPropHelp);
        s.m_lPaths[u"Work_user"]={u"Work_user",true,{},{},u"custom"};
        update();
        assert(s.getPropertyValue(u"Work_user")==u"Work_user" && s.m_pPropHelp);
        s.m_lPaths.erase(u"Work_user");
        update();
        assert(s.getPropertyValue(u"Work_user")==u"user" && !s.m_pPropHelp);
    }

}
