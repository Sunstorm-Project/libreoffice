# SPDX-License-Identifier: MPL-2.0
"""Run the extracted Draw command and service boundaries with counted UNO stand-ins."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

mod = runpy.run_path(str(Path(__file__).resolve().parents[1]/'draw-scanner.py'))
upstream = mod['read'](Path(sys.argv[1]))
trial = mod['apply'](upstream)
for k in upstream:
    for bad in (upstream[k]+upstream[k], trial[k]):
        try:
            mod['apply']({**upstream, k: bad})
        except ValueError:
            continue
        raise ValueError(('changed scanner input accepted', k))
for sources in (upstream, trial):
    assert sources['drviewsa'].count('->ParentDestroyed()') == 1
    for action in ('startScan(', 'configureScannerAndScan('):
        assert sources['drviews2'].count(action) == 1
assert 'ScannerManager::create' not in trial['drviews7']
assert 'ScannerManager::create' not in trial['drviewsa'].split('void DrawViewShell::Construct(')[1]


def conditions(s):
    for name in ('SELECT', 'TRANSFER'):
        part = s['drviews2'].split('case SID_TWAIN_'+name+':')[1]
        yield part[part.index('if'):part.index('try')].split('{')[0].strip()


def state(s):
    data = s['drviews7'].split('#if defined(_WIN32) || defined UNX')[-1]
    if 'SID_TWAIN_SELECT' not in data:
        raise ValueError('Draw scanner state not located')
    return data.split('#endif')[0]


prefix = r'''
#include <cassert>
#include <memory>
#include <string_view>
#include <utility>
#define SAL_INFO(a,b) ((void)0)
#define DBG_UNHANDLED_EXCEPTION(a) (++diagnostics)
using namespace std::literals;
constexpr auto operator""_ustr(const char16_t* s, size_t n) {return std::u16string_view(s,n);}
enum { UNO_QUERY_THROW, SID_TWAIN_SELECT, SID_TWAIN_TRANSFER };
enum class SfxItemState { UNKNOWN, DEFAULT };
int attempts, listeners, queries, diagnostics, fail;
bool registered=true;
struct Exception {};
struct DeploymentException : Exception {};
namespace lang {struct XEventListener {virtual ~XEventListener() = default;};}
struct DrawViewShell {};
struct ScannerEventListener : lang::XEventListener {
    ScannerEventListener(DrawViewShell* p) {assert(p); ++listeners;}
    ~ScannerEventListener() {--listeners;}
};
namespace css { namespace container {} }
namespace container = css::container;
namespace css::container {
struct Providers { bool hasMoreElements() {return registered;} };
struct XContentEnumerationAccess {
    auto createContentEnumeration(std::u16string_view);
};
}
namespace uno {
template<class T> struct Reference {
    std::shared_ptr<T> p;
    Reference()=default;
    Reference(T* obj):p(obj){}
    Reference(T* obj, int):p(obj){}
    bool is() const {return bool(p);}
    T* operator->() const {return p.get();}
};
struct XComponentContext {
    auto getServiceManager(){return new container::XContentEnumerationAccess;}
};
}
auto container::XContentEnumerationAccess::createContentEnumeration(std::u16string_view n){
    assert(n==u"com.sun.star.scanner.ScannerManager");
    ++queries;
    if(fail==3)throw Exception{};
    return uno::Reference<Providers>(fail==4 ? nullptr : new Providers);
}
namespace comphelper {
const uno::Reference<uno::XComponentContext>& getProcessComponentContext(){
    static const uno::Reference<uno::XComponentContext> ctx(new uno::XComponentContext);
    return ctx;
}
}
namespace scanner {
struct XScannerManager2 {};
struct ScannerManager {
    static auto create(const uno::Reference<uno::XComponentContext>&){
        ++attempts;
        if(fail==1 || !registered)throw DeploymentException{};
        if(fail==2)throw Exception{};
        return uno::Reference<XScannerManager2>(new XScannerManager2);
    }
};
}
struct Items {
    int target;
    bool enabled=true;
    SfxItemState GetItemState(int n) const {
        return target==n ? SfxItemState::DEFAULT : SfxItemState::UNKNOWN;
    }
    void DisableItem(int n) {if(target==n)enabled=false;}
};
'''
body = '''
struct View : DrawViewShell {
    uno::Reference<scanner::XScannerManager2> mxScannerManager;
    uno::Reference<lang::XEventListener> mxScannerListener;
    View() { INIT }
    bool enabled(int target) {
        Items rSet{target};
        STATE
        return rSet.enabled;
    }
    bool select() { SELECT return mxScannerListener.is(); return false; }
    bool transfer() { TRANSFER return mxScannerListener.is(); return false; }
};
'''
checks = '''
int main(){
    {View v;
     assert(attempts==0 && listeners==0 && queries==0);
     assert(v.enabled(99) && queries==0);
     registered=false;
     assert(!v.enabled(SID_TWAIN_SELECT) && !v.enabled(SID_TWAIN_TRANSFER));
     registered=true;
     fail=4; assert(!v.enabled(SID_TWAIN_SELECT));
     fail=3; assert(!v.enabled(SID_TWAIN_TRANSFER) && diagnostics==1);
     fail=0;
     assert(v.enabled(SID_TWAIN_SELECT) && v.enabled(SID_TWAIN_TRANSFER));
     assert(attempts==0 && listeners==0 && queries==6);
     fail=1; assert(!v.select());
     fail=2; assert(!v.transfer() && diagnostics==2);
     assert(attempts==2 && listeners==0);
     fail=0;
     assert(v.select() && v.transfer() && v.select());
     assert(v.enabled(SID_TWAIN_TRANSFER) && queries==6);
     assert(attempts==3 && listeners==1);}
    assert(listeners==0);
    {View v; assert(v.transfer() && v.select() && attempts==4 && listeners==1);}
    assert(listeners==0);
}
'''
with tempfile.TemporaryDirectory() as wd:
    for s in (upstream, trial):
        before = s is upstream
        init = mod['initialize'] if before else ''
        select, transfer = conditions(s)
        code = prefix
        if not before:
            for key, name in [('ensure','drviewsa'),('available','drviews7')]:
                assert s[name].count(mod[key]) == 1
                code += mod[key]
        code += body.replace('INIT',init).replace('SELECT',select).replace('TRANSFER',transfer).replace('STATE',state(s))
        code += ('int main(){View v;assert(attempts==1 && listeners==1 && v.select() && v.transfer());}'
                 if before else checks)
        target = Path(wd)/'test'
        subprocess.run(['c++', '-std=c++17', '-Wall', '-Werror', '-x', 'c++', '-', '-o', target],
                       input=code, text=True, check=True)
        subprocess.run([target], check=True)
        print('baseline eager' if before else 'deferred, registration, errors, retry, reuse and lifetime', 'OK')
