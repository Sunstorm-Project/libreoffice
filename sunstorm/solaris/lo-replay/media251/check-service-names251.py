"""Exercise the generated service-name collection against the original vector."""
from pathlib import Path
import runpy
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for name in ('servicemanager.cxx', 'servicemanager.hxx', 'shlib.cxx',
                 'loadsharedlibcomponentfactory.hxx'):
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
using oslModule = void*;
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
    loader = (folder/'shlib.cxx').read_text()
    body = loader[loader.index('\n{', loader.index('detail::loadRegisteredConstructor(')):
                  loader.index('void cppuhelper::detail::loadSharedLibComponentFactory(')]
    harness = r'''
#include <cassert>
#include <string>
#include <string_view>
struct OString : std::string {
    using std::string::string;
    bool isEmpty() const { return empty(); }
    const char* getStr() const { return c_str(); }
};
struct OUString : OString {
    using OString::OString;
    const char* pData = c_str();
};
constexpr int SAL_LOADMODULE_LAZY=1, SAL_LOADMODULE_GLOBAL=2, RTL_TEXTENCODING_UTF8=3;
OUString OStringToOUString(const OString& s, int) { return {s.data(),s.size()}; }
using oslModule = void*;
using ImplementationConstructorFn = int();
int loads, closed, asciiCalls, unicodeCalls, mapped;
bool failMapping;
namespace css::uno {
struct XInterface {};
template<class T> struct Reference {};
struct Environment { static int getCurrent() { return 1; } };
}
namespace css::loader {
struct CannotActivateFactoryException {
    CannotActivateFactoryException(std::string, css::uno::Reference<css::uno::XInterface>) {}
};
}
namespace osl {
struct Module {
    bool held = false;
    bool load(const OUString& path, int flags) {
        assert(flags == 3);
        ++loads;
        return held = path != "absent";
    }
    operator oslModule() const { return held ? &loads : nullptr; }
    void release() { held = false; }
    ~Module() { if (held) ++closed; }
};
}
int first() { return 1; }
int second() { return 2; }
ImplementationConstructorFn* osl_getAsciiFunctionSymbol(oslModule m, const char* s) {
    assert(m == &loads);
    ++asciiCalls;
    return std::string_view(s) == "one" ? first : std::string_view(s) == "two" ? second : nullptr;
}
ImplementationConstructorFn* osl_getFunctionSymbol(oslModule m, const char*) {
    assert(m == &loads);
    ++unicodeCalls;
    return nullptr;
}
int getEnvironment(const OUString&, const OUString&) { return 2; }
auto mapConstructorFn(int a, int b, ImplementationConstructorFn* fp) {
    assert(a == 1 && b == 2);
    ++mapped;
    if (failMapping) throw 1;
    return fp;
}
auto lookup(const OUString& uri, const OUString& environment, const OUString& implementation,
            const OString& symbol, oslModule& handle)
''' + body + r'''
int main() {
    oslModule handle = nullptr;
    auto missing = [&](const char* uri, const OString& name) {
        try { lookup(uri,"gcc3","impl",name,handle); assert(false); }
        catch (const css::loader::CannotActivateFactoryException&) {}
    };
    missing("absent","one");
    missing("lib","unknown");
    assert(!handle && loads == 2 && closed == 1);
    failMapping = true;
    try { lookup("lib","gcc3","impl","one",handle); assert(false); }
    catch (int x) { assert(x == 1); }
    assert(!handle && closed == 2);
    failMapping = false;
    assert(lookup("lib","gcc3","impl","one",handle)() == 1);
    assert(lookup("lib","gcc3","other","two",handle)() == 2);
    missing("lib","unknown");
    missing("lib","\xc3\xa9");
    missing("lib",OString("one\0two",7));
    assert(handle == &loads && loads == 4 && closed == 2);
    assert(mapped == 3 && asciiCalls == 5 && unicodeCalls == 2);
}
'''
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',folder/'loader'],
                   input=harness,text=True,check=True)
    subprocess.run([folder/'loader'],check=True)
print('Generated loader passed reuse, failed load, missing symbol and mapping failure probes')
print('Registration fields and symbol decoding branches passed with host stand-ins')
print('Service names retained empty entries, duplicates, ordering and repeat enumeration')
