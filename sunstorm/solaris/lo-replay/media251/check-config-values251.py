"""Exercise the generated parser templates using reference-counted string stand-ins."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
share = runpy.run_path(str(here.parent/'config-names.py'))['share_values']


def original(ext):
    return subprocess.check_output(
        ['git', 'show', 'HEAD:configmgr/source/valueparser.'+ext], cwd=here, text=True)


header, source = share(original('hxx'), original('cxx'))
method = header[header.index('    void shareValue('):header.index('    Type type_;')]
templates = source[source.index('template< typename T > css::uno::Any parseSingleValue('):
                   source.index('css::uno::Any parseValue(\n    OString')]
program = r'''
#include <any>
#include <cassert>
#include <memory>
#include <string>
#include <string_view>
#include <vector>
using sal_Int32 = int;
using namespace std::string_view_literals;
struct OUString {
    std::shared_ptr<std::string> p;
    bool isEmpty() const { return !p || p->empty(); }
    int getLength() const { return p->size(); }
    int hashCode() const { return -1; } // force every entry to collide
    bool operator==(const OUString& o) const { return p && o.p && *p == *o.p; }
};
struct OString: std::string {
    using std::string::string;
    bool isEmpty() const { return empty(); }
    const char* getStr() const { return data(); }
    int getLength() const { return size(); }
};
struct ValueParser {
    OUString recentValues_[128];
''' + method + r'''
};
namespace css::uno {
using Any = std::any;
struct RuntimeException { explicit RuntimeException(const char16_t*) {} };
}
constexpr auto operator ""_ustr(const char16_t* p, size_t) { return p; }
namespace xmlreader { struct Span { const char* begin; int length; }; }
#define RTL_CONSTASCII_STRINGPARAM(s) s,sizeof(s)-1
int rtl_str_indexOfStr_WithLength(const char* p,int n,const char* q,int m) {
    auto i=std::string_view(p,n).find(std::string_view(q,m));
    return i==std::string_view::npos ? -1 : int(i);
}
namespace comphelper {
template<class T> auto containerToSequence(const T& x) { return x; }
}
bool parseValue(xmlreader::Span s, OUString* v) {
    v->p=std::make_shared<std::string>(s.begin,s.length);
    return true;
}
bool parseValue(xmlreader::Span s, int* v) {
    if (s.length!=1 || *s.begin<'0' || *s.begin>'9') return false;
    *v=*s.begin-'0';
    return true;
}
''' + templates + r'''
int main() {
    OUString retained;
    {
        ValueParser parser;
        auto one=[&](std::string_view s) {
            return std::any_cast<OUString>(parseSingleValue<OUString>(
                {s.data(),int(s.size())},parser));
        };
        retained=one("A\0B"sv);
        assert(retained.p==one("A\0B"sv).p);
        assert(retained.p!=one("A\0C"sv).p);
        assert(retained.p!=one("A\0B"sv).p);
        std::string limit(1024,'x'), large(1025,'y');
        assert(one(limit).p==one(limit).p);
        assert(one(large).p!=one(large).p);
        std::string list="é::é::::x::";
        auto a=std::any_cast<std::vector<OUString>>(parseListValue<OUString>(
            "::",{list.data(),int(list.size())},parser));
        assert(a.size()==5 && a[0].p==a[1].p && *a[0].p=="é");
        assert(a[2].isEmpty() && *a[3].p=="x" && a[4].isEmpty());
        assert(one("x").p==a[3].p);
        auto b=std::any_cast<std::vector<int>>(parseListValue<int>("",{"2 3",3},parser));
        assert(b.size()==2 && b[0]==2 && b[1]==3);
        try { parseListValue<int>("",{"2 ?",3},parser); assert(false); }
        catch(const css::uno::RuntimeException&) {}
    }
    assert(*retained.p=="A\0B"sv && retained.p.use_count()==1);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'values'
    subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-x', 'c++',
                    '-', '-o', binary], input=program, text=True, check=True)
    subprocess.run([binary], check=True)
print('String sharing, eviction, list boundaries, numeric errors and parser lifetime passed')
