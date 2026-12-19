"""Host probe for first-use loading, complete binding and retry on failure."""
from pathlib import Path
import runpy
import subprocess
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('nss-demand251.py')))
imports = api['imports']
names = [(lib, name) for lib, funcs in imports.items() for name in funcs]
probe = r'''
#include <cassert>
#include <string>
#include <string_view>
#include <utility>
#define SAL_LOADMODULE_NOW 1
#define SST_NSS_IMPLEMENTATION
using namespace std::literals;
auto operator""_ustr(const char16_t* p, size_t n) { return std::u16string(p,n); }
struct OUString {
    static std::u16string createFromAscii(std::string name) {
        return {name.begin(),name.end()};
    }
};
namespace css::uno { using RuntimeException = std::u16string; }
using Func = int(*)();
'''
for i, (_, name) in enumerate(names):
    probe += f'int {name}() {{return {i};}}\n'
probe += '''
struct Entry { std::string_view lib, name; Func fn; };
Entry entries[] = {
''' + ''.join(f'    {{"{lib}", "{name}", &{name}}},\n' for lib, name in names) + '''
};
int loads, pins, openHandles, symbols;
std::string_view absent;
namespace osl {
struct Module {
    std::string_view file;
    ~Module() { if (!file.empty()) --openHandles; }
    bool loadRelative(void(*)(), std::string_view lib, int flags) {
        assert(flags==1);
        ++loads;
        if (lib==absent) return false;
        file=lib;
        ++openHandles;
        return true;
    }
    Func getFunctionSymbol(std::string_view key) {
        ++symbols;
        for (auto e: entries) if (key==e.name && file==e.lib)
            return key==absent ? nullptr : e.fn;
        assert(false);
        return nullptr;
    }
    void release() { assert(!file.empty()); ++pins; file={}; }
};
}
''' + api['table']() + '''
void reject(std::string_view missing) {
    absent=missing;
    try { comphelper::nss251(); assert(false); }
    catch (const css::uno::RuntimeException& e) {
        assert(e.find(OUString::createFromAscii(std::string(missing)))!=e.npos);
    }
    assert(!pins && !openHandles);
}
int main() {
    assert(!loads && !symbols);
    reject("libnspr4.so");
    reject("libnss3.so");
    for (auto e: entries) reject(e.name);
    absent={};
    loads=symbols=0;
    for (int round=0; round!=3; ++round) {
        auto& api=comphelper::nss251();
''' + ''.join(f'        assert(api.call_{name}()=={i});\n'
              for i, (_, name) in enumerate(names)) + '''
        assert(loads==2 && pins==2 && openHandles==2 && symbols==std::size(entries));
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'probe'
    subprocess.run(['c++', '-std=c++20', '-x', 'c++', '-', '-o', binary],
                   input=probe, text=True, check=True)
    subprocess.run([binary], check=True)
print(len(names), 'bindings, missing modules, missing functions, retry and reuse passed')
