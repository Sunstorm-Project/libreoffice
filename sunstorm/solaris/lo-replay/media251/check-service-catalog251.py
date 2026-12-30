"""Compare indexed and ordinary service resolution for the two staged registries."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
helpers = runpy.run_path(str(root/'service-names.py'))
generate = runpy.run_path(str(root/'media251/service-bank251.py'))['catalog']
source = generate(Path(sys.argv[1]))
records = []
components = {}
component = 0
for part in ('services.rdb', 'services/services.rdb'):
    for node in ET.parse(Path(sys.argv[1])/part).getroot():
        component += 1
        for impl in node:
            components[impl.attrib['name']] = component
            records.append(('N', impl.attrib['name'], impl.get('constructor', ''),
                            impl.get('single-instance', 'false')))
            for child in impl:
                tag = child.tag.rsplit('}', 1)[-1]
                records.append(({'service':'S', 'singleton':'T'}[tag], child.attrib['name'], '', ''))
if not records or any(not v.isascii() or '\n' in v for row in records for v in row):
    raise ValueError('unexpected input')

program = r'''
#include <algorithm>
#include <boost/container/vector.hpp>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <vector>
using sal_Int32 = int;
constexpr int RTL_TEXTENCODING_ASCII_US = 0;
struct OUString : std::u16string {
    using std::u16string::u16string;
    OUString(std::u16string value):std::u16string(std::move(value)){}
    OUString() = default;
    static inline int failDecode = 0;
    OUString(const char* p, int n, int) {
        if (failDecode && !--failDecode) throw std::bad_alloc();
        while (n--) push_back(*p++);
    }
    bool isEmpty() const {return empty();}
    int getLength() const { return int(size()); }
    // Used only by the older benchmark control.
    int hashCode() const { return 0; }
};
OUString operator""_ustr(const char16_t* p, size_t n) {return OUString(p,n);}
namespace css::uno {struct RuntimeException {OUString message;};}
struct OString : std::string {
    using std::string::string;
    OString(std::string s = {}):std::string(s){}
    bool isEmpty() const { return empty(); }
    OString replace(char a, char b) const {
        auto x = *this; std::replace(x.begin(),x.end(),a,b);return x;
    }
};
OString OUStringToOString(std::u16string_view name,int){
    OString s; for (auto c:name) {assert(c<128);s+=char(c);} return s;
}
namespace cppuhelper {
struct ServiceManager {
    struct Data {
''' + helpers['names'] + r'''
        struct Implementation {
            struct Origin {
                unsigned value;
                OUString rdbFile;
                Origin(unsigned n):value(n),rdbFile(n==10000 ? u"stale" : u"main"){}
                const Origin* operator->() const {return this;}
                operator unsigned() const {return value;}
            };
            OUString name;
            OString constructorName;
            Origin origin;
            bool isSingleInstance;
            Names services,singletons;
''' + helpers['symbols'] + r'''
            Implementation(OUString n,Origin o,OString c,bool s)
                :name(n),constructorName(c),origin(o),isSingleInstance(s){}
        };
''' + helpers['providers'] + r'''
        using ImplementationMap = std::map<OUString,Providers>;
        std::map<OUString,std::shared_ptr<Implementation>> namedImplementations;
        ImplementationMap services,singletons;
        struct Catalog251;
        std::shared_ptr<Catalog251> catalog251;
        void expand251();
    };
};
}
''' + source + r'''
cppuhelper::ServiceManager::Data::Implementation::Origin
cppuhelper::ServiceManager::Data::Catalog251::registration251(Index, OUString const&) {
    // This fixture inserts explicit origins. The parser fixture exercises deferred ones.
    std::abort();
}
int main(){
    using D = cppuhelper::ServiceManager::Data;
    using C = D::Catalog251;
    D data;
    auto& cat = *(data.catalog251 = std::make_shared<C>());
    std::map<OUString,std::vector<OUString>> services,singletons,advertised;
    std::map<OUString,std::string> symbols;
    std::map<OUString,unsigned> origins;
    std::map<OUString,bool> singles;
    OUString current;
    auto add = [&](OUString name,OString symbol,bool single){
        unsigned id = origins.size()+1;
        assert(cat.insert(name,id,symbol,single));
        assert(!cat.insert(name,id+1,symbol,!single));
        current=name;symbols[name]=symbol;origins[name]=id;singles[name]=single;
    };
    auto bind = [&](OUString alias,bool singleton=false){
        cat.append(alias,singleton?C::Singleton:C::Service);
        if(!singleton) advertised[current].push_back(alias);
        (singleton?singletons:services)[alias].push_back(current);
    };
    std::string kind,name,symbol,single;
    while(std::getline(std::cin,kind)){
        assert(std::getline(std::cin,name) && std::getline(std::cin,symbol) && std::getline(std::cin,single));
        OUString id(name.data(),name.size(),0);
        if(kind=="N")add(id,symbol,single=="true");else bind(id,kind=="T");
        assert(cat.shared251 && cat.slots.capacity()==0);
        assert(cat.slot(cat.shared251-1).next==1);
        if(cat.shared251==1 || cat.shared251==64 || cat.shared251==1962){
            auto changed=cat;
            assert(changed.insert(u"local.new.provider",42,{},false));
            assert(!changed.shared251 && changed.slots.size()==cat.shared251+1);
            for(size_t j=0;j<cat.shared251;++j){
                auto original=cat.slot(j), copy=changed.slot(j);
                assert(original.owner==copy.owner && original.name==copy.name);
                assert(copy.next==j+2);
            }
            assert(changed.named(u"local.new.provider") && !cat.named(u"local.new.provider"));
            assert(changed.slot(cat.shared251).next==1);
        }
    }
    assert(!origins.empty() && !services.empty() && !singletons.empty());
    std::cout<<origins.size()<<" implementations, "<<cat.count251()
             <<" entries, "<<cat.asciiBytes<<" unique ASCII bytes, "
             <<sizeof(cat.bytes)<<" encoded bytes, "<<cat.prefixCount<<" prefixes\n";
    assert(sizeof(cat.bytes)==35413 && cat.prefixCount==125);
    assert(sizeof(cat.bytes)+sizeof(cat.prefixes)==35665);
    assert(sizeof(C::Cell)==6 && cat.wide.capacity()==0);
    {
        D grouped;
        C index;
        assert(index.insert(u"early",10000,{},false));
        assert(!index.insert(u"early",70,{},false));
        assert(index.insert(u"stay",10000,{},false));
        assert(index.insert(u"middle",7,{},false));
        assert(index.insert(u"also",7,{},false));
        assert(index.insert(u"last",10000,{},false));
        assert(index.components.size()==3 && index.components[0].end==2
               && index.components[1].end==4 && index.components[2].end==5);
        auto live=index.first(grouped,u"stay");
        assert(live && live->origin==10000);
        unsigned visited=0;
        index.visitActive251([&](auto const& e){assert(e==live);++visited;});
        assert(visited==1 && grouped.namedImplementations.empty());
        try {
            index.retireOrigin251(u"stale",[](auto const&){throw 1;});
            assert(false);
        } catch (int) {}
        assert(index.first(grouped,u"stay")==live);
        std::vector<C::Entry> held;
        index.retireOrigin251(u"stale",[&](auto const& e){held.push_back(e);});
        index.retireOrigin251(u"stale",[](auto const&){assert(false);});
        index.visitActive251([](auto const&){assert(false);});
        assert(index.removed==3 && !index.first(grouped,u"stay"));
        assert(held.size()==1 && held[0]==live);
        assert(!index.first(grouped,u"early") && !index.first(grouped,u"last"));
        assert(index.first(grouped,u"middle")->origin==7);
        assert(index.first(grouped,u"also")->origin==7);
        assert(index.insert(u"last",42,{},false));
        assert(index.first(grouped,u"last")->origin==42);
    }
    {
        // Spellings do not register providers. Resolve only the supplied XML.
        D partial;
        auto& only = *(partial.catalog251=std::make_shared<C>());
        for (auto const& [id, origin] : origins) assert(!only.first(partial,id));
        auto it = origins.begin();
        const auto& first = it->first;
        const auto& second = (++it)->first;
        assert(only.insert(second,100,{},true));
        only.append(first,C::Service);
        assert(only.first(partial,first)->name==second);
        assert(only.first(partial,first)->origin==100);
        assert(only.wide.empty() && only.rows.size()==1);
    }
    assert(cat.asciiBytes==59271 && cat.wide.empty() && cat.shared251==1963);
    assert(!cat.tails.compact.capacity() && cat.tails.large.empty());
    assert(cat.slots.capacity()==0 && cat.rows.capacity()==896);
    static_assert(sizeof(C::Row)==4);
    assert(!cat.wideRows.capacity() && !cat.lateActive.capacity());
    std::cout<<sizeof(C::Row)*cat.rows.capacity()<<" row bytes before first use\n";
    {
        // A large extension may open earlier implementations last.
        D reg;
        C ix;
        ix.slots.resize(4094);
        assert(ix.insert(u"early",1,"custom.1",true));
        assert(ix.insert(u"wide",2,"custom.2",false));
        assert(!ix.insert(u"wide",3,"duplicate",false));
        assert(ix.firstSlot(0)==4094 && ix.firstSlot(1)==4095);
        assert(ix.wideRows.size()==1 && ix.lateActive.empty());
        ix.active.resize(16383);
        auto a=ix.first(reg,u"early");
        auto b=ix.first(reg,u"wide");
        assert(a && b && a->constructorName=="custom.1" && b->constructorName=="custom.2");
        assert(a->isSingleInstance && !b->isSingleInstance);
        assert(ix.detail251(ix.rows[0])==16383 && ix.detail251(ix.rows[1])==16384);
        assert(ix.first(reg,u"early")==a && ix.first(reg,u"wide")==b);
        assert(ix.retire(u"early") && ix.retire(u"wide"));
        assert(!ix.active[16383] && !ix.active[16384]);
    }
    // All installed explicit names must decode from the read-only bank.
    for (const auto& [name, symbol] : symbols) {
        auto row = cat.named(name);
        assert(row && !row->opened);
        if (row->form == D::Implementation::Form::Explicit)
            assert(cat.restore(cat.detail251(*row),name)==symbol);
    }
    assert(cat.literals.empty() && cat.active.empty() && cat.extended.empty());
    std::cout<<(sizeof(cat.factoryBytes)+sizeof(cat.factoryStarts))<<" read-only factory bytes before first use\n";
    {
        C extra;
        std::vector<std::pair<C::Index,OString>> refs;
        OUString impl(256,u'y');
        impl[impl.size()-2]=u'.';
        for(size_t n:{0u,1u,127u,128u,254u,255u,256u,2048u}){
            for (bool suffix:{false,true}){
                for(size_t tail:{0u,1u,2u,127u,128u,256u}){
                    OString sym(std::string(n,'\xFE'));
                    for (size_t i=impl.size()-tail;i<impl.size();++i)
                        sym+=impl[i]==u'.'?'_':'y';
                    if(suffix)sym+="_get_implementation";
                    refs.emplace_back(extra.remember(impl,sym),sym);
                }
            }
        }
        OString embedded("a\0b",3);
        refs.emplace_back(extra.remember(impl,embedded),embedded);
        for(auto const& [key,sym]:refs)assert(extra.restore(key,impl)==sym);
        assert(!extra.literals.empty());
        for(size_t link:{0u,65534u,65535u,65536u,100000u})
            for(size_t row:{0u,16383u,16384u,65535u,65536u})
                for (auto kind:{C::Named,C::Service,C::Singleton}){
                    extra.slots.push_back(extra.cell(17,(row<<2)|kind,link));
                    auto s=extra.slot(extra.slots.size()-1);
                    assert(s.name==17 && s.row()==row && s.kind()==kind && s.next==link);
                }
        assert(extra.extended.size()==57);
    }
    {
        // The first bucket has two real entries on opposite sides of
        // the compact link boundary. Avoid a quadratic collision fixture.
        D boundary;
        C ix;
        ix.slots.resize(65534);
        assert(ix.insert(u"one", 1, {}, false));
        assert(ix.tails.large.empty());
        ix.append(u"alias", C::Service);
        assert(ix.tails.large.size()==1024);
        assert(ix.slot(65534).next==65536 && ix.slot(65535).next==65535);
        assert(ix.firstSlot(0)==65534);
        assert(ix.first(boundary,u"alias")->name==u"one");
        assert(ix.first(boundary,u"alias")->name==u"one");
        assert(ix.hits==1);
        assert(!ix.insert(u"one",2,{},false));
        assert(ix.rows.size()==1 && ix.slots.size()==65536);
        assert(ix.insert(u"two",2,{},false));
        ix.append(u"alias", C::Service);
        D::Providers result;
        ix.enumerate(boundary,u"alias",result);
        assert(result.size()==2 && result[0]->name==u"one" && result[1]->name==u"two");
        assert(ix.retire(u"one"));
        assert(ix.first(boundary,u"alias")->name==u"two");
        assert(ix.firstSlot(1)==65536);
        assert(ix.slot(65537).next==65535 && ix.slot(65535).next==65537);
        assert(ix.insert(u"one",3,{},false));
        ix.append(u"alias",C::Service);
        boundary.namedImplementations.erase(u"one");
        assert(ix.first(boundary,u"one")->origin==3);
        D::Providers later;
        ix.enumerate(boundary,u"alias",later);
        assert(later.size()==2 && later[0]->origin==2 && later[1]->origin==3);
    }
    {
        D data;
        C ix;
        ix.slots.resize(65535);
        assert(ix.insert(u"large",4,{},false));
        ix.append(u"s",C::Service);
        assert(ix.firstSlot(0)==65535 && ix.first(data,u"s")->origin==4);
        for(unsigned j=0;j<90;++j){
            OUString name(u"extension");
            name.push_back(char16_t(j+65));
            assert(ix.insert(name,j+5,{},false));
            for(unsigned n=0;n<j%7;++n) ix.append(name,C::Service);
        }
        for(size_t j=0;j<ix.rows.size();++j){
            auto pos=ix.firstSlot(j);
            assert(ix.slot(pos).row()==j && ix.slot(pos).kind()==C::Named);
            assert(ix.open(data,j)->origin==j+4);
        }
    }
    {
        D bad;
        C ix;
        assert(ix.insert(u"Å.A",2,std::string("ABC_A_get_implementation"),true));
        bad.namedImplementations.emplace(u"Å.A",nullptr);
        try { ix.first(bad,u"Å.A");assert(false); } catch(const css::uno::RuntimeException&){}
        assert(ix.active.empty() && ix.opened==0);
        bad.namedImplementations.clear();
        auto entry=ix.first(bad,u"Å.A");
        assert(entry->constructorBytes()=="ABC_A_get_implementation");
        assert(ix.active.size()==1 && ix.first(bad,u"Å.A")==entry && ix.active.size()==1);
        assert(ix.retire(u"Å.A") && !ix.active[0]);
    }
    // Verify literal and split names, byte boundaries, embedded NUL,
    // Unicode and oversized inputs, then grow both stores and read again.
    {
        C extra;
        std::vector<std::pair<OUString,C::Name>> ids;
        auto put=[&](OUString const& value){
            auto key=extra.save(value, C::bucket(value));
            assert(extra.equal(key,value) && extra.text(key)==value);
            ids.emplace_back(value,key);
        };
        put(u"");put(u".");put(u"first.");put(OUString(u"ab\0c.d\0e",8));
        put(u"com.sun.star.Åβ");put(u"com.sun.star.abc");
        for(int n : {127,128,254,255,256,1000}) {
            OUString value(n,u'x');
            put(value);
            value.back()=u'.';put(value);
            value.front()=0;put(value);
        }
        for (unsigned i=0;i<2000;++i) {
            auto str=std::string("interface.")+std::to_string(i)+".method"+std::string(48,'A');
            put(OUString(str.data(),str.size(),0));
        }
        assert(extra.wide.size()==ids.size());
        for (unsigned i=0; i<70000; ++i) {
            extra.slots.push_back(extra.cell(65536+i, 4, 1));
            auto slot=extra.slot(extra.slots.size()-1);
            assert(slot.name==65536+i && slot.row()==1 && slot.next==1);
        }
        for (size_t i=0; i<70000; ++i)
            assert(extra.slot(extra.slots.size()-70000+i).name==65536+i);
        for(auto& [v,key] : ids){
            assert(extra.text(key)==v && extra.equal(key,v));
            if (!v.empty()) {
                v.front()^=1;assert(!extra.equal(key,v));v.front()^=1;
                v.back()^=1;assert(!extra.equal(key,v));
            }
        }
    }
    add(u"test.one",std::string("explicit"),true);
    bind(u"test.two");bind(u"test.two");bind(u"méthode");bind(u"shared",true);
    add(u"test.two",{},false);bind(u"test.two");bind(u"shared",true);
    add(u"test.\u03a9",{},false);bind(u"méthode");
    add(OUString(u"a\0b",3),{},false);bind(OUString(u"s\0v",3));
    auto available = [](const C& index, const D& owner) {
        std::vector<OUString> out(index.keys(owner,nullptr));
        assert(index.keys(owner,out.data())==out.size());
        std::map<OUString,bool> unique;
        for (auto const& name:out) assert(unique.emplace(name,true).second);
        return unique;
    };
    {
        // The winning singleton can have another alias or also be
        // requested as a service. Retain identity across map conversion.
        D owner;
        auto& ix=*(owner.catalog251=std::make_shared<C>());
        assert(ix.insert(u"alpha",1,{},false));
        ix.append(u"x",C::Singleton);
        ix.append(u"x",C::Singleton);
        ix.append(u"also",C::Singleton);
        ix.append(u"x",C::Service);
        assert(ix.insert(u"beta",2,{},false));
        ix.append(u"x",C::Singleton);
        ix.append(u"Ω",C::Singleton);
        assert(ix.insert(u"unused",3,{},false));
        ix.append(u"cold",C::Singleton);
        std::map<OUString,C::Pending251> slots;
        ix.contexts251([&](auto const& key,auto const& slot){
            assert(slots.emplace(key,slot).second);
        });
        assert(slots.size()==4 && !ix.opened && owner.singletons.empty());
        auto a=slots.at(u"x");
        assert(a==slots.at(u"also"));
        auto cold=slots.at(u"cold");
        for (int n=0; n<64; ++n)
            ix.contexts251([&](auto const& key,auto const& ticket){
                assert(slots.at(key)==ticket);
            });
        assert(ix.pending251.size()==3 && !ix.opened);
        slots.erase(u"cold");
        cold.reset();
        auto first=a->resolve(owner);
        assert(first->origin==1 && first==ix.first(owner,u"x") && ix.opened==1);
        assert(first->singletons.size()==3 && first->services.empty());
        assert(a->resolve(owner)==first && ix.opened==1);
        auto b=slots.at(u"Ω");
        assert(!b->value);
        ix.detach251(owner);
        assert(ix.opened==2 && b->value && b->value->origin==2);
        ix.mirror251(owner);
        assert(owner.singletons.at(u"x").size()==3);
        assert(first->singletons.size()==3 && first->services.empty());
        assert(ix.retire(u"alpha") && a->resolve(owner)==first);
        owner.catalog251.reset();
        assert(a->resolve(owner)==first && b->resolve(owner)->origin==2);
    }
    {
        D reg;
        auto& ix=*(reg.catalog251=std::make_shared<C>());
        for (int i=1;i<=2;++i) {
            assert(ix.insert(i==1 ? u"first" : u"second",i,{},false));
            ix.append(u"shared",C::Singleton);
        }
        C::Pending251 prior;
        ix.contexts251([&](auto const&,auto const& value){assert(!prior);prior=value;});
        assert(ix.retire(u"first",nullptr,&reg));
        assert(prior->value && prior->value->origin==1 && prior->value->singletons.size()==1);
        C::Pending251 held;
        ix.contexts251([&](auto const&,auto const& value){assert(!held);held=value;});
        assert(held && held!=prior && ix.opened==1);
        assert(ix.pending251.size()==2);
        std::weak_ptr<C::Ticket251> expired=held;
        held.reset();
        assert(expired.expired());
        ix.contexts251([&](auto const&,auto const& value){assert(!held);held=value;});
        assert(held && ix.pending251.size()==2 && ix.opened==1);
        reg.expand251();
        assert(held->resolve(reg)==reg.singletons.at(u"shared")[0]);
        assert(held->value->origin==2);
    }
    {
        // Removing an unrelated registry or a single implementation
        // must not instantiate metadata for every registered singleton.
        D reg;
        auto& ix=*(reg.catalog251=std::make_shared<C>());
        for (int n=0;n<3;++n) {
            OUString name=n==0 ? u"a" : n==1 ? u"b" : u"c";
            assert(ix.insert(name,n==0 ? 10000 : n,{},false));
            ix.append(name,C::Singleton);
        }
        std::map<OUString,C::Pending251> handles;
        ix.contexts251([&](auto const& key,auto const& ticket){handles.emplace(key,ticket);});
        ix.retireOrigin251(u"unknown",[](auto const&){assert(false);},&reg);
        assert(!ix.opened);
        ix.retireOrigin251(u"stale",[](auto const& e){assert(e->origin==10000);},&reg);
        assert(ix.opened==1 && handles.at(u"a")->resolve(reg)->origin==10000);
        C::Entry held;
        assert(ix.retire(u"b",&held,&reg) && held==handles.at(u"b")->resolve(reg));
        assert(ix.opened==2 && !handles.at(u"c")->value && reg.singletons.empty());
        handles.erase(u"c");
        ix.detach251(reg);
        assert(ix.opened==2 && !ix.pending251.capacity());
    }
    // Shared spellings can be an implementation, a singleton and
    // several services. Neither the count nor emission may open them.
    {
        D owner;
        C ix;
        assert(ix.insert(u"same",1,{},false));
        ix.append(u"same",C::Singleton);
        assert(!ix.keys(owner,nullptr));
        ix.append(u"same",C::Service);
        ix.append(u"same",C::Service);
        ix.append(u"second",C::Singleton);
        assert(ix.insert(u"other",2,{},false));
        ix.append(u"same",C::Singleton);
        ix.append(u"same",C::Service);
        ix.append(u"other",C::Service);
        assert(ix.insert(u"third",3,{},false));
        ix.append(u"other",C::Service);
        assert(ix.serviceNames251==2 && available(ix,owner).size()==2 && !ix.opened);
        ix.singletons(owner);
        assert(ix.opened==2 && owner.singletons.size()==2);
        assert(owner.singletons.at(u"same").size()==2);
        assert(owner.singletons.at(u"same")[0]->origin==1);
        assert(owner.singletons.at(u"same")[1]->origin==2);
        assert(owner.singletons.at(u"second")[0]==owner.singletons.at(u"same")[0]);
        assert(ix.retire(u"same"));
        owner.namedImplementations.erase(u"same");
        ix.singletons(owner);
        assert(owner.singletons.size()==1 && owner.singletons.at(u"same").size()==1);
        assert(owner.singletons.at(u"same")[0]->origin==2);
        assert(available(ix,owner).size()==2);
        assert(ix.retire(u"other"));
        owner.namedImplementations.erase(u"other");
        assert(available(ix,owner).size()==1);
        assert(ix.insert(u"late",4,{},false));
        ix.append(u"same",C::Service);
        assert(available(ix,owner).size()==2);
        assert(ix.first(owner,u"same")->origin==4);
    }
    {
        // The service manager decides disposal before the first map
        // expansion. Failure must leave the unopened owner retryable.
        // Provider metadata must survive failure, repeat enumeration and
        // catalog expansion, with exact XML order and duplicate aliases.
        D reg;
        auto& ix=*(reg.catalog251=std::make_shared<C>());
        assert(ix.insert(u"factory",1,{},false));
        ix.append(u"factory",C::Service);
        ix.append(u"com.sun.star.frame.Desktop",C::Service);
        ix.append(u"com.sun.star.util.theServiceDocumenter",C::Singleton);
        ix.append(u"com.sun.star.frame.Frame",C::Service);
        ix.append(u"Å",C::Service);
        ix.append(u"Å",C::Service);
        OUString::failDecode=1;
        try {ix.first(reg,u"factory");assert(false);}
        catch(std::bad_alloc const&) {}
        assert(!OUString::failDecode && !ix.opened && !ix.mirrored251 && reg.singletons.empty());
        auto live=ix.first(reg,u"factory");
        assert(live && !live->isSingleInstance && live->singletons.size()==1);
        assert(live->services.empty() && reg.singletons.empty());
        auto alias=live->singletons.begin();
        ix.mirror251(reg);
        assert(alias==live->singletons.begin());
        assert(live && live==reg.singletons.at(u"com.sun.star.util.theServiceDocumenter")[0]);
        assert(live->services.empty() && live->singletons.size()==1);
        assert(ix.first(reg,u"Å")==live && live->services.empty());
        D::Providers result;
        OUString::failDecode=2;
        try {ix.enumerate(reg,u"factory",result);assert(false);}
        catch(std::bad_alloc const&) {}
        assert(!OUString::failDecode && !result.size() && live->services.empty());
        ix.enumerate(reg,u"factory",result);
        assert(result.size()==1 && result[0]==live);
        auto ptr=live->services.begin();
        std::vector<OUString> expected{u"factory",u"com.sun.star.frame.Desktop",
                                       u"com.sun.star.frame.Frame",u"Å",u"Å"};
        assert(std::equal(ptr,live->services.end(),expected.begin(),expected.end()));
        D::Providers next;
        ix.enumerate(reg,u"Å",next);
        assert(next.size()==2 && next[0]==live && next[1]==live);
        reg.expand251();
        assert(!reg.catalog251 && live->services.begin()==ptr);
        assert(reg.services.at(u"Å").size()==2);
    }
    {
        D reg;
        auto& ix=*(reg.catalog251=std::make_shared<C>());
        assert(ix.insert(u"wrapped",2,{},false));
        ix.append(u"alias",C::Service);
        auto live=ix.first(reg,u"alias");
        assert(live && live->services.empty());
        reg.expand251();
        assert(reg.services.at(u"alias")[0]==live && live->services.size()==1);
    }
    assert(cat.serviceNames251==services.size());
    auto names=available(cat,data);
    assert(names.size()==services.size() && data.namedImplementations.empty());
    assert(!cat.first(data,u"absent"));
    D::Providers missing;
    cat.enumerate(data,u"absent",missing);
    assert(missing.empty() && data.namedImplementations.empty());
    auto first=cat.first(data,u"test.two");
    assert(first && first->name==u"test.one" && cat.first(data,u"test.one")==first);
    assert(data.namedImplementations.empty() && cat.active.size()==1);
    cat.singletons(data);
    assert(data.namedImplementations.empty() && cat.active.size()<origins.size());
    auto materialized=cat.opened;
    cat.singletons(data);
    assert(cat.opened==materialized && available(cat,data)==names);
    cat.visitActive251([](auto const& e){assert(e->services.empty());});
    auto check = [&](auto const& expected, D::Providers const& actual){
        assert(expected.size()==actual.size());
        for(size_t j=0;j<expected.size();++j){
            if(data.catalog251){
                auto row=data.catalog251->named(expected[j]);
                assert(row && row->opened && actual[j]==data.catalog251->active[data.catalog251->detail251(*row)]);
            } else assert(actual[j]==data.namedImplementations.at(expected[j]));
        }
    };
    for(auto const& [key,list]:singletons)check(list,data.singletons.at(key));
    for(auto const& [key,list]:services){
        assert(names.count(key));
        auto f=cat.first(data,key);
        assert(f && f->name==list.front());
        for(int repeat=0;repeat<2;repeat++){
            D::Providers p;cat.enumerate(data,key,p);check(list,p);
        }
    }
    for(auto const& [key,id]:origins){
        auto f=cat.first(data,key);
        assert(f->name==(services.count(key)?services.at(key).front():key));
        (void)id;
    }
    assert(data.namedImplementations.empty() && cat.active.size()>128);
    decltype(data.namedImplementations) old;
    cat.visitActive251([&](auto const& e){assert(old.emplace(e->name,e).second);});
    assert(old.size()==cat.active.size());
    data.namedImplementations.emplace(first->name,first);
    try {data.expand251();assert(false);} catch (css::uno::RuntimeException const&) {}
    assert(data.catalog251 && data.namedImplementations.size()==1 && data.services.empty());
    data.namedImplementations.clear();
    data.expand251();data.expand251();
    assert(!data.catalog251 && data.namedImplementations.size()==origins.size());
    for(auto const& [key,p]:old)assert(data.namedImplementations.at(key)==p);
    for(auto const& [key,p]:data.namedImplementations){
        assert(p->origin==origins.at(key) && p->isSingleInstance==singles.at(key));
        assert(p->constructorBytes()==symbols.at(key));
        auto const& expected=advertised[key];
        assert(std::equal(p->services.begin(),p->services.end(),expected.begin(),expected.end()));
    }
    for(auto const& [key,list]:services)check(list,data.services.at(key));
    for(auto const& [key,list]:singletons)check(list,data.singletons.at(key));
    assert(first==data.services.at(u"test.two")[0]);

    // Exercise mixed bootstrap and later registration without expanding
    // unrelated records. Retired names can be registered again.
    D mix;
    auto& ix=*(mix.catalog251=std::make_shared<C>());
    assert(ix.insert(u"local",1,{},false));
    ix.append(u"shared",C::Service);
    assert(ix.insert(u"remote",2,{},false));
    ix.append(u"remoteAlias",C::Service);
    assert(ix.insert(u"unused",10000,{},false));
    ix.append(u"gone",C::Service);
    assert(ix.insert(u"spare",3,{},false));
    ix.append(u"spareAlias",C::Service);
    ix.singletons(mix);
    auto ext=std::make_shared<D::Implementation>(u"late",4,OString(),false);
    mix.namedImplementations.emplace(ext->name,ext);
    mix.services[u"shared"].push_back(ext);
    mix.services[u"remote"].push_back(ext);
    assert(ix.named(u"remote") && !ix.named(u"late") && !ix.opened);
    assert(ix.first(mix,u"late")==ext && ix.first(mix,u"remote")==ext && !ix.opened);
    auto keys=available(ix,mix);
    assert(keys.size()==5 && keys.count(u"remote") && !ix.opened);
    auto chosen=ix.first(mix,u"shared");
    assert(chosen->name==u"local" && ix.opened==1);
    D::Providers snapshot;
    ix.enumerate(mix,u"shared",snapshot);
    assert(snapshot.size()==2 && snapshot[0]==chosen && snapshot[1]==ext);
    ix.retireOrigin251(u"stale",[](auto const&){assert(false);});
    assert(!ix.first(mix,u"gone") && !ix.named(u"unused"));
    C::Entry removed;
    assert(ix.retire(u"local",&removed) && removed==chosen && !ix.retire(u"local"));
    assert(mix.namedImplementations.size()==1 && mix.namedImplementations.at(u"late")==ext);
    auto remaining=available(ix,mix);
    assert(remaining.count(u"shared") && !remaining.count(u"gone"));
    assert(ix.first(mix,u"shared")==ext && !ix.first(mix,u"local"));
    assert(ix.retire(u"spare") && !ix.first(mix,u"spareAlias"));
    assert(ix.opened==1 && ix.removed==3 && ix.named(u"remote"));
    mix.services[u"remoteAlias"].push_back(ext);
    mix.expand251();
    assert(mix.services.at(u"remoteAlias").size()==2);
    assert(mix.services.at(u"remoteAlias")[0]->name==u"remote");
    assert(mix.services.at(u"remoteAlias")[1]==ext);
    assert(snapshot[0]==chosen && !mix.namedImplementations.count(u"local"));
    assert(!mix.services.count(u"gone") && !mix.services.count(u"spareAlias"));
}
'''
# Check each published prefix against independent lists built from input
# order, before forcing collisions in the boundary and extension cases.
prefixes = program.split('int main(){',1)[0] + r'''
int main(){
    using C = cppuhelper::ServiceManager::Data::Catalog251;
    C index;
    std::vector<std::vector<size_t>> buckets(1024);
    C spellings;
    size_t end=0;
    size_t count=0;
    auto verify=[&](C const& current,unsigned b){
        auto const& expected=buckets[b];
        auto tail=current.tail251(b);
        assert(tail==(expected.empty()?0:expected.back()));
        auto cursor=current.chain(tail);
        for(auto pos:expected){
            assert(cursor.current==pos);
            auto record=cursor.take();
            auto published=current.slot(pos-1);
            assert(record.owner==published.owner && record.name==published.name);
            assert(published.next==(cursor.current?cursor.current:expected.front()));
        }
        assert(!cursor.current);
    };
    std::string kind,name,symbol,single;
    while(std::getline(std::cin,kind)){
        assert(std::getline(std::cin,name) && std::getline(std::cin,symbol) && std::getline(std::cin,single));
        OUString id(name.data(),name.size(),0);
        auto tag=kind=="N"?C::Named:kind=="S"?C::Service:C::Singleton;
        if(tag==C::Named){
            assert(!index.named(id));
            assert(index.insert(id,count+1,symbol,single=="true"));
        } else {
            assert(index.matchesAlias251(tag,name.data(),name.size()));
            assert(!index.matchesAlias251(tag,nullptr,0));
            assert(!index.matchesAlias251(tag,name.data(),name.size()-1));
            assert(!index.matchesAlias251(tag==C::Service?C::Singleton:C::Service,name.data(),name.size()));
            for (size_t i=0;i<name.size();++i) {
                name[i]^=1;
                assert(!index.matchesAlias251(tag,name.data(),name.size()));
                name[i]^=1;
            }
            assert(index.count251()==count);
            index.publish251(tag,name.size());
        }
        auto group=C::bucket(id);
        buckets[group].push_back(++count);
        assert(index.shared251==count && index.count251()==count);
        auto entry=index.slot(count-1);
        assert(entry.kind()==tag && entry.row()+1==index.rows.size() && index.text(entry.name)==id);
        // A changed XML file can need any spelling before it is registered.
        assert(spellings.save(id,group)==entry.name && spellings.wide.empty());
        assert(!spellings.count251() && !spellings.named(id));
        if (C::installed251[count-1].next & 0x8000) {
            assert(!end || entry.name==end);
            end=entry.name+2+C::bytes[entry.name+1];
        }
        verify(index,group);
        if(count%127==0 || count==C::limit251 || count==1){
            auto copy=index;
            copy.detach251();
            assert(!copy.shared251 && copy.count251()==count);
            for(unsigned b=0;b<1024;++b){
                verify(index,b);
                verify(copy,b);
            }
        }
    }
    assert(end==sizeof(C::bytes));
    assert(count==1963 && index.slots.capacity()==0 && index.tails.compact.capacity()==0);
}
'''
# Force the live and immutable chains into the same bucket.
# The XML tests exercise the real distribution.
# Include context alias discovery alongside named, first and enumerate.
if source.count('tail251(bucket(name))') != 4 or source.count('tail251(b)') != 1 or source.count('tails.set(b, next)') != 1 or source.count('tail251(bucket(item.first))') != 1:
    raise ValueError('review collision fixture')
collision = generate(Path(sys.argv[1]), collision=True)
collision = collision.replace('tail251(bucket(name))','tail251(0)').replace('tail251(b)', 'tail251(0)').replace('tails.set(b, next)', 'tails.set(0, next)')
collision = collision.replace('tail251(bucket(item.first))', 'tail251(0)')
collision = collision.replace('save(name, b)', 'save(name, 0)')
with tempfile.TemporaryDirectory() as tmp:
    for case,code in [('prefixes',prefixes),('catalog',program.replace(source,collision))]:
        exe = Path(tmp)/case
        subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all','-x','c++','-','-o',exe],
                       input=code, text=True, check=True)
        subprocess.run([exe],input=''.join('\n'.join(row)+'\n' for row in records),
                       text=True,check=True)
print('Registry lookup, service order, collisions, missing names, repeat use and expansion passed')

if sys.argv[2:] == ['--bench'] or (len(sys.argv)==4 and sys.argv[2]=='--bench'):
    previous = (runpy.run_path(sys.argv[3])['catalog'](Path(sys.argv[1]))
                if len(sys.argv)==4 else (root/'service-catalog.inc').read_text())
    runpy.run_path(str(root/'media251/bench-service-catalog251.py'))['compare'](
        program,source,previous,records,components)
