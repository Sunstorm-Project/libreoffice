// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
#include <tuple>
#include <set>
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
int scans, parsed, acquired, live, wrappers, reads, descriptors;
bool decode(const OUString& s,int i,int j,OUString* out){
    *out=s.substr(i,j-i);
    return true;
}
struct Data {
    // SCAN
    static int trialSegment(const OUString&,int,OUString*,bool*,OUString*,int=-1);
    static int parseSegment(const OUString&,int,OUString*,bool*,OUString*);
    static bool equalTemplateNames(const OUString& a,const OUString& b){return a==b;}
};
// SEGMENT
namespace rtl {
template<class T> struct Reference {
    T* p;
    Reference(T* v=nullptr):p(v){if(p)p->acquire();}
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
std::vector<OUString> trace;
bool edited;
struct Node {
    enum Kind {KIND_LOCALIZED_PROPERTY,KIND_SET,KIND_GROUP,KIND_PROPERTY};
    Kind type=KIND_SET;
    Kind kind(){return type;}
    bool hasDescriptor()const{return trace.back()==u"descriptor";}
    void acquire(){}
    void release(){}
    bool contains251(const OUString& s){trace.push_back(s);return s!=u"missing";}
    rtl::Reference<Node> getMember(const OUString& s);
    rtl::Reference<Node> groupLeaf251(std::u16string_view s,bool){
        assert(kind()==KIND_GROUP);
        return getMember(OUString(s));
    }
};
struct SetNode:Node {bool isValidTemplate(const OUString& s){return s==u"Item";}} node;
Node group{Node::KIND_GROUP}, scalar{Node::KIND_PROPERTY}, locale{Node::KIND_LOCALIZED_PROPERTY};
rtl::Reference<Node> Node::getMember(const OUString& s){
    if(!contains251(s))return {};
    if(s==u"value" || s==u"descriptor")return &scalar;
    if(s==u"group" || s==u"branch")return &group;
    if(s==u"locale")return &locale;
    return &node;
}
struct Components {static bool allLocales(int){return false;}};
struct ChildAccess;
struct Access {
    bool before(const OUString&,rtl::Reference<ChildAccess>*,css::uno::Any*);
    bool after(const OUString&,rtl::Reference<ChildAccess>*,css::uno::Any*);
    int refs=1;
    int components_=0;
    std::set<OUString> cachedChildren_,modifiedChildren_;
    Node* item=&node;
    rtl::Reference<ChildAccess> child251(const OUString&,const rtl::Reference<Node>&);
    virtual ~Access()=default;
    void acquire(){++acquired;++refs;}
    void release(){if(!--refs)delete this;}
    rtl::Reference<Access> getRootAccess(){return this;}
    int getLocale(){return 0;}
    std::vector<OUString> getAbsolutePath(){return {u"root"};}
    rtl::Reference<Node> getNode(){return item;}
    bool hasChild251(const OUString& s){trace.push_back(s);return s!=u"missing";}
    bool getByNameFast(const OUString& s,OUString& value){
        if(!hasChild251(s))return false;
        if(s==u"descriptor")++descriptors;
        value=edited && (s==u"value" || s==u"descriptor")?u"changed":s;
        return true;
    }
    rtl::Reference<ChildAccess> getChild(const OUString&);
};
struct ChildAccess:Access {
    OUString name;
    explicit ChildAccess(const OUString& s):name(s){refs=0;++live;++wrappers;}
    ~ChildAccess(){--live;}
    static bool asSimpleValue(const rtl::Reference<Node>& n,OUString& v,int&){
        if(n->kind()!=Node::KIND_PROPERTY)return false;
        ++reads;
        if(n->hasDescriptor()){assert(live>0);++descriptors;}
        v=edited?u"changed":trace.back();
        return true;
    }
    bool isValue(){return item->kind()==Node::KIND_PROPERTY || item==&locale;}
    OUString asValue(){return name;}
};
rtl::Reference<ChildAccess> Access::child251(const OUString& s,const rtl::Reference<Node>& n){
    auto child=new ChildAccess(s);
    child->item=n.get();
    return child;
}
rtl::Reference<ChildAccess> Access::getChild(const OUString& s){
    auto n=getNode()->getMember(s);
    if(!n.is())return {};
    return child251(s,n);
}
// CONTROL
// TRIAL
int main(){
    Access root;
    int cases=0;
    int saved=0, oldScans=0, newScans=0;
    for(int state:{0,1,2})
    for(bool pending:{false,true})
    for(OUString path:std::vector<OUString>{u"",u"value",u"missing",u"Å",u"*",u"a]",
        OUString(u"a\0b",3),u"group/value",u"a/b/group/value",u"value/",u"value/b",
        u"group/",u"group/branch",u"group/locale",u"group/descriptor",
        u"group/missing",OUString(u"group/a\0b",9),u"group/日本語",u"group/value/",u"group/value/extra",u"group//",u"group/x[y",
        u"group/branch/value",u"group/Item['a']",u"group/['value']",u"locale/*en",u"a//b",u"/root/group/value",u"/other/value",u"Item['x/y']/value",
        u"*['value']",u"['value']",u"bad['x']",u"a[",u"a['x']z",u"missing/value"})
    for(int mode=0;mode<3;++mode){
        edited=pending;
        root.cachedChildren_.clear();
        root.modifiedChildren_.clear();
        if(state==1)root.cachedChildren_.insert(u"group");
        if(state==2)root.modifiedChildren_.insert(u"group");
        auto run=[&](auto method){
            trace.clear(); scans=parsed=acquired=wrappers=reads=descriptors=0;
            rtl::Reference<ChildAccess> result;
            OUString value;
            bool ok=(root.*method)(path,mode==2?&result:nullptr,mode==1?&value:nullptr);
            return std::make_tuple(ok,trace,value,descriptors,result.is(),result.is()?result->name:OUString());
        };
        auto expected=run(&Access::before);
        assert(live==0 && root.refs==1);
        oldScans+=scans;
        int previous=scans, calls=parsed, refs=acquired, old=wrappers;
        assert(run(&Access::after)==expected);
        newScans+=scans;
        if(path==u"a/b/group/value")assert(scans==4);
        assert(scans==previous); // Lookahead must never repeat a delimiter scan.
        assert(live==0 && root.refs==1 && acquired<=refs && parsed<=calls);
        if(mode!=2 && path.find_first_of(u"/[")==OUString::npos)
            assert(calls==1 && !parsed && !acquired);
        if(path==u"a/b/group/value")assert(acquired<refs);
        if(path==u"group/value" && mode!=2){
            assert(old==1 && wrappers==(state?1:0));
            assert(reads==(mode==1 && state==0));
        }
        if(path==u"group/descriptor"){
            assert(descriptors==(mode==1));
            if(mode==1)assert(wrappers==old);
        }
        if(mode==2)assert(wrappers==old);
        if(wrappers<old)saved+=old-wrappers;
        ++cases;
    }
    std::printf("Delimiter scans control %d, trial %d\n",oldScans,newScans);
    std::printf("%d path comparisons passed, %d temporary accessors avoided\n",cases,saved);
}
