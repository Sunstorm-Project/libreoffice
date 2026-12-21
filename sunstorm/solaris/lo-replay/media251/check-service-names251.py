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
    # Exercise the generated ownership and symbol branches with a host
    # lifetime probe and a decoder that reports every non-ASCII input.
    s = (folder/'servicemanager.cxx').read_text()
    registration = h[h.index('            struct Registration final'):h.index('            Origin origin;')]
    symbol = s[s.index('auto const symbol ='):s.index('            if (attrConstructor.isEmpty())')]
    probe = r'''
#include <cassert>
#include <memory>
#include <string>
#include <utility>
using OUString = std::string;
using OString = std::string;
using sal_Int32 = int;
namespace css::uno {
struct XComponentContext {};
template<class T> using Reference = std::shared_ptr<T>;
}
namespace rtl { template<class T> using Reference = std::shared_ptr<T>; }
namespace salhelper { struct SimpleReferenceObject {}; }
''' + registration + r'''
constexpr int RTL_TEXTENCODING_UTF8 = 1;
OString OUStringToOString(const OUString& s, int) { return s; }
struct Span {
    const char* begin;
    int length;
    OUString convertFromUtf8() const {
        if (length && static_cast<unsigned char>(*begin) == 255) throw 1;
        return length ? "decoded" : "";
    }
    Span getAttributeValue(bool) const { return *this; }
};
OString read(Span reader_) {
    OString attrConstructor;
''' + symbol + r'''
    return attrConstructor;
}
int main() {
    auto context = std::make_shared<css::uno::XComponentContext>();
    std::weak_ptr watch(context);
    Origin current(new Registration("loader","uri","gcc3","prefix",context,"first"));
    Origin first = current, second = current;
    current.reset(new Registration("loader","uri","gcc3","",nullptr,"second"));
    context.reset();
    first.reset();
    assert(!watch.expired() && second->rdbFile == "first" && current->rdbFile == "second");
    second.reset();
    assert(watch.expired());
    char bytes[] = "symbolX";
    auto name = read({bytes,6});
    bytes[0] = 'x';
    assert(name == "symbol" && read({nullptr,0}).empty());
    assert(read({"a\xc3\xa9",3}) == "decoded");
    try { read({"\xff",1}); assert(false); } catch (int e) { assert(e == 1); }
}
'''
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',folder/'probe'],
                   input=probe,text=True,check=True)
    subprocess.run([folder/'probe'],check=True)
print('Registration fields and symbol decoding branches passed with host stand-ins')
print('Service names retained empty entries, duplicates, ordering and repeat enumeration')
