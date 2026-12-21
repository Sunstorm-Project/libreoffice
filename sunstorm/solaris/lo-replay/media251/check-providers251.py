"""Exercise generated UNO provider lists against a vector, including snapshots."""
from pathlib import Path
import runpy
import subprocess
import tempfile

providers = runpy.run_path(str(Path(__file__).resolve().parents[1]/'service-names.py'))['providers']
code = r'''
#include <algorithm>
#include <boost/container/vector.hpp>
#include <cassert>
#include <memory>
#include <vector>
struct Implementation {};
''' + providers + r'''
using Entry = std::shared_ptr<Implementation>;
using List = std::vector<Entry>;
static void verify(const Providers& p, const List& v) {
    assert(p.empty() == v.empty() && p.size() == v.size());
    assert(std::equal(p.begin(),p.end(),v.begin(),v.end()));
    for (size_t i=0;i<v.size();++i) assert(p[i] == v[i]);
}
int main() {
    for (int n : {0,1,2,3,18,54,109}) {
        for (int m : {0,1,2,7,109}) {
            Providers a,b,snapshot;
            List v,w;
            std::weak_ptr<Implementation> watch;
            for (int i=0; i<n+m; ++i) {
                auto x = i%3 == 2 ? watch.lock() : std::make_shared<Implementation>();
                watch = x;
                (i<n ? a:b).push_back(x);
                (i<n ? v:w).push_back(x);
            }
            verify(a,v);
            verify(b,w);
            snapshot = b;
            snapshot = a;
            a.append(b.begin(),b.end());
            auto merged = v;
            merged.insert(merged.end(),w.begin(),w.end());
            verify(snapshot,v);
            verify(a,merged);
            Providers copy(a);
            while (!merged.empty()) {
                auto index = merged.size()/2;
                a.erase(a.begin()+index);
                merged.erase(merged.begin()+index);
                verify(a,merged);
            }
            v.insert(v.end(),w.begin(),w.end());
            verify(copy,v);
            v.clear();
            w.clear();
            snapshot = Providers{};
            b = Providers{};
            if (n+m) assert(!watch.expired());
            copy = Providers{};
            assert(watch.expired());
        }
    }
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'providers'
    subprocess.run(['c++', '-std=c++20', '-O1', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', '-x', 'c++', '-', '-o', exe],
                   input=code, text=True, check=True)
    subprocess.run([exe], check=True)
print('Provider order, duplicate entries, removal, snapshots and lifetime passed')
