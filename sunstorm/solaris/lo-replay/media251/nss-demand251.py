"""Bind the existing comphelper NSS backend only on its first operation."""
from pathlib import Path
import re
import sys

# Exact public imports of the two SPARC objects. Verify these against the
# packaged libraries as well as the upstream declarations at compile time.
imports = {
    'libnspr4.so': 'PR_ErrorToName PR_GetError'.split(),
    'libnss3.so': '''NSS_IsInitialized NSS_NoDB_Init
        HASH_Begin HASH_Create HASH_Destroy HASH_End HASH_Update
        PK11_CipherOp PK11_CreateContextBySymKey PK11_DestroyContext
        PK11_DigestBegin PK11_DigestFinal PK11_DigestOp PK11_Finalize
        PK11_FreeSlot PK11_FreeSymKey PK11_GetBestKeyLength PK11_GetBestSlot
        PK11_GetBestWrapMechanism PK11_ImportSymKey PK11_KeyGen
        PK11_ParamFromIV PK11_UnwrapSymKey SECITEM_FreeItem'''.split(),
}


def table():
    members = []
    loads = []
    for lib, names in imports.items():
        mod = 'nspr' if lib == 'libnspr4.so' else 'nss'
        loads.append(f'''        if (!{mod}.loadRelative(anchor251, "{lib}", SAL_LOADMODULE_NOW))
            throw css::uno::RuntimeException(u"Cannot load {lib}"_ustr);''')
        for name in names:
            members.append(f'    decltype(&::{name}) call_{name};')
            loads.append(f'        resolve251(api.call_{name}, {mod}, "{name}");')
    return '''
namespace comphelper {
struct Nss251 {
''' + '\n'.join(members) + '''
};
const Nss251& nss251();
#ifdef SST_NSS_IMPLEMENTATION
namespace {
void anchor251() {}
template<class F> void resolve251(F& f, osl::Module& mod, const char* name)
{
    f = reinterpret_cast<F>(mod.getFunctionSymbol(name));
    if (!f)
        throw css::uno::RuntimeException(
            u"Missing NSS backend function "_ustr + OUString::createFromAscii(name));
}
}
const Nss251& nss251()
{
    // Do not publish a partial table. A failed initializer can be retried.
    // Successful bindings must outlive every digest and cipher destructor.
    static const Nss251 functions = [] {
        osl::Module nspr, nss;
        Nss251 api{};
''' + '\n'.join(loads) + '''
        nss.release();
        nspr.release();
        return api;
    }();
    return functions;
}
#endif
}
'''


def generate(source, out, base):
    (out/'nss251.hxx').write_text('''#include <osl/module.hxx>
#include <sechash.h>
#include <pk11pub.h>
''' + table())
    items = (base/'inputs').read_text().splitlines()
    order = (base/'order.ld').read_text()
    seen = set()
    pattern = re.compile(r'\b(?:PR|NSS|HASH|PK11|SECITEM)_\w+(?=\()')
    for unit in ('misc/hash', 'crypto/Crypto_NSS'):
        name = 'comphelper/source/' + unit
        text = (source/(name+'.cxx')).read_text()
        seen.update(pattern.findall(text))
        text = pattern.sub(lambda m: 'nss251().call_'+m[0], text)
        if text.count('namespace comphelper') < 1:
            raise ValueError(name)
        include = '#include "nss251.hxx"\n'
        if unit == 'misc/hash':
            include = '#define SST_NSS_IMPLEMENTATION\n'+include
        text = text.replace('namespace comphelper', include+'namespace comphelper', 1)
        # NSPR can return a null pointer for an unregistered error code.
        old = 'OUString(errorText, strlen(errorText), RTL_TEXTENCODING_UTF8)'
        if text.count(old) != 1:
            raise ValueError('Check NSS error handling in '+unit)
        text = text.replace(old, '(errorText ? '+old+' : u"unknown error"_ustr)')
        dest = out/Path(unit).name
        dest.with_suffix('.cxx').write_text(text)
        oldobj, = [p for p in items if p.endswith('/'+name+'.o')]
        newobj = str(dest.with_suffix('.o'))
        items[items.index(oldobj)] = newobj
        order = order.replace(oldobj+'(', newobj+'(')
    expected = set().union(*imports.values())
    if seen != expected:
        raise ValueError(('Review changed NSS API', seen ^ expected))
    for lib in imports:
        dep, = [p for p in items if Path(p).name == lib]
        items.remove(dep)
    (out/'inputs').write_text('\n'.join(items)+'\n')
    (out/'order.ld').write_text(order)


if __name__ == '__main__':
    generate(*map(Path, sys.argv[1:]))
