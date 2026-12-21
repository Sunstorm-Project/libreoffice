"""Compare deep queries with both upstream walks using the built UNO C++ headers."""
from pathlib import Path
import re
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
int main() {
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
    int reads = 0, hits = 0;
    Graph graph({&parents, &reads});
    for (int i = 1; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            sal_IntPtr a = 8, b = 8, c = 8;
            bool x = original1::recursivelyFindType(&types[j], &types[i], &a);
            bool y = original2::recursivelyFindType(&types[j], &types[i], &b);
            bool z = graph.lookup(i, j, c);
            assert(x == y && x == z);
            if (x) { assert(a == b && b == c); ++hits; }
            else assert(c == 8);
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
    keys = ['uno::XInterface', *sorted(names.keys()-{'uno::XInterface'})]
    index = {s: i for i, s in enumerate(keys)}
    data = [str(len(keys))]
    for key in keys:
        data.append(' '.join(map(str, [len(names[key]), *(index[k] for k in names[key])])))
    code = harness
    for n, unit in enumerate(('compbase', 'implbase_ex'), 1):
        text = (source/(unit+'.cxx')).read_text()
        start = text.index('bool recursivelyFindType(')
        end = text.index('\n}', start)+2
        code = code.replace('WALK'+str(n), text[start:end])
    with tempfile.TemporaryDirectory() as folder:
        exe = Path(folder)/'walk'
        subprocess.run(['c++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-pthread', '-fsanitize=address,undefined', '-I'+str(here.parent),
                        '-x', 'c++', '-', '-o', exe], input=code, text=True, check=True)
        subprocess.run([exe], input='\n'.join(data)+'\n', text=True, check=True)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
