"""Exercise the generated registry wrapper and its stable directory with host stand-ins."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

source = Path(sys.argv[1]).resolve()
header = (source/'nodemap.hxx').read_text()
unit = (source/'nodemap.cxx').read_text()
config = (source/'config_map.hxx').read_text()
setup = r'''
#include "member-directory251.hxx"
#include <cassert>
#include <cstdint>
#include <random>
#include <string>
#include <stdexcept>
using OUString = std::u16string;
namespace rtl {
template<class T> class Reference : public std::shared_ptr<T> {
public:
    using std::shared_ptr<T>::shared_ptr;
    bool is() const {return this->get()!=nullptr;}
};
}
namespace configmgr {
struct Node {
    int layer; bool frozen;
    Node(int n,bool f=false):layer(n),frozen(f) {}
    rtl::Reference<Node> clone(bool) const {return rtl::Reference<Node>(new Node(layer));}
    bool frozen251() const {return frozen;}
    int getLayer() const {return layer;}
};
}
'''
body = setup + config[config.index('struct LengthContentsCompare'):config.index('template <class T>')]
body += header[header.index('namespace configmgr {'):]
body += unit[unit.index('namespace configmgr'):unit.index('/* vim:')]
body += r'''
namespace configmgr {
struct Data {
    int accesses=0;
    bool fail=false;
};
void NodeMap::ensure251(const OUString* key) const {
    ++owner251->accesses;
    if(owner251->fail) throw std::runtime_error("input");
    if (key && *key==u"lazy" && maImpl.find(*key)==maImpl.end())
        maImpl[*key]=rtl::Reference<Node>(new Node(4));
}
}
using namespace configmgr;
using Ptr=rtl::Reference<Node>;
Ptr make(int value) {return Ptr(new Node(value));}
static OUString key(int n) {
    std::string raw=std::to_string(n);
    return OUString(raw.begin(),raw.end());
}
struct Failing {
    static inline int live=0,budget=500;
    Failing() {++live;}
    Failing(const Failing&) {
        if(!budget--)throw std::runtime_error("copy");
        ++live;
    }
    ~Failing(){--live;}
};

int main() {
    using Index=MemberDirectory251<int,Failing,std::less<int>>;
    {
        Index src;
        for(int i=0;i<100;++i) src[i];
        Failing::budget=26;
        try { Index failed(src); assert(false); } catch(const std::runtime_error&) {}
        assert(Failing::live==100);
        Failing::budget=0;
        try { src[202]; assert(false); } catch(const std::runtime_error&) {}
        assert(src.find(202)==src.end() && Failing::live==100);
    }
    assert(!Failing::live);
    assert(Pages251<Index::value_type>::pool().index.empty());
    {
        NodeMap m;
        Data owner;
        m.owner251=&owner;
        m[u"anchor"]=make(3);
        auto pin=m.find(u"anchor");
        auto* address=&pin->second;
        owner.fail=true;
        try { m.findNode(4,u"lazy");assert(false); } catch(const std::runtime_error&) {}
        owner.fail=false;
        assert(!m.findNode(3,u"lazy").is());
        assert(m.findNode(4,u"lazy")->layer==4);
        assert(m.findNode(4,u"lazy")->layer==4 && owner.accesses==5);
        assert(&pin->second==address && (--pin)->first==u"lazy");
        assert((++pin)->first==u"anchor");
        m.owner251=nullptr;
        Ptr frozen(new Node(8,true));
        auto inserted=m.insert({u"fixed",frozen});
        assert(inserted.second && frozen.use_count()==2);
        NodeMap clone;
        m.cloneInto(&clone);
        assert(frozen.use_count()==3);
        auto p=clone.findNode(8,u"fixed");
        assert(!p->frozen && p.get()!=frozen.get());
        auto q=m.findNode(8,u"fixed");
        assert(q.get()!=p.get() && q.get()!=frozen.get());
        assert(clone.findNode(8,u"anchor").get()!=address->get());
        NodeMap other;
        other.take251(clone);
        assert(clone.empty() && other.findNode(8,u"fixed").get()==p.get());
        m.erase(inserted.first);
        assert(!m.findNode(9,u"fixed").is());
    }
    {
        NodeMap m;
        std::map<OUString,int,LengthContentsCompare> ref;
        std::mt19937 gen(335);
        m[u"512"]=make(1);ref[u"512"]=1;
        auto pin=m.find(u"512");
        auto* address=&pin->second;
        for(int i=0;i<50000;++i) {
            OUString k=key(gen()%4096);
            if(k==u"512")continue;
            switch(gen()%5) {
            case 0: assert(m.insert({k,make(i)}).second==ref.emplace(k,i).second);break;
            case 1: m[k]=make(i);ref[k]=i;break;
            case 2: m.erase(k);ref.erase(k);break;
            case 3: if(auto it=m.find(k);it!=m.end()) {
                        assert(it->second->layer==ref.at(k)); m.erase(it);
                        ref.erase(k);
                    } else assert(!ref.count(k));
                    break;
            default:
                auto a=m.findNode(i,k);
                assert(a.is()==bool(ref.count(k)));
                if(a) assert(a->layer==ref.at(k));
            }
            assert(&pin->second==address);
            if(i%251==0) {
                auto r=ref.find(u"512");
                auto after=pin; ++after;
                if(++r==ref.end()) assert(after==m.end()); else assert(after->first==r->first);
                --r;
                if(r!=ref.begin()){auto before=pin;assert((--before)->first==(--r)->first);}
                auto it=m.end();
                for(auto j=ref.rbegin();j!=ref.rend();++j) {
                    --it;
                    assert(it->first==j->first && it->second->layer==j->second);
                }
                assert(it==m.begin());
                auto j=ref.begin();
                for(const auto& e:m) {
                    assert(j!=ref.end() && j->first==e.first && j->second==e.second->layer);
                    ++j;
                }
                assert(j==ref.end());
            }
        }
        while(!m.empty())m.erase(m.begin());
    }
    assert(Pages251<NodeMap::value_type>::pool().index.empty());
    assert(Pages251<NodeMap::value_type*>::pool().index.empty());
    std::puts("50000 registry operations, pinned visits, lazy retry, clone, transfer, exception cleanup passed");
}
'''
with TemporaryDirectory() as tmp:
    exe = Path(tmp)/'directory'
    subprocess.run(['c++','-std=c++20','-I'+str(source),'-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=body,text=True,check=True)
    subprocess.run([exe],check=True)
