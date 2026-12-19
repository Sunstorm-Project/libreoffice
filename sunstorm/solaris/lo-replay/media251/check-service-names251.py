"""Exercise the generated service-name collection against the original vector."""
from pathlib import Path
import runpy
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for suffix in ('cxx', 'hxx'):
        name = 'servicemanager.'+suffix
        (folder/name).write_bytes(subprocess.check_output(
            ['git', 'show', 'HEAD:cppuhelper/source/'+name], cwd=root))
    for script in ('service-storage.py', 'service-names.py'):
        runpy.run_path(str(root/script))['adapt'](folder)
    h = (folder/'servicemanager.hxx').read_text()
    decl = h[h.index('        class Names {'):h.index('        struct Implementation {')]
    code = '''
#include <algorithm>
#include <cassert>
#include <memory>
#include <vector>
#include <string>
struct OUString : std::string { OUString(std::string x):std::string(x){} OUString()=default; bool isEmpty() const {return empty();} };
''' + decl + '''
int main() {
    for (int count : {0,1,2,3,6,128}) {
        Names names;
        std::vector<OUString> reference;
        for(int i=0;i<count;++i) {
            OUString value = (i+count)%4 ? std::to_string(i) : std::string();
            names.push_back(value);
            reference.push_back(value);
        }
        for(int repeat=0;repeat<2;++repeat) {
            assert(names.size()==reference.size());
            assert(names.empty()==reference.empty());
            assert(std::equal(names.begin(),names.end(),reference.begin(),reference.end()));
            std::vector<OUString> copy(names.size());
            std::copy(names.begin(), names.end(), copy.begin());
            assert(copy==reference);
        }
        if(count) {
            auto first = reference.front();
            names.push_back(*names.begin());
            reference.push_back(first);
            assert(std::equal(names.begin(), names.end(), reference.begin(), reference.end()));
        }
    }
}
'''
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',folder/'check'],
                   input=code,text=True,check=True)
    subprocess.run([folder/'check'],check=True)
print('Service names retained empty entries, duplicates, ordering and repeat enumeration')
