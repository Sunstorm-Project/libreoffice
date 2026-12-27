// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <climits>
using sal_Int32=int;
constexpr size_t SAL_MAX_INT32=INT_MAX;
using OUString=std::u16string;
struct LengthContentsCompare
// MAP
namespace css::uno {
template<class T> struct Sequence: std::vector<T> {
    using std::vector<T>::vector;
    T* getArray(){return this->data();}
};
}
namespace rtl {
template<class T> struct Reference {
    T* p;
    Reference(T* v=nullptr):p(v){}
    bool is()const{return p;}
    void set(T* t){p=t;}
    T* operator->()const{return p;}
};
}
namespace osl {struct MutexGuard {explicit MutexGuard(int){}};}
struct Data {static constexpr int NO_LAYER=-1;};
struct Node;
struct NodeMap: config_map<Node*> {
    size_t count251()const{return size();}
    size_t existing251(const OUString& k)const{return count(k);}
    void keys251(auto f)const{for(auto& item:*this)f(item.first);}
};
struct Node {
    NodeMap members;
    NodeMap& getMembers(){return members;}
    int getMandatory(){return -1;}
    int getFinalized(){return -1;}
    void setMandatory(int n){assert(n==-1);}
};
struct Modifications {
    unsigned count=0;
    void add(const std::vector<OUString>&){++count;}
    void addModification(const std::vector<OUString>& p){add(p);}
};
struct Access;
struct ChildAccess {
    Access* parent;
    OUString name;
    Node* node;
    int refs=1,commits=0;
    int acquireCounting(){return ++refs;}
    void releaseNondeleting(){--refs;}
    void setNode(const rtl::Reference<Node>& n){node=n.p;}
    Node* getNode(){return node;}
    bool isFinalized(){return false;}
    void commitChanges(bool,Modifications*){}
    void committed(){++commits;}
    Access* getParentAccess(){return parent;}
    const OUString& getNameInternal(){return name;}
};
struct Access {
    using WeakChildMap=config_map<ChildAccess*>;
    struct ModifiedChild {rtl::Reference<ChildAccess> child; bool directlyModified;};
    using ModifiedChildren=config_map<ModifiedChild>;
    // FIELDS
    Node node;
    Modifications components_;
    int mutex=0,*lock_=&mutex;
    bool thisIs(int){return true;}
    static constexpr int IS_ANY=1;
    void checkLocalizedPropertyAccess(){}
    Node* getNode(){return &node;}
    std::vector<OUString> getAbsolutePath(){return {};}
    void releaseChild(const OUString&,ChildAccess* expected=nullptr);
    rtl::Reference<ChildAccess> getModifiedChild(ModifiedChildren::value_type const*);
    css::uno::Sequence<OUString> getElementNames();
    bool isAllChildrenEmpty();
    void commitChildChanges(bool,Modifications*);
    rtl::Reference<ChildAccess> child251(const OUString&,const rtl::Reference<Node>&);
    ChildAccess replacement{};
    rtl::Reference<ChildAccess> createUnmodifiedChild(const OUString& name, const rtl::Reference<Node>& n){
        replacement={this,name,n.p};
        cachedChildren_.put(name,&replacement);
        return &replacement;
    }
};
// METHODS
int main(){
    Access a;
    Node before,after;
    ChildAccess old{&a,u"one",&before},other{&a,u"two",&before};
    auto& weak=a.cachedChildren_;
    for(unsigned i=0;i<185;++i){
        auto p=a.child251(u"one",&before);
        assert(p.is() && !weak.more && !a.modifiedChildren_);
        assert(a.child251(u"one",&after).p==p.p && p->node==&after);
        a.releaseChild(u"one",p.p);
        assert(!weak.first && !weak.more);
    }
    weak.put(old.name,&old);
    weak.put(other.name,&other);
    assert(weak.more && weak.find(other.name)==&other);
    old.refs=0;
    auto live=a.child251(old.name,&after);
    assert(live.p!=&old && old.refs==0);
    a.releaseChild(old.name,&old);
    assert(weak.find(old.name)==live.p);
    a.releaseChild(old.name);
    assert(weak.find(other.name)==&other && !weak.more);
    a.releaseChild(other.name);
    assert(!weak.first);
    config_map<ChildAccess*> model;
    std::vector<OUString> keys{u"",u"a",u"ab",u"b",u"abc",u"abcde",u"é",OUString(u"a\0b",3)};
    unsigned seed=1;
    for(unsigned n=0;n<30000;n++){
        seed=seed*1664525u+1013904223u;
        const auto& k=keys[(seed>>12)%keys.size()];
        auto candidate=(seed&64)?&old:&other;
        if(seed&1024){
            weak.put(k,candidate);
            model[k]=candidate;
        }else{
            if(seed&16) candidate=nullptr;
            a.releaseChild(k,candidate);
            auto i=model.find(k);
            if(i!=model.end() && (!candidate || candidate==i->second)) model.erase(i);
        }
        for(const auto& key:keys){
            auto i=model.find(key);
            assert(weak.find(key)==(i==model.end()?nullptr:i->second));
        }
        assert(bool(weak.more)==(model.size()>1));
    }
    for(auto& key:keys)a.releaseChild(key);
    assert(!weak.first && !weak.more);
    Modifications log;
    assert(a.isAllChildrenEmpty() && a.getElementNames().empty());
    a.commitChildChanges(true,&log);
    assert(!a.modifiedChildren_);
    a.node.members.emplace(u"one",&before);
    old.parent=nullptr;
    a.editChildren251()[old.name]={&old,true};
    assert(a.isAllChildrenEmpty() && a.getElementNames().empty());
    ChildAccess aa{&a,u"aa",&after}, b{&a,u"b",&before};
    a.editChildren251()[aa.name]={&aa,true};
    a.editChildren251()[b.name]={&b,true};
    assert(!a.isAllChildrenEmpty());
    assert((a.getElementNames()==std::vector<OUString>{u"b",u"aa"}));
    a.commitChildChanges(true,&log);
    assert(log.count==3 && old.commits==1 && aa.commits==1 && b.commits==1);
    assert(!a.modifiedChildren_ && a.node.members.size()==2 && a.node.members.at(aa.name)==&after);
    aa.name=u"renamed";
    a.editChildren251()[u"aa"]={&aa,true};
    a.commitChildChanges(false,&log);
    assert(log.count==3 && a.node.members.contains(u"aa") && !a.modifiedChildren_);
    std::cout<<"185 sequential child lifetimes, weak replacement, sibling promotion and transaction checks passed\n";
}
