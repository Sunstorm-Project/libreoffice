"""Compare generated dispatch with direct native calls into the same table sources."""
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

groups = runpy.run_path('locale-tables251.py')['groups']
abi = r'''
#pragma once
#include <cstddef>
#include <cstdint>
using sal_uInt8=uint8_t;
using sal_uInt16=uint16_t;
using sal_Int16=int16_t;
using sal_Int32=int32_t;
using sal_Unicode=char16_t;
#define SAL_DLLPUBLIC_EXPORT
namespace i18npool { struct Hangul_Index { sal_Unicode code; sal_Int16 address, count; }; }
'''
adapter = r'''
#include <dlfcn.h>
#include <cassert>
#include <string>
#include <string_view>
#define SAL_LOADMODULE_NOW 1
namespace css::uno { using RuntimeException = std::u16string; }
auto operator""_ustr(const char16_t* p, size_t n) { return std::u16string(p,n); }
int mode, opened, pinned;
void* last;
namespace osl {
struct Module {
    void* handle=nullptr;
    bool loadRelative(void(*)(), std::string name, int flags) {
        ++opened;
        assert(flags==1);
        if (!mode) return false;
        handle=dlopen(("./"+name).c_str(), RTLD_NOW|RTLD_LOCAL);
        return handle!=nullptr;
    }
    void* getFunctionSymbol(const char* sym) { return mode==1 ? nullptr : dlsym(handle,sym); }
    void release() { ++pinned; last=handle; handle=nullptr; }
    ~Module() { if (handle) dlclose(handle); }
};
}
'''
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for header in ['sal/types.h','textconversion.hxx','osl/module.hxx',
                   'com/sun/star/uno/RuntimeException.hpp']:
        path = work/header
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(abi if header=='sal/types.h' else '')
    cmd = ['g++','-std=c++20','-I',tmp]
    tests = ['int main() { assert(!opened);']
    count = 0
    for index, group in enumerate(groups):
        src = Path(group+'.cxx')
        objs = [Path(s) for s in Path(group+'.list').read_text().splitlines()]
        files = [Path('/tmp/check/workdir/CustomTarget/i18npool')/o.parent.name/(o.stem+'.cxx')
                 for o in objs]
        # Export the unwrapped functions only in this test library. Force
        # provider-local binding to distinguish them from client dispatch.
        subprocess.run([*cmd,'-shared','-fPIC','-Wl,-Bsymbolic',src,*files,
                        '-o',work/('libsst'+group+'.so')],check=True)
        tests.append(f'''
    for (mode=0;mode<2;++mode) {{
        try {{load_{group}(); assert(false);}}
        catch (const css::uno::RuntimeException&) {{}}
        assert(pinned=={index});
    }}
    load_{group}();
    assert(pinned=={index+1} && opened=={3*(index+1)});''')
        for name,arg in re.findall(r'extern "C" [^;\n]+ (get\w+)\(([^)]*)\);',src.read_text()):
            count += 1
            typ = arg.split('&')[0] if arg else 'int'
            tests.append(f'''    {{
        auto direct=reinterpret_cast<decltype(&{name})>(dlsym(last,"{name}"));
        assert(direct);
        {typ} a=-1,b=-1;
        auto value=direct({'a' if arg else ''});
        assert(value && value=={name}({'b' if arg else ''}) && a==b);
        assert(value=={name}({'b' if arg else ''}) && a==b);
    }}''')
        tests.append(f'    assert(pinned=={index+1} && opened=={3*(index+1)});')
    tests.append('}')
    probe = adapter + Path('dispatch.cxx').read_text() + '\n'.join(tests)
    subprocess.run([*cmd,'-x','c++','-','-ldl','-o',work/'probe'],input=probe,text=True,check=True)
    subprocess.run(['./probe'],cwd=work,check=True)
print(count, 'direct and dispatched getters matched, missing module, symbol and retries passed')
