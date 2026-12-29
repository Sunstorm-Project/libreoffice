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
#include <cstdio>
#include <random>
#include <string>
#include <stdexcept>
using OUString = std::u16string;
namespace rtl {
template<class T> class Reference : public std::shared_ptr<T> {
public:
    using std::shared_ptr<T>::shared_ptr;
    void clear() { this->reset(); }
    bool is() const {return this->get()!=nullptr;}
};
}
namespace configmgr {
class Node {
public:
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

#if __has_include("member-slots251.hxx")
struct Probe {
    static inline size_t calls=0,active=0;
    static inline bool fail=false;
    int** allocate(size_t n) {
        if (fail) throw std::bad_alloc();
        ++calls;
        active+=n;
        return std::allocator<int*>().allocate(n);
    }
    void deallocate(int** data,size_t n) noexcept {
        assert(active>=n);
        active-=n;
        std::allocator<int*>().deallocate(data,n);
    }
};
static void slots() {
    using Rows=MemberSlots251<int,Probe>;
    static_assert(sizeof(Rows)==3*sizeof(void*));
    Rows rows, other;
    int values[9]={};
    rows.insert(0,values+1,0);
    rows.insert(0,values,0);
    assert(Probe::calls==0 && rows[0]==values && rows[1]==values+1);
    for (size_t n=2;n<9;++n) {
        if (n==2 || n==4 || n==8) {
            Probe::fail=true;
            try { rows.insert(0,values+n,0); assert(false); } catch (const std::bad_alloc&) {}
            assert(rows.size()==n);
            for (size_t j=0;j<n;++j) assert(rows[j]==values+j);
            Probe::fail=false;
        }
        rows.insert(n,values+n,0);
    }
    assert(Probe::calls==3 && Probe::active==16);
    other.insert(0,values+7,0);
    rows.swap(other);
    assert(rows.size()==1 && rows[0]==values+7 && other.size()==9);
    while(other.size()>3) other.erase(1);
    other.erase(1);
    assert(!Probe::active && other[0]==values && other[1]==values+8);
    other.swap(rows);
    assert(other.size()==1 && rows.size()==2);
    rows.insert(1,values+4,7);
    assert(Probe::active==7 && rows[1]==values+4);
    other.swap(rows);
    assert(rows.size()==1 && other.size()==3);
    for (size_t i=0;i<3;++i) {
        other.erase(i);
        assert(!Probe::active && other.size()==2);
        other.insert(i,values+4*i,0);
    }
}
#endif

int main() {
#if __has_include("member-slots251.hxx")
    slots();
    assert(!Probe::active);
    std::puts("inline storage, failed promotion and growth, swap and return passed");
#endif
    using Index=MemberDirectory251<int,Failing,std::less<int>>;
    {
        Index pair;
        pair[10]; pair[20];
        auto pin=pair.find(20);
        auto* address=&*pin;
        Failing::budget=0;
        try { pair[15]; assert(false); } catch (const std::runtime_error&) {}
        assert(pair.find(15)==pair.end() && Failing::live==2);
        Failing::budget=500;
        pair[15];
        assert(&*pin==address && (--pin)->first==15);
        ++pin;
        pair.erase(10);
        assert(&*pin==address && (--pin)->first==15);
        ++pin;
        pair.erase(15);
        assert(pin==pair.begin() && &*pin==address);
    }
    assert(!Failing::live);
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
if sys.argv[2:3] == ['--leaves']:
    text = (source/'node.cxx').read_text()
    methods = text[text.index('rtl::Reference<Node> Node::groupLeaf251('):
                   text.index('bool Node::CreateStaticizedNodes')]
    body = body.replace('class Node {', 'class NodeMap;\nclass Node {', 1)
    body = body.replace('    int layer; bool frozen;', '''
    int layer; bool frozen;
    NodeMap* map = nullptr;
    NodeMap& getMembers(){return *map;}
    enum Kind {KIND_GROUP, KIND_PROPERTY};
    Kind kind() const {return map ? KIND_GROUP : KIND_PROPERTY;}
    bool hasDescriptor() const {return layer == 6;}
    enum class Access251 {Exists, Value, Own};
    rtl::Reference<Node> groupLeaf251(std::u16string_view, bool);
    static rtl::Reference<Node> member251(NodeMap&, std::u16string_view, Access251);''')
    body = body.replace('int main() {', 'namespace configmgr {\n'+methods+'}\n'+r'''
int main() {
    {
        NodeMap members;
        Node parent(1);
        parent.map=&members;
        Ptr scalar(new Node(5,true)), provider(new Node(6,true)), branch(new Node(7,true));
        NodeMap children;
        branch->map=&children;
        const OUString path(u"a/xyz\0b/foo",11);
        auto leaf=std::u16string_view(path).substr(2,5);
        members.insert({OUString(leaf),scalar});
        members.insert({u"provider",provider});
        members.insert({u"branch",branch});
        assert(!parent.groupLeaf251(leaf.substr(0,3),true).is());
        assert(parent.groupLeaf251(leaf,true)==scalar);
        assert(parent.groupLeaf251(u"provider",false)==provider);
        assert(parent.groupLeaf251(u"branch",false)==branch);
        assert(parent.groupLeaf251(u"provider",true)!=provider);
        assert(parent.groupLeaf251(u"branch",true)!=branch);
        Data data;
        members.owner251=&data;
        data.fail=true;
        try { parent.groupLeaf251(u"lazy",false); assert(false); }
        catch(const std::runtime_error&) {}
        data.fail=false;
        assert(parent.groupLeaf251(u"lazy",true)->layer==4 && data.accesses==2);
        data.fail=true;
        try { parent.groupLeaf251(u"lazy",true); assert(false); }
        catch(const std::runtime_error&) {}
        members.owner251=nullptr;
        members.erase(u"lazy");
        assert(!parent.groupLeaf251(u"lazy",true).is());
        members[OUString(leaf)]=make(31);
        assert(parent.groupLeaf251(leaf,true)->layer==31);
        members.exchange251(children);
        assert(!parent.groupLeaf251(leaf,true).is());
        assert(children.findNode(32,OUString(leaf))->layer==31);
        puts("group leaf views, frozen defaults, provider detachment and lazy retry passed");
    }''')
if sys.argv[2:3] == ['--leaves'] and len(sys.argv) == 4:
    import json
    from xml.etree import ElementTree as ET
    oor = '{http://openoffice.org/2001/registry}'
    names = {4: [], 6: []}
    for file in sorted(Path(sys.argv[3]).glob('*.xcd')):
        for row in ET.parse(file).findall('.//node[@sst-fields251]'):
            assert row.get(oor+'op') == 'replace'
            names[row.get('sst-fields251').count(':')].append(row.attrib[oor+'name'])
    assert [len(names[k]) for k in (4, 6)] == [243, 185]
    def literals(k):
        return ','.join('u'+json.dumps(n) for n in names[k])

    def part(name, start, end):
        raw = (source/name).read_text()
        i = raw.index(start)
        return raw[i:raw.index(end, i)]

    state = part('xcuparser.hxx', '    struct State {', '    rtl::Reference<Node> source251_')
    close = part('xcuparser.cxx', '    State frame(std::move(state_.back()));', '    if (frame.pop')
    element = part('xcsparser.hxx','    struct Element {','    static constexpr unsigned emptyKinds251')
    body = body.replace('int main() {', '''
#include <vector>
struct ProbeFrames {
''' + state + element + '''
    Node* siblingSet251_=nullptr;
    rtl::Reference<Node> siblingTemplate251_;
    std::vector<State> state_;
    void close() {
''' + close + '''
    }
};
struct CountLess: LengthContentsCompare {
    static inline unsigned calls;
    static int compare251(std::u16string_view a,std::u16string_view b) {
        ++calls;
        return LengthContentsCompare::compare251(a,b);
    }
    bool operator()(const OUString& a, const OUString& b) const {
        ++calls;
        return LengthContentsCompare::operator()(a,b);
    }
};
int main() {
    {
        ProbeFrames f;
        NodeMap directory;
        Ptr parent=make(1);
        parent->map=&directory;
        f.state_.reserve(8);
        f.state_.push_back(ProbeFrames::State::Modify(parent));
        ProbeFrames::ElementStack schema;
        schema.reserve(8);
        for (int i=0;i<512;++i) {
            schema.emplace_back(parent,key(i));
            f.state_.push_back(ProbeFrames::State::Modify(f.state_.back().node));
        }
        for (int i=511;i>=0;--i) {
            assert(schema.back().name==key(i));
            schema.pop_back();
            f.close();
        }
        assert(f.state_.size()==1 && parent.use_count()==2);
        std::map<OUString,int,LengthContentsCompare> ref;
        std::mt19937 gen(530);
        for(int i=0;i<8000;++i) {
            auto k=key(gen()%650);
            auto it=directory.find(k);
            assert((it==directory.end()) == !ref.count(k));
            if(it==directory.end() && !ref.empty()) {
                auto previous=it;
                assert((--previous)->first==ref.rbegin()->first);
            }
            f.state_.push_back(ProbeFrames::State::Insert(make(i),k,it.hint251()));
            // Force shifted ranks, deleted entries and intervening replacements.
            auto other=i%11==0?k:key(gen()%650);
            if(i%3==0){directory.erase(other);ref.erase(other);}
            if(i%3==1){directory[other]=make(-i);ref[other]=-i;}
            f.close();
            ref[k]=i;
            assert(directory.find(k)->second->layer==i);
            assert(directory.count251()==ref.size());
        }
        auto next=directory.begin();
        for(const auto& [k,v]:ref) {
            assert(next!=directory.end() && next->first==k && next->second->layer==v);
            ++next;
        }
        assert(next==directory.end());
        auto frozen=make(4);
        frozen->frozen=true;
        directory.insert({u"shared",frozen});
        auto hint=directory.find(u"shared").hint251();
        assert(directory.at251(u"shared",hint)!=frozen && frozen->frozen);
        std::puts("512 nested frames and 8000 intervening edits passed");
        auto compare=[](std::initializer_list<OUString> names){
            std::vector<OUString> sorted(names);
            std::sort(sorted.begin(),sorted.end(),LengthContentsCompare{});
            sorted.erase(std::unique(sorted.begin(),sorted.end()),sorted.end());
            MemberDirectory251<OUString,int,CountLess> index;
            for(const auto& k:sorted) index[k]=1;
            CountLess::calls=0;
            for(const auto& k:names) {
                auto pos=std::lower_bound(sorted.begin(),sorted.end(),k,CountLess{});
                assert(pos!=sorted.end() && !CountLess{}(k,*pos));
            }
            auto original=CountLess::calls;
            CountLess::calls=0;
            for(const auto& k:names) assert(index.find(k)!=index.end());
            assert(CountLess::calls<original);
            std::printf("%zu hits, name comparisons %u -> %u\\n",names.size(),original,CountLess::calls);
            MemberDirectory251<OUString,int,CountLess> normal,hinted;
            unsigned plain=0,reused=0;
            int i=0;
            for(const auto& k:names){
                assert(normal.find(k)==normal.end());
                auto pos=hinted.find(k);
                CountLess::calls=0;
                normal[k]=i;
                plain+=CountLess::calls;
                CountLess::calls=0;
                hinted.at251(k,pos.hint251())=i;
                reused+=CountLess::calls;
                assert(hinted.find(k)->second==normal.find(k)->second);
                ++i;
            }
            assert(reused<plain);
            std::printf("%d insertions, commit comparisons %u -> %u\\n",i,plain,reused);
        };
        compare({''' + literals(4) + '''});
        compare({''' + literals(6) + '''});
    }
''')
with TemporaryDirectory() as tmp:
    exe = Path(tmp)/'directory'
    subprocess.run(['c++','-std=c++20','-I'+str(source),'-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=body,text=True,check=True,cwd=source)
    subprocess.run([exe],check=True)
