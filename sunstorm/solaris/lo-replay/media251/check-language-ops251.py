"""Exercise the generated ICU operations with host ICU and a UTF-16 string adapter."""
from pathlib import Path
import subprocess
import tempfile

header = Path('language-ops251.hxx').read_text().split('#ifndef SST_LANGUAGE_PROVIDER')[0]
body = Path('language-ops251.cxx').read_text().replace('#include "language-ops251.hxx"', '')
loader = Path('language-ops251.hxx').read_text().split('#ifndef SST_LANGUAGE_PROVIDER')[1]
loader = loader[loader.index('namespace sstlang251'):loader.index('#endif')]
adapter = r'''
#include <string_view>
#define SAL_LOADMODULE_NOW 1
auto operator""_ustr(const char16_t* s, size_t n) { return std::u16string(s,n); }
namespace css::uno { using RuntimeException = std::u16string; }
int mode, loads, pins;
namespace osl {
struct Module {
    bool loadRelative(void(*)(), std::string_view name, int flags) {
        ++loads;
        assert(name=="libsstlanguage.so" && flags==1);
        return mode!=0;
    }
    static const sstlang251::Operations* incomplete() {
        static sstlang251::Operations ops = *sstlang251::sst_language_v1();
        ops.formula = nullptr;
        return &ops;
    }
    auto getFunctionSymbol(std::string_view name) {
        assert(name=="sst_language_v1");
        return mode==1 ? nullptr : (mode==2 ? incomplete : sstlang251::sst_language_v1);
    }
    void release() { ++pins; }
};
}
'''
probe = r'''
#include <cassert>
#include <string>
#include <cstdint>
#define SAL_DLLPUBLIC_EXPORT
using sal_Int32=int32_t;
using sal_Unicode=char16_t;
struct OUString: std::u16string {
    using std::u16string::u16string;
    auto getStr() const { return data(); }
    int32_t getLength() const { return size(); }
};
''' + header.replace('#pragma once', '').replace('#include <rtl/ustring.hxx>', '') + body + adapter + loader + r'''
using namespace sstlang251;
int main() {
    assert(!loads);
    for (; mode<3; ++mode) {
        try { get(); assert(false); }
        catch (const css::uno::RuntimeException&) {}
        assert(!pins);
    }
    auto& api = get();
    assert(&api==&get() && pins==1 && loads==4);
    OUString out;
    auto run = [&](const char16_t* expr, int n, bool replace, bool global) {
        return api.formula(expr, u"a1b2c3", u"<$1>", n, replace, global, out);
    };
    assert(run(u"([0-9])", 2, false, false)==Result::Text && out==u"2");
    assert(run(u"([0-9])", 4, false, false)==Result::Unavailable);
    assert(run(u"[", 1, false, false)==Result::Invalid);
    assert(run(u"[0-9]", 1, true, false)==Result::Invalid);
    assert(run(u"([0-9])", 1, true, false)==Result::Text && out==u"a<1>b2c3");
    assert(run(u"([0-9])", 2, true, false)==Result::Text && out==u"a1b<2>c3");
    assert(run(u"([0-9])", 1, true, true)==Result::Text && out==u"a<1>b<2>c<3>");
    UErrorCode status = U_ZERO_ERROR;
    assert(api.matches(u"test",u"TEST",UREGEX_CASE_INSENSITIVE,status,false));
    assert(!api.matches(u"test",u"TEST",0,status,false));
    assert(api.matches(u"abc",u"abcdef",0,status,true));
    icu::UnicodeString output;
    assert(api.percent(icu::Locale::getUS(), 35, status,output) && output==u"35%");
    auto d = api.open(&status);
    assert(U_SUCCESS(status) && d);
    api.setText(d,"some ordinary Latin text in this sample",-1,&status);
    int32_t count=0;
    auto matches=api.detectAll(d,&count,&status);
    assert(U_SUCCESS(status) && count>0 && api.getName(matches[0],&status));
    assert(api.getConfidence(matches[0],&status)>0 && U_SUCCESS(status));
    api.close(d);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'test'
    subprocess.run(['g++', '-std=c++20', '-x', 'c++', '-', '-licui18n', '-licuuc',
                    '-o', binary], input=probe, text=True, check=True)
    subprocess.run([binary], check=True)
print('Host ICU regex formulas, matches, percent and charset operations passed')
