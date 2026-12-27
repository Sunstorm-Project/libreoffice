// SPDX-License-Identifier: MPL-2.0
// Source fragments are inserted by check-path-storage251.py.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <string_view>
#include <vector>
using sal_Int32 = int;
using sal_Bool = unsigned char;
#define SAL_CALL
struct OUString : std::u16string {
    using std::u16string::u16string;
    OUString() = default;
    OUString(std::u16string const& s):std::u16string(s){}
    bool isEmpty() const {return empty();}
    int indexOf(char c) const {return int(find(c));}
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
struct UnknownPropertyException {
    UnknownPropertyException()=default;
    explicit UnknownPropertyException(const OUString&){}
};
struct Property {OUString Name; int Handle=0, Type=0, Attributes=0;};
namespace PropertyAttribute { constexpr int BOUND=1, READONLY=2; }
}
using css::beans::UnknownPropertyException;
namespace css::uno {
using Any=OUString;
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    auto getArray(){return this->data();}
    auto getConstArray() const {return this->data();}
    int getLength() const {return this->size();}
};
}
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
constexpr int IDGROUP_COUNT=4;
const OUString POSTFIX_INTERNAL_PATHS=u"_internal",POSTFIX_USER_PATHS=u"_user",POSTFIX_WRITE_PATH=u"_writable";
struct PathSettings {
    struct PathInfo {
        OUString sPathName;
        bool bIsReadonly;
        std::vector<OUString> lInternalPaths,lUserPaths;
        OUString sWritePath;
    };
    std::map<OUString,PathInfo> m_lPaths;
    css::uno::Sequence<OUString> m_pathNames;
    css::uno::Sequence<sal_Bool> m_readOnly251;
    std::mutex m_infoMutex251,m_aMutex;
    std::unique_ptr<cppu::OPropertyArrayHelper> m_pPropHelp;
    cppu::IPropertyArrayHelper& getInfoHelper();
    void impl_rebuildPropertyDescriptor(std::unique_lock<std::mutex>&);
    OUString getPropertyValue(OUString const&);
    static OUString impl_convertPath2OldStyle(const PathInfo&);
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
    PathSettings provider;
    auto refresh=[&]{
        std::unique_lock g(provider.m_aMutex);
        provider.impl_rebuildPropertyDescriptor(g);
        assert(!provider.m_pPropHelp);
    };
    auto insert=[&](OUString name,bool locked,OUString value){
        provider.m_lPaths[name]={name,locked,{},{},value};
    };
    insert(u"Work",false,u"working");
    insert(u"Template",true,u"templates");
    refresh();
    for (int n=0;n<3;++n) {
        assert(provider.getPropertyValue(u"Work")==u"working");
        try { provider.getPropertyValue(u"Basic"); assert(false); }
        catch(UnknownPropertyException const&) {}
    }
    assert(!provider.m_pPropHelp && !OUStringBuffer::allocations);
    for(int pass=0;pass<3;++pass){
        if(pass==1)insert(u"Addin",false,u"plugins");
        if(pass==2)provider.m_lPaths.erase(u"Template");
        refresh();
        assert(provider.getPropertyValue(u"Work")==u"working");
        assert(!provider.m_pPropHelp);
        assert(provider.getPropertyValue(u"Work_writable")==u"Work_writable");
        auto& info=provider.getInfoHelper();
        assert(cppu::OPropertyArrayHelper::builds==pass+1);
        assert(info.properties.size()==4*provider.m_lPaths.size());
        for(auto const& field:info.properties){
            auto const& key=provider.m_pathNames.at(field.Handle/4);
            int group=field.Handle%4;
            assert((field.Name==key+std::array<OUString,4>({u"",u"_internal",u"_user",u"_writable"})[group]));
            assert(field.Type==(group==1||group==2?2:1));
            assert(field.Attributes==((group==1||provider.m_lPaths.at(key).bIsReadonly)?3:1));
        }
    }
    using List=std::vector<OUString>;
    std::array<List,6> lists={List{},List{u""},List{u"x"},List{u"",u"x"},List{u"x",u""},List{u"x",u"y"}};
    for(auto& left:lists)for(auto& right:lists)for(auto write:{u"",u"w"}){
        PathSettings::PathInfo path{u"Work",false,left,right,write};
        assert(provider.impl_convertPath2OldStyle(path)==baseline(path));
    }
}
