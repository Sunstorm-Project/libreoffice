// SPDX-License-Identifier: MPL-2.0
#include <atomic>
#include <cassert>
#include <iostream>
#include <memory>
#include <string>
#include <vector>
using SfxFilterFlags=unsigned;
using sal_Int32=int;
using OUStringLiteral=const char16_t*;
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const {return empty();}
    int indexOf(const char* s) const {assert(std::string_view(s)==": ");return find(u": ");}
    auto subView(int n) const {return std::u16string_view(*this).substr(n);}
    bool equalsIgnoreAsciiCase(std::u16string_view rhs) const {
        if(size()!=rhs.size()) return false;
        for(size_t i=0;i<size();++i)
            if(std::tolower(at(i))!=std::tolower(rhs[i])) return false;
        return true;
    }
};
OUString operator""_ustr(const char16_t* s,size_t n){return {s,n};}
#define SAL_WARN(a,b) ((void)0)
#define SAL_CALL
namespace css {
namespace lang {struct EventObject{};}
namespace frame {struct XTerminateListener{};}
}
namespace comphelper {
struct WeakComponentImplHelperBase {void disposing(){}};
template<class> struct WeakComponentImplHelper : WeakComponentImplHelperBase {
    virtual void disposing(const css::lang::EventObject&)=0;
    virtual void queryTermination(const css::lang::EventObject&)=0;
    virtual void notifyTermination(const css::lang::EventObject&)=0;
};
}
// LISTENER
struct SfxFilter {
    OUString name;
    unsigned flags;
    unsigned GetFilterFlags() const {return flags;}
    const OUString& GetFilterName() const {return name;}
};
using SfxFilterList_Impl=std::vector<std::shared_ptr<const SfxFilter>>;
SfxFilterList_Impl values, local;
SfxFilterList_Impl* pFilterArr;
bool bFirstRead, missing, throwing, reenter;
int requests, reads, ext;
void CreateFilterArr(){pFilterArr=&values;}
namespace container {struct XNameAccess{} access;}
namespace lang {
struct XMultiServiceFactory {
    container::XNameAccess* createInstance(const OUString& name){
        ++requests;
        if(throwing)throw 7;
        if(reenter && requests==2) values.push_back(std::make_shared<SfxFilter>(u"added",3));
        if(name==u"com.sun.star.document.FilterFactory")assert(requests==1);
        else assert(name==u"com.sun.star.document.TypeDetection");
        return missing?nullptr:&container::access;
    }
} factory;
}
namespace comphelper {auto getProcessServiceFactory(){return &lang::factory;}}
namespace uno {
enum { UNO_QUERY };
struct RuntimeException {explicit RuntimeException(OUString){}};
template<class T> struct Reference {
    T* p=nullptr;
    Reference()=default;
    Reference(T* t):p(t){}
    bool is() const {return p;}
    void set(T* t,int){p=t;}
    T* operator->() const {return p;}
};
}
namespace SfxFilterContainer {
void ReadSingleFilter_Impl(const OUString& name,uno::Reference<container::XNameAccess> types,
                           uno::Reference<container::XNameAccess> filters,bool update){
    assert(types.is() && filters.is() && !update);
    ++reads;
    if(name==u"new")values.push_back(std::make_shared<SfxFilter>(name,3));
}
}
struct Matcher {
    struct {SfxFilterList_Impl* pList;} m_rImpl{};
    // MATCHER
};
OUString GetRecommendedExtension(const OUString& name,const uno::Reference<container::XNameAccess>& x){
    if(name.isEmpty() || !x.is())return {};
    ++ext;
    return name;
}
void warning(bool preused,bool equalUI,const OUString& aType,const OUString& aDefType) {
    int aPreusedFilterName=preused,aFilterName=1,aUIName=equalUI,aDefUIName=1;
    // WARNING
        assert(aExtension==(missing ? OUString() : aType));
        assert(aDefExtension==(missing ? OUString() : aDefType));
    }
}
int main(){
    Matcher m;
    auto first=std::make_shared<SfxFilter>(u"ODF",1);
    auto second=std::make_shared<SfxFilter>(u"odf",3);
    local={second};
    unsigned cases=0;
    for(bool partial:{false,true})for(auto name:{u"ODF",u"oDf",u"legacy: odf",u"new",u"absent",u"added"})
        for(unsigned must=0;must<4;++must)for(unsigned avoid=0;avoid<4;++avoid){
            bFirstRead=partial;
            m.m_rImpl.pList=partial ? nullptr : &local;
            auto run=[&](bool changed){
                values={first,second};
                CreateFilterArr();
                requests=reads=0;
                reenter=OUString(name)==u"added";
                auto p=changed ? m.current(name,must,avoid) : m.original(name,must,avoid);
                if(changed && (p==first || p==second))assert(!requests);
                if(!partial)assert(!requests);
                return p ? std::pair{p->name,p->flags} : std::pair{OUString(),0u};
            };
            auto expected=run(false);
            auto expectedReads=reads;
            assert(expected==run(true) && reads==expectedReads);
            ++cases;
        }
    bFirstRead=true;m.m_rImpl.pList=nullptr;
    values.clear();pFilterArr=nullptr;requests=reads=0;missing=true;reenter=false;
    try { m.current(u"new",0,0);assert(false); } catch(const uno::RuntimeException&) {}
    requests=0;missing=false;throwing=true;
    try { m.current(u"new",0,0);assert(false); } catch(int n){assert(n==7);}
    throwing=false;requests=0;
    assert(m.current(u"new",0,0) && reads==1 && requests==2);
    for(bool fail:{false,true})for(bool same:{false,true})for(bool prior:{false,true})
        for(OUString a:{u"",u"x",u"y"})for(OUString b:{u"",u"x",u"y"}){
            requests=ext=0;missing=fail;warning(prior,same,a,b);
            bool needed=!prior && !same && (!a.empty() || !b.empty());
            assert(requests==int(needed));
            assert(ext==((!needed||fail)?0:1+int(!a.empty() && !b.empty() && a!=b)));
            ++cases;
        }
    TerminateDetection listener;
    listener.notifyTermination({});listener.disposing({});
    assert(!listener.cancelled251());
    listener.queryTermination({});assert(listener.cancelled251());
    std::cout<<cases<<" matcher and warning cases, missing provider, reentry, retry and cancellation passed\n";
}
