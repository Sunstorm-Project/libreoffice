// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
#include <tuple>
#include <utility>
using sal_Int32=int;
using sal_Unicode=char16_t;
struct OUString:std::u16string {
    using std::u16string::u16string;
    OUString(std::u16string s):std::u16string(std::move(s)){}
    int getLength()const{return size();}
    bool isEmpty()const{return empty();}
    bool startsWith(const char*)const{return starts_with(u"/");}
    OUString copy(int i,int n)const{return substr(i,n);}
    int indexOf(char16_t c,int i)const{return static_cast<int>(find(c,i));}
};
int parsed, acquired, live;
bool decode(const OUString& s,int i,int j,OUString* out){
    *out=s.substr(i,j-i);
    return true;
}
struct Data {
    static int parseSegment(const OUString&,int,OUString*,bool*,OUString*);
    static bool equalTemplateNames(const OUString& a,const OUString& b){return a==b;}
};
// SEGMENT
namespace rtl {
template<class T> struct Reference {
    T* p;
    Reference(T* v=nullptr):p(v){if(p){++acquired;p->acquire();}}
    Reference(const Reference& r):Reference(r.p){}
    Reference(Reference&& r):p(std::exchange(r.p,nullptr)){}
    Reference& operator=(Reference r){std::swap(p,r.p);return *this;}
    ~Reference(){if(p)p->release();}
    bool is()const{return p;}
    T* get()const{return p;}
    T* operator->()const{return p;}
};
}
namespace css::uno {using Any=OUString;}
struct Node {
    enum Kind {KIND_LOCALIZED_PROPERTY,KIND_SET,GROUP};
    Kind kind(){return KIND_SET;}
    void acquire(){}
    void release(){}
};
struct SetNode:Node {bool isValidTemplate(const OUString& s){return s==u"Item";}} node;
struct Components {static bool allLocales(int){return false;}};
struct ChildAccess;
std::vector<OUString> trace;
bool edited;
struct Access {
    bool before(const OUString&,rtl::Reference<ChildAccess>*,css::uno::Any*);
    bool after(const OUString&,rtl::Reference<ChildAccess>*,css::uno::Any*);
    int refs=1;
    virtual ~Access()=default;
    void acquire(){++refs;}
    void release(){if(!--refs)delete this;}
    rtl::Reference<Access> getRootAccess(){return this;}
    int getLocale(){return 0;}
    std::vector<OUString> getAbsolutePath(){return {u"root"};}
    rtl::Reference<Node> getNode(){return &node;}
    bool hasChild251(const OUString& s){trace.push_back(s);return s!=u"missing";}
    bool getByNameFast(const OUString& s,OUString& value){
        if(!hasChild251(s))return false;
        value=edited?u"changed":s;
        return true;
    }
    rtl::Reference<ChildAccess> getChild(const OUString&);
};
struct ChildAccess:Access {
    OUString name;
    explicit ChildAccess(const OUString& s):name(s){refs=0;++live;}
    ~ChildAccess(){--live;}
    bool isValue(){return name==u"value";}
    OUString asValue(){return name;}
};
rtl::Reference<ChildAccess> Access::getChild(const OUString& s){
    trace.push_back(s);
    return s==u"missing"?nullptr:new ChildAccess(s);
}
// CONTROL
// TRIAL
int main(){
    Access root;
    int cases=0;
    for(bool pending:{false,true})
    for(OUString path:std::vector<OUString>{u"",u"value",u"missing",u"Å",u"*",u"a]",
        OUString(u"a\0b",3),u"group/value",u"a/b/group/value",u"value/",u"value/b",
        u"group/",u"a//b",u"/root/group/value",u"/other/value",u"Item['x/y']/value",
        u"*['value']",u"['value']",u"bad['x']",u"a[",u"a['x']z",u"missing/value"})
    for(int mode=0;mode<3;++mode){
        edited=pending;
        auto run=[&](auto method){
            trace.clear(); parsed=acquired=0;
            rtl::Reference<ChildAccess> result;
            OUString value;
            bool ok=(root.*method)(path,mode==2?&result:nullptr,mode==1?&value:nullptr);
            return std::make_tuple(ok,trace,value,result.is(),result.is()?result->name:OUString());
        };
        auto expected=run(&Access::before);
        assert(live==0 && root.refs==1);
        int calls=parsed, refs=acquired;
        assert(run(&Access::after)==expected);
        assert(live==0 && root.refs==1 && acquired<=refs && parsed<=calls);
        if(mode!=2 && path.find_first_of(u"/[")==OUString::npos)
            assert(calls==1 && !parsed && !acquired);
        if(path==u"a/b/group/value")assert(acquired<refs);
        ++cases;
    }
    std::printf("%d path comparisons passed\n",cases);
}
