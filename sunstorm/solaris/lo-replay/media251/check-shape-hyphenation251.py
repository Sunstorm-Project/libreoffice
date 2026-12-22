# SPDX-License-Identifier: MPL-2.0
"""Run the shape setup and EditEngine proxy bodies with a counted language manager."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile


def body(source, method):
    signature = method+'('
    if source.count(signature) != 1:
        raise ValueError('review '+signature)
    start = source.index('\n{', source.index(signature))
    return source[start:source.index('\n}', start)+2]


def check(src, adapter):
    recipe = runpy.run_path(str(Path(__file__).resolve().parents[1]/'shape-hyphenation.py'))
    original = (src/recipe['unit']).read_text()
    shape = adapter.read_text()
    if recipe['render'](original) != shape:
        raise ValueError('shape adapter differs from source replay')
    start = shape.index('            if (!comphelper::IsFuzzing())',
                        shape.index('SvxTextEditSourceImpl::GetBackgroundTextForwarder('))
    setup = shape[start:shape.index('\n            }', start)+14]
    proxy = (src/'editeng/source/misc/unolingu.cxx').read_text()
    for method in ('getLocales', 'hasLocale', 'hyphenate', 'queryAlternativeSpelling',
                   'createPossibleHyphens'):
        if 'GetHyph_Impl();' not in body(proxy, 'HyphDummy_Impl::'+method):
            raise ValueError('review first use of '+method)
    harness = r"""
#include <cassert>
#include <stdexcept>
namespace comphelper {bool fuzz=false; bool IsFuzzing() {return fuzz;}}
namespace uno {
template<class T> struct Reference {
    T* ptr;
    Reference(T* p=nullptr):ptr(p) {}
    bool is() const {return ptr!=nullptr;}
    T* operator->() const {assert(ptr); return ptr;}
};
}
struct XLinguServiceManager2 {
    int calls=0, locale=7;
    bool missing=false, fail=false;
    bool hasLocale(int lang) {return lang==locale;}
    XLinguServiceManager2* getHyphenator() {
        ++calls;
        if (fail) throw std::runtime_error("provider error");
        return missing ? nullptr : this;
    }
} manager;
XLinguServiceManager2* GetLngSvcMgr_Impl() {return &manager;}
struct HyphDummy_Impl {
    uno::Reference<XLinguServiceManager2> xHyph;
    void GetHyph_Impl() GET_IMPL
    bool hasLocale(int rLocale) HAS_LOCALE
};
using Handle=uno::Reference<HyphDummy_Impl>;
struct LinguMgr {
    inline static Handle xHyph;
    inline static bool bExiting=false;
    struct LinguMgrExitLstnr {};
    inline static LinguMgrExitLstnr* pExitLstnr=nullptr;
    static Handle GetHyph() GET
    static Handle GetHyphenator() ACCESS
};
struct Outliner {
    Handle service;
    void SetHyphenator(Handle ref) {service=ref;}
};
void setup(Outliner* mpOutliner) { SETUP }
int main() {
    Outliner a,b,c;
    comphelper::fuzz=true;
    setup(&a);
    assert(!a.service.is() && !LinguMgr::xHyph.is());
    comphelper::fuzz=false;
    setup(&a);
    setup(&b);
    assert(a.service.is() && a.service.ptr==b.service.ptr && manager.calls==0);
    manager.missing=true;
    assert(!a.service->hasLocale(7) && manager.calls==1);
    manager.fail=true;
    try { b.service->hasLocale(7); assert(false); } catch (const std::runtime_error&) {}
    assert(manager.calls==2);
    manager.missing=manager.fail=false;
    assert(a.service->hasLocale(7) && manager.calls==3);
    assert(!b.service->hasLocale(1) && manager.calls==3);
    manager.locale=1;
    assert(b.service->hasLocale(1) && manager.calls==3);
    delete LinguMgr::xHyph.ptr;
    delete LinguMgr::pExitLstnr;
    LinguMgr::xHyph=nullptr;
    LinguMgr::bExiting=true;
    setup(&c);
    assert(!c.service.is() && manager.calls==3);
}
"""
    for key, method in [('GET_IMPL','HyphDummy_Impl::GetHyph_Impl'),
                        ('HAS_LOCALE','HyphDummy_Impl::hasLocale'),
                        ('GET','LinguMgr::GetHyph'), ('ACCESS','LinguMgr::GetHyphenator')]:
        harness = harness.replace(key, body(proxy, method))
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp)/'test'
        subprocess.run([os.getenv('CXX','c++'), '-std=c++17', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                        '-x', 'c++', '-', '-o', exe], input=harness.replace('SETUP',setup),
                       text=True, check=True)
        subprocess.run([exe], check=True)
    print('Shape setup, shared proxy, missing provider, error, retry, repeat and shutdown passed')


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(sys.argv[2]))
