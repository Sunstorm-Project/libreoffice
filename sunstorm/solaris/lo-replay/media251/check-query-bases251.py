"""Compare deep queries with all three upstream walks using the built UNO C++ headers."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
harness = r'''
#include "query-bases251.hxx"
#include <cassert>
#include <iostream>
#include <stdexcept>
#include <string>
#include <thread>
using sal_Int32 = int;
using sal_IntPtr = long;
struct typelib_TypeDescriptionReference { int key; };
struct typelib_InterfaceTypeDescription : typelib_TypeDescriptionReference {
    int nBaseTypes = 0;
    typelib_InterfaceTypeDescription** ppBaseTypes = nullptr;
};
bool td_equals(typelib_TypeDescriptionReference const* a, typelib_TypeDescriptionReference const* b)
{ return a->key == b->key; }
namespace original1 { WALK1 }
namespace original2 { WALK2 }
namespace desktop { WALK3 }
using Parents = std::vector<std::vector<int>>;
struct Provider {
    Parents const* parents;
    int* reads;
    static bool root(int n) { return n == 0; }
    [[noreturn]] static void invalid(int) { throw std::invalid_argument("bad provider"); }
    std::vector<int> bases(int n) const {
        if (reads) ++*reads;
        if (size_t(n) >= parents->size()) invalid(n);
        return (*parents)[n];
    }
};
using Graph = sst_query251::Bases<int, sal_IntPtr, Provider>;
// Count live name objects after the temporary provider vectors are gone.
// Re-read every non-root parent from freshly created names.
struct Counted {
    static inline int live = 0;
    int id;
    Counted(int i):id(i){++live;}
    Counted(Counted const& n):Counted(n.id){}
    ~Counted(){--live;}
    bool operator<(Counted const& n) const { return id<n.id; }
    bool operator==(Counted const& n) const { return id==n.id; }
};
struct Named {
    Parents const& parents;
    static bool root(Counted const& n) {return n.id==0;}
    [[noreturn]] static void invalid(Counted const&) {throw std::invalid_argument("invalid type");}
    std::vector<Counted> bases(Counted const& n) const {
        auto const& p=parents.at(n.id);
        return {p.begin(),p.end()};
    }
};
static void checkNames(Parents const& parents) {
    struct Collision {
        std::size_t operator()(Counted const& n) const { return n.id & 7; }
    };
    sst_query251::Bases<Counted,sal_IntPtr,Named,Collision> graph(Named{parents});
    int rows=int(parents.size())-1;
    for(int i=rows;i>0;--i){
        sal_IntPtr offset=0;
        assert(!graph.lookup(i,0,offset));
    }
    for(int i=1;i<=rows;++i)
        for(int j:parents[i]) if(j){
            sal_IntPtr offset=0;
            assert(graph.lookup(i,j,offset));
        }
    std::cerr<<Counted::live<<" retained names for "<<rows<<" rows\n";
    assert(Counted::live==rows);
}
// Insert the actual desktop wrappers below. These adapters observe the
// boundary with the weak base and cppuhelper independently of graph tests.
namespace css::uno {
enum TypeClass { TypeClass_INTERFACE, Invalid };
struct Type {
    TypeClass cls;
    std::string pTypeName;
    TypeClass getTypeClass() const { return cls; }
    Type const* getTypeLibType() const { return this; }
};
struct Any {
    void* value;
    bool hasValue() const { return value != nullptr; }
};
}
struct OUString {
    static std::string const& unacquired(std::string const* p) { return *p; }
};
namespace cppu {
struct class_data { unsigned calls = 0; };
css::uno::Any ImplHelper_queryNoXInterface(css::uno::Type const& type, class_data* cd, void* self)
{
    ++cd->calls;
    if (type.cls != css::uno::TypeClass_INTERFACE)
        throw std::invalid_argument("interface required");
    if (type.pTypeName == "bad")
        throw std::runtime_error("provider");
    return {type.pTypeName == "match" ? self : nullptr};
}
}
namespace comphelper {
struct WeakComponentImplHelperBase {
    int identity;
    int result;
    unsigned calls = 0;
    css::uno::Any queryInterface(css::uno::Type const&) { ++calls; return {&result}; }
};
struct WeakImplHelperBase : WeakComponentImplHelperBase { ~WeakImplHelperBase(); };
WRAPPERS
template<typename Base, typename Query> void exercise(Query query) {
    using namespace css::uno;
    cppu::class_data data;
    Base base;
    std::string root = "com.sun.star.uno.XInterface";
    assert(query(Type{TypeClass_INTERFACE, root}, &data, &base).value == &base.result);
    assert(data.calls == 0);
    assert(query(Type{TypeClass_INTERFACE, "match"}, &data, &base).value == &base);
    assert(query(Type{TypeClass_INTERFACE, "absent"}, &data, &base).value == &base.result);
    try { query(Type{Invalid, root}, &data, &base); assert(false); }
    catch (std::invalid_argument const&) {}
    try { query(Type{TypeClass_INTERFACE, "bad"}, &data, &base); assert(false); }
    catch (std::runtime_error const&) {}
    assert(data.calls == 4 && base.calls == 2);
}
}
int main() {
    using namespace comphelper;
    exercise<WeakImplHelperBase>(WeakImplHelper_query);
    exercise<WeakComponentImplHelperBase>(WeakComponentImplHelper_query);
    int n;
    assert(std::cin >> n);
    Parents parents(n);
    std::vector<typelib_InterfaceTypeDescription> types(n);
    std::vector<std::vector<typelib_InterfaceTypeDescription*>> ptrs(n);
    int multiple = 0;
    for (int i = 0; i < n; ++i) {
        auto& type = types[i];
        type.key = i;
        assert(std::cin >> type.nBaseTypes);
        assert((i == 0) == (type.nBaseTypes == 0));
        multiple += type.nBaseTypes > 1;
        for (int j = 0; j < type.nBaseTypes; ++j) {
            int k;
            assert(std::cin >> k && k >= 0 && k < n);
            parents[i].push_back(k);
            ptrs[i].push_back(&types[k]);
        }
        type.ppBaseTypes = ptrs[i].data();
    }
    checkNames(parents);
    assert(!Counted::live);
    int reads = 0, hits = 0;
    Graph graph({&parents, &reads});
    for (int i = 1; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            sal_IntPtr a = 8, b = 8, c = 8;
            bool x = original1::recursivelyFindType(&types[j], &types[i], &a);
            bool y = original2::recursivelyFindType(&types[j], &types[i], &b);
            sal_IntPtr d = 8;
            bool w = desktop::recursivelyFindType(&types[j], &types[i], &d);
            assert(w == x && (!w || d == a));
            bool z = graph.lookup(i, j, c);
            assert(x == y && x == z);
            if (x) { assert(a == b && b == c); ++hits; }
            else assert(c == 8);
        }
    }
    // Compare warm runs with the original per-entry walk, using different
    // initial offsets and demanding each interface in the actual registry.
    enum class Result { Found, Absent, Registered };
    for (int first=1; first<n; first+=17) {
        int stop=std::min(first+17,n);
        for (int j=0; j<n; ++j) {
            int cursor=first, expected=first;
            sal_IntPtr offset=-1, value=0;
            for (; expected<stop; ++expected) {
                value=expected*8;
                if (original1::recursivelyFindType(&types[j],&types[expected],&value))
                    break;
            }
            int next=first;
            auto result=graph.lookupRun<Result>(cursor,stop,j,offset,
                [&](int i,sal_IntPtr& start) {
                    assert(i==next++);
                    start=i*8;
                    return &types[i].key;
                });
            assert(next==cursor+1);
            if (expected==stop)
                assert(result==Result::Absent && cursor==stop-1 && offset==-1);
            else
                assert(result==Result::Found && cursor==expected && offset==value);
        }
    }
    assert(reads == n-1 && hits > 0 && multiple > 0);
    std::cout << n << " interfaces, " << multiple << " multiple, "
              << (n-1)*n << " pairs, " << hits << " inherited hits, "
              << reads << " registry reads\n";
    // Diamond plus a third branch. Missing bases may become available later.
    Parents p{{}, {0}, {1}, {1}, {2,3,5}, {0}, {7}, {6}, {9}};
    Graph g({&p, nullptr});
    sal_IntPtr offset = 12;
    assert(g.lookup(4, 1, offset) && offset == 12);
    assert(g.lookup(4, 5, offset) && offset == 12+2*sizeof(void*));
    for (int i : {6, 8}) {
        try { g.lookup(i, 1, offset); assert(false); }
        catch (std::invalid_argument const&) {}
    }
    p.push_back({1});
    offset = 0;
    assert(g.lookup(8, 1, offset) && !offset);
    // Root slots count even when they precede a real parent. Keep the
    // first occurrence of a shared ancestor and use the full branch width.
    Parents extra{{},{0},{0,1,0},{1,2,1},{0,2,3},{4},{5,2}};
    // Cold misses must refresh a formerly missing target and stop before
    // another provider is selected. Registered entries split warm runs.
    {
        Parents paths{{},{0},{1},{0},{3},{2,4},{9}};
        int probes=0;
        Graph lazy({&paths,&probes});
        int list[]={2,4,5,6};
        int boundary=3;
        auto read=[&](int i, sal_IntPtr& off) -> const int* {
            off=100*i;
            return i==boundary ? nullptr : &list[i];
        };
        int at=0;
        sal_IntPtr pos=19;
        assert(lazy.lookupRun<Result>(at,4,3,pos,read)==Result::Absent);
        assert(at==0 && pos==19 && probes==2);
        assert(lazy.lookupRun<Result>(at,4,3,pos,read)==Result::Found);
        assert(at==1 && pos==100 && probes==4);
        at=0;
        assert(lazy.lookupRun<Result>(at,4,7,pos,read)==Result::Absent);
        assert(at==2 && probes==5);
        at=0;
        assert(lazy.lookupRun<Result>(at,4,7,pos,read)==Result::Registered);
        assert(at==3 && pos==100 && probes==5);
        boundary=1;
        at=0;
        assert(lazy.lookupRun<Result>(at,4,3,pos,read)==Result::Registered && at==1);
        boundary=-1;
        try { lazy.lookupRun<Result>(at,4,7,pos,read); assert(false); }
        catch(std::invalid_argument const&) {}
        assert(at==3 && pos==100);
        paths[6]={1};
        assert(lazy.lookupRun<Result>(at,4,1,pos,read)==Result::Found && pos==300);
    }
    Graph ordered({&extra,nullptr});
    offset = 0;
    assert(ordered.lookup(6,2,offset) && offset == sizeof(void*));
    offset = 0;
    assert(ordered.lookup(6,1,offset) && offset == 2*sizeof(void*));
    offset = 13;
    assert(!ordered.lookup(6,0,offset) && offset==13);
    assert(!ordered.lookup(6,6,offset) && offset==13);
    offset = std::numeric_limits<sal_IntPtr>::max();
    try { ordered.lookup(6,2,offset); assert(false); }
    catch (std::invalid_argument const&) {}
    assert(offset==std::numeric_limits<sal_IntPtr>::max());
    // Width overflow must leave the unpublished row available for retry.
    Parents doubled{{},{0}};
    for(int i=1;i<=7;++i) doubled.push_back({i,i});
    sst_query251::Bases<int,signed char,Provider> narrow({&doubled,nullptr});
    signed char narrowOffset = 0;
    try { narrow.lookup(8,1,narrowOffset); assert(false); }
    catch(std::invalid_argument const&) {}
    doubled[8]={7};
    assert(narrow.lookup(8,1,narrowOffset) && narrowOffset==0);
    // A single-parent run can inherit a wide branch. The next sibling
    // starts after the entire inherited span, including implicit roots.
    Parents chain{{},{0},{0,0,1}};
    for (int i=3; i<260; ++i) chain.push_back({i-1});
    chain.push_back({0});
    chain.push_back({259,260,259});
    Graph nested({&chain,nullptr});
    offset=11;
    assert(nested.lookup(261,260,offset) && offset==11+3*sizeof(void*));
    offset=11;
    assert(nested.lookup(261,1,offset) && offset==11+2*sizeof(void*));
    // Rehashing a previously published name would throw. Splitting
    // colliding chains must use only the hash saved on insertion.
    struct SplitHash {
        int& failure() const { static int key=0; return key; }
        size_t operator()(int key) const {
            if (key==failure()) throw std::runtime_error("hash");
            return (key%2)*16;
        }
    };
    Parents split(34,{0});
    int visits=0;
    sst_query251::Bases<int,sal_IntPtr,Provider,SplitHash> partition({&split,&visits});
    for (int i=1;i<=16;++i) assert(!partition.lookup(i,1,offset));
    SplitHash{}.failure()=9;
    assert(!partition.lookup(17,1,offset));
    SplitHash{}.failure()=18;
    try { partition.lookup(18,1,offset);assert(false); }
    catch(std::runtime_error const&) {}
    SplitHash{}.failure()=0;
    for (int i=1;i<=16;++i) assert(!partition.lookup(i,1,offset));
    assert(visits==17);
    for (int i=1;i<=33;++i) assert(!partition.lookup(i,1,offset));
    for (int i=33;i>0;--i) assert(!partition.lookup(i,1,offset));
    assert(visits==33);
    // A deep shared diamond must take work proportional to the graph.
    Parents shared{{},{0},{0}};
    for (int i=2;i<=30;++i) shared.push_back({i,i});
    Graph diamond({&shared,nullptr});
    offset = 0;
    assert(!diamond.lookup(1,2,offset));
    assert(!diamond.lookup(31,1,offset) && offset==0);
    assert(diamond.lookup(31,2,offset) && offset==0);
    // Concurrent insertions grow every array during lookups.
    Parents wide{{}, {0}};
    for(int i=2;i<=2048;++i) wide.push_back({0,1});
    Graph growth({&wide,nullptr});
    std::vector<std::thread> writers;
    for (int i=0;i<8;++i)
        writers.emplace_back([&,i] {
            for (int j=2;j<=2048;++j) {
                sal_IntPtr v=0;
                assert(growth.lookup(2+(j-2+251*i)%2047,1,v) && v==sizeof(void*));
            }
        });
    for(auto& writer:writers) writer.join();
    Graph concurrent({&p, nullptr});
    std::vector<std::thread> threads;
    for (int i = 0; i < 8; ++i)
        threads.emplace_back([&]() {
            for (int j = 0; j < 1000; ++j) {
                sal_IntPtr v = 0;
                assert(concurrent.lookup(4, 3, v) && v == sizeof(void*));
                assert(!concurrent.lookup(4, 0, v));
            }
        });
    for (auto& t : threads) t.join();
}
'''


def run(headers, source):
    names = {}
    for module in ('udkapi', 'offapi'):
        root = headers/module/'normal/com/sun/star'
        if not root.is_dir():
            raise ValueError(root)
        for path in root.rglob('*.hdl'):
            text = path.read_text()
            if 'class SAL_NO_VTABLE' not in text:
                continue
            line, = [s for s in text.splitlines() if s.startswith('class SAL_NO_VTABLE')]
            head, _, bases = line.partition(' : ')
            key = '::'.join(path.relative_to(root).with_suffix('').parts)
            if not head.endswith(' '+path.stem) or key in names:
                raise ValueError(path)
            names[key] = []
            if bases:
                for item in bases.split(', '):
                    names[key].append(re.fullmatch(r'public ::css::([\w:]+)', item)[1])
    exercise(names,source)


def binary_names(program):
    # Independent source of the hierarchy for host checks without generated HDL.
    import struct
    tables = runpy.run_path(str(here/'registry-layout251.py'))['directories']
    names = {}
    for path in ('types.rdb','types/offapi.rdb'):
        data = (program/path).read_bytes()
        def word(pos):
            return struct.unpack_from('<I',data,pos)[0]
        def string(pos):
            size = word(pos)
            at = pos
            if size & 0x80000000:
                at = size & 0x7fffffff
                size = word(at)
            if size >= 2**31 or at+4+size > len(data):
                raise ValueError('invalid indexed name')
            return data[at+4:at+4+size],pos+4+(size if at==pos else 0)
        def key(name):
            return name.decode('ascii').removeprefix('com.sun.star.').replace('.','::')
        for namespace,(_,entries) in tables(data).items():
            for name,_,at in entries:
                if data[at] & 63 != 5:
                    continue
                full = key(b'.'.join((*namespace,name)))
                if full in names:
                    raise ValueError(full)
                bases = names[full] = []
                pos = at+5
                for _ in range(word(at+1)):
                    base,pos = string(pos)
                    bases.append(key(base))
                    if data[at] & 64:
                        count = word(pos)
                        pos += 4
                        for _ in range(count):
                            _,pos = string(pos)
    return names


def exercise(names,source):
    keys = ['uno::XInterface', *sorted(names.keys()-{'uno::XInterface'})]
    index = {s: i for i, s in enumerate(keys)}
    data = [str(len(keys))]
    for key in keys:
        data.append(' '.join(map(str, [len(names[key]), *(index[k] for k in names[key])])))
    code = harness
    paths = (source/'compbase.cxx', source/'implbase_ex.cxx',
             source.parents[1]/'comphelper/source/misc/compbase.cxx')
    for n, path in enumerate(paths, 1):
        text = path.read_text()
        start = text.index('bool recursivelyFindType(')
        end = text.index('\n}', start)+2
        code = code.replace('WALK'+str(n), text[start:end])
    transform = runpy.run_path(str(here.parent/'query-bases.py'))['desktop']
    adapted = transform(paths[2].read_text())
    start = adapted.index('css::uno::Any WeakComponentImplHelper_query(')
    code = code.replace('WRAPPERS', adapted[start:adapted.index('} // namespace comphelper', start)])
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder)/'walk'
        subprocess.run(['c++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-pthread', '-fsanitize=address,undefined', '-I'+str(here.parent),
                        '-x', 'c++', '-', '-o', exe], input=code, text=True, check=True)
        subprocess.run([exe], input='\n'.join(data)+'\n', text=True, check=True)


if __name__ == '__main__':
    if sys.argv[1] == '--binary':
        exercise(binary_names(Path(sys.argv[2])), Path(sys.argv[3]))
    else:
        run(*map(Path, sys.argv[1:]))
