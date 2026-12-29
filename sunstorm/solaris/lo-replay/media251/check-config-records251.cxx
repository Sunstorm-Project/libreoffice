// SPDX-License-Identifier: MPL-2.0
#include "compact251.hxx"
#include <cassert>
#include <iostream>
#include <string>
using namespace configmgr;
using sal_Int32 = int;
using OUString = std::u16string;
OUString operator""_ustr(const char16_t* p,size_t n){return {p,n};}
namespace css::uno {
struct RuntimeException { explicit RuntimeException(const OUString&){} };
using Any = std::string;
template<class T> struct Sequence {
    static inline int empty=0,live=0;
    std::vector<T> v;
    Sequence(){++empty;++live;}
    explicit Sequence(int n):v(n){++live;}
    Sequence(const T* p,int n):v(p,p+n){++live;}
    Sequence(std::initializer_list<T> l):v(l){++live;}
    Sequence(const Sequence& s):v(s.v){++live;}
    ~Sequence(){--live;}
    Sequence& operator=(Sequence&& s){v.swap(s.v);return *this;}
    bool hasElements()const{return !v.empty();}
    int getLength()const{return int(v.size());}
    auto const& operator[](int n)const{return v.at(n);}
    auto getConstArray()const{return v.data();}
    auto getArray(){return v.data();}
};
}
using Values=css::uno::Sequence<css::uno::Any>;
using Keys=css::uno::Sequence<OUString>;
namespace rtl { template<class T> using Reference=std::shared_ptr<T>; }
namespace xmlreader { struct Span { const char* begin;int length; }; }
enum Type {TYPE_STRING,TYPE_STRING_LIST,TYPE_BOOLEAN};
struct Node {
    enum { KIND_PROPERTY=1 };
    int kind()const{return KIND_PROPERTY;}
    static bool staticized251(){return false;}
};
struct PropertyNode : Node {
    Type type;
    std::string def="default";
    Type getStaticType()const{return type;}
    auto localValue251()const{return &def;}
    int getFinalized()const{return -1;}
    int getLayer()const{return 0;}
};
struct NodeMap {
    bool owner251=false;
    bool empty()const{return true;}
    void take251(NodeMap&){}
};
struct Data {
    static constexpr int NO_LAYER=-1;
    int recordText251=0;
    struct {unsigned indexed=0,types=0,predicates=0,urls=0,reuse=0;} discovery251;
};
struct RecordContext251 {
    Data* data;
    struct Schema {
        PropertyNode nodes[3];
        bool is()const{return true;}
        Schema* operator->(){return this;}
        Schema& getMembers(){return *this;}
        Node* defaultField251(const OUString& key){
            Type t = key==u"Preferred" ? TYPE_BOOLEAN :
                key==u"URLPattern" || key==u"Extensions" || key==u"Flags" ? TYPE_STRING_LIST : TYPE_STRING;
            nodes[t].type=t;return &nodes[t];
        }
    } schema;
    int layer=1;
    struct Fields {int count; Node const* defaults[6];};
    std::unique_ptr<Fields> fields;
};
#include "state.inc"
struct ValueReader251 {
    explicit ValueReader251(int*){}
    std::string field251(Type,xmlreader::Span s,bool){return {s.begin,size_t(s.length)};}
    void finish251(int&){}
};
bool sharedKey251(Data&,bool,std::string_view,std::string&){return false;}
std::string flagList251(ValueReader251&,std::string_view s){return std::string(s);}
void markTypeRead251(const char*,unsigned){}
Values mediaField251(FilterRecord251&){return {};}
struct GroupNode {
    GroupState251 state251_;
    OUString templateName_;
    int loads=0;
    auto pending251(){return state251_.deferred();}
    Values discovery251(const Keys&);
    void loadRecord251(const Keys*);
    void clear(){
#ifdef TRIAL
        state251_.clearStandard251();
#else
        pending251()->standard=Values();
#endif
        state251_.scanned=false;
    }
};
static int numbers=0;
#include "read.inc"
void GroupNode::loadRecord251(const Keys* keys){
    ++loads;
#ifdef TRIAL
    auto v=standardFields251(*pending251(),*keys);
    assert(v.hasElements());
    state251_.remember251(v);
#else
    assert(standardFields251(*pending251(),*keys));
#endif
}
static void exercise(){
    Data d;
    auto filters=std::make_shared<RecordContext251>(),types=std::make_shared<RecordContext251>();
    filters->data=types->data=&d;
    Keys filter{u"Type",u"FilterService",u"DocumentService",u"Flags"};
    Keys type{u"PreferredFilter",u"DetectService",u"URLPattern",u"Extensions",u"Preferred",u"ClipboardFormat"};
    Keys url{u"URLPattern",u"Extensions",u"Preferred"};
    std::vector<std::string> rows;
    std::string line;
    while(std::getline(std::cin,line))rows.push_back(line);
    std::vector<std::unique_ptr<GroupNode>> groups;
    int labels=0, projected=0;
    for(auto& row:rows){
        xmlreader::Span span{row.data()+1,int(row.size()-1)};
        if(row[0]=='0'){
            auto& g=*groups.at(labels++);
            auto& next=g.pending251()->first.next;
            next.reset(new FilterPart251{filters,span,{}});
            g.clear();
        }else{
            auto& g=*groups.emplace_back(std::make_unique<GroupNode>());
            bool t=row[0]=='6';
            g.templateName_=t?u"org.openoffice.TypeDetection.Types:Type":u"org.openoffice.TypeDetection.Filter:Filter";
            g.state251_.defer(t?types:filters,span,true);
        }
    }
    assert(labels==238 && groups.size()==428);
    const int startup=Values::empty;
    for(auto& g:groups){
        if(g->pending251()->first.context==types){
            auto v=g->discovery251(url);
            assert(v.getLength()==3 && !g->loads);
            ++projected;
        }
    }
    assert(projected==185 && d.discovery251.urls==185);
    std::cout<<"Empty sequences on admission "<<startup<<", URL projections "<<Values::empty-startup<<std::endl;
#ifdef TRIAL
    assert(startup==0 && Values::empty==0);
#else
    assert(startup==666 && Values::empty==851);
#endif
    numbers=0;
    std::vector<std::string> predicates;
    for(auto& g:groups){
        if(g->pending251()->first.context!=types)continue;
        for(auto key:{u"Extensions",u"ClipboardFormat"}){
            auto v=g->discovery251(Keys{key});
            assert(v.getLength()==1 && !g->loads);
            predicates.push_back(v[0]);
        }
    }
    std::cout<<"370 single-property reads decoded "<<numbers<<" numbers"<<std::endl;
#ifdef TRIAL
    assert(numbers==370*2);
#else
    assert(numbers==370*13);
#endif
    // A single property may be the first query. A long XML header must
    // never truncate an offset into a different column.
    for(int padding:{0,300}){
        auto span=groups.back()->pending251()->first.span;
        std::string raw(span.begin,span.length);
        raw.insert(raw.find(" sst-fields251"),padding,' ');
        GroupNode g;
        g.templateName_=groups.back()->templateName_;
        g.state251_.defer(types,{raw.data(),int(raw.size())},true);
        numbers=0;
        assert(g.discovery251(Keys{u"Extensions"})[0]==predicates.at(368));
        assert(numbers==13);
        assert(g.discovery251(Keys{u"ClipboardFormat"})[0]==predicates.at(369));
#ifdef TRIAL
        assert(numbers==(padding ? 26 : 15));
        if(!padding){
            auto pos=g.state251_.positions.extensions;
            char saved=raw.at(pos);
            raw[pos]='!';
            try { g.discovery251(Keys{u"Extensions"}); assert(false); }
            catch(const css::uno::RuntimeException&){}
            raw[pos]=saved;
            assert(g.discovery251(Keys{u"Extensions"})[0]==predicates.at(368));
        }
#endif
    }
    auto value=predicates.begin();
    auto& bad=*groups.back();
    auto& span=bad.pending251()->first.span;
    --span.length;
    try { bad.discovery251(Keys{u"Extensions"}); assert(false); } catch(const css::uno::RuntimeException&){}
    try { bad.discovery251(url); assert(false); } catch(const css::uno::RuntimeException&){}
    ++span.length;
    assert(bad.discovery251(url).getLength()==3 && !bad.loads);
    int ordinal=0;
    for(auto& g:groups){
        bool t=g->pending251()->first.context==types;
        auto& keys=t?type:filter;
        auto a=g->discovery251(keys);
        auto b=g->discovery251(keys);
        assert(a.v==b.v && g->discovery251(keys).v==a.v && g->loads==(t?2:1));
        if(t){
            auto v=g->discovery251(url);
            assert(*value++==a[3]);
            assert(*value++==a[5]);
            assert(std::equal(v.v.begin(),v.v.end(),a.v.begin()+2));
        }
        g->clear();
        assert(g->discovery251(keys).v==a.v);
        if(t)assert(g->discovery251(keys).v==a.v);
        if(++ordinal%2==0)continue;
        NodeMap complete;
        g->state251_.publish(complete);
        assert(!g->pending251() && !g->discovery251(keys).hasElements());
    }
    assert(value==predicates.end());
}
int main(){
    exercise();
    assert(!Values::live);
#ifdef TRIAL
    assert(Pages251<FilterPart251>::pool().index.empty());
#endif
}
