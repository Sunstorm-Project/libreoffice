# SPDX-License-Identifier: MPL-2.0
"""Exercise both file property implementations with the same sorted_vector."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
overlay = runpy.run_path(str(here/'file-properties251.py'))['overlay']


def extract(src):
    header, inline, body = ((src/f).read_text() for f in ('filtask.hxx','filinl.hxx','filtask.cxx'))
    types = header[header.index('        class MyProperty\n'):header.index('        class UnqPathData')]
    ctor = body[body.index('TaskManager::MyProperty::MyProperty('):body.index('#include "filinl.hxx"')]
    methods = inline[inline.index('inline const bool&'):]
    start = body.index('void TaskManager::insertDefaultProperties( std::unique_lock')
    return types, ctor+methods+body[start:body.index('\n}',start)+2]


def test(src, include, tmp, candidate):
    types, methods = extract(src)
    code = r'''
#include "o3tl/sorted_vector.hxx"
#include "rtl/ref.hxx"
using oslInterlockedCount = int;
#define osl_atomic_increment(p) __sync_add_and_fetch((p),1)
#define osl_atomic_decrement(p) __sync_sub_and_fetch((p),1)
#include <memory>
#include <string>
#include <mutex>
#include <unordered_map>
#include <iostream>
using OUString = std::string;
using sal_Int32 = int;
using sal_Int16 = short;
namespace css {
namespace uno { using Type = std::string; using Any = std::string; }
namespace beans { enum PropertyState { PropertyState_AMBIGUOUS_VALUE, Default, Direct }; }
}
using namespace css;
const OUString ContentType("ContentType");
class TaskManager {
public:
''' + types + r'''
    struct UnqPathData { PropertySet properties; };
    using ContentMap = std::unordered_map<OUString, UnqPathData>;
    PropertySet m_aDefaultProperties;
    ContentMap m_aContent;
    bool fail = false;
    void load(ContentMap::iterator, bool create) {
        assert(!create);
        if (fail) throw 1;
    }
    void insertDefaultProperties(std::unique_lock<std::mutex>&, const OUString&);
};
''' + methods + r'''
using P = TaskManager::MyProperty;
static auto find(const TaskManager::PropertySet& props, const OUString& name) {
#ifdef TRIAL
    return props.find(name);
#else
    return props.find(P(name));
#endif
}
int main() {
    std::mutex lock;
    std::unique_lock guard(lock);
    TaskManager t;
    auto& defaults = t.m_aDefaultProperties;
    defaults.insert(P(false,ContentType,-1,"string","text",beans::Default,1));
    for (int j=0;j<14;++j)
        defaults.insert(P(true,"prop"+std::to_string(j),-1,"declared","",beans::Default,2));
    auto& custom = t.m_aContent["a"].properties;
    for (auto name: {"ContentType","prop9","custom"})
        custom.insert(P(false,name,432123,"other","saved",beans::Direct,76));
    t.fail = true;
    try { t.insertDefaultProperties(guard,"a"); assert(false); }
    catch (int) { assert(custom.size()==3); }
    t.fail = false;
    t.insertDefaultProperties(guard,"a");
    t.insertDefaultProperties(guard,"b");
    auto& local = t.m_aContent["b"].properties;
    assert(defaults.size()==15 && custom.size()==16 && local.size()==15);
    for (auto key: {"ContentType","prop9","custom"}) {
        auto p = find(custom,key);
        assert(p!=custom.end() && p->getHandle()==432123 && !p->IsNative());
        assert(p->getAttributes()==76 && p->getState()==beans::Direct);
        assert(p->getType()=="other" && p->getValue()=="saved");
    }
    assert(find(local,"custom")==local.end());
    auto p = find(local,"prop1");
    assert(p!=local.end() && p->IsNative() && p->getType()=="declared");
    p->setValue("changed");
    p->setState(beans::Direct);
    auto const initial = &local[0];
    for (int i=0;i<1000;++i) {
        t.insertDefaultProperties(guard,"b");
        t.insertDefaultProperties(guard,"a");
        t.insertDefaultProperties(guard,"file"+std::to_string(i));
    }
    assert(find(custom,"prop1")->getValue().empty());
    assert(find(defaults,"prop1")->getState()==beans::Default);
    assert(find(local,"prop1")->getState()==beans::Direct);
    assert(find(local,"prop1")->getValue()=="changed");
    assert(find(custom,"ContentType")->getValue()=="saved");
    assert(local.size()==15 && custom.size()==16);
#ifdef TRIAL
    assert(initial==&local[0]);
    assert(&find(local,"prop1")->getType()==&find(defaults,"prop1")->getType());
    assert(&find(local,"prop1")->getValue()!=&find(defaults,"prop1")->getValue());
#else
    (void)initial;
#endif
    t.m_aContent["renamed"].properties = std::move(local);
    t.m_aContent.erase("b");
    defaults.clear();
    const auto& renamed = t.m_aContent["renamed"].properties;
    assert(find(renamed,"prop1")->getType()=="declared");
    assert(find(renamed,"prop1")->getValue()=="changed");
    assert(find(custom,"custom")->getHandle()==432123);
    auto clone = custom;
    auto change = find(clone,"custom");
    change->setValue("local");
    change->setState(beans::Default);
    assert(find(custom,"custom")->getValue()=="saved");
    assert(find(custom,"custom")->getState()==beans::Direct);
    custom.clear();
    assert(find(clone,"custom")->getAttributes()==76);
    assert(find(clone,"custom")->getValue()=="local");
    std::cout << "file defaults, overrides, retry, updates, copies and moves passed\n";
}
'''
    cpp, probe = tmp/'test.cxx', tmp/'probe'
    cpp.write_text(code)
    flags = ['-DTRIAL'] if candidate else []
    subprocess.run(['clang++','-std=c++20','-DLIBO_INTERNAL_ONLY','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    *flags,'-I'+str(tmp),'-I'+str(include),cpp,'-o',probe],check=True)
    subprocess.run([probe],check=True)


if __name__ == '__main__':
    folder, include = map(Path,sys.argv[1:])
    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        (tmp/'sal').mkdir()
        (tmp/'sal/config.h').write_text('')
        (tmp/'sal/types.h').write_text('#define SAL_CALL\n#define COVERITY_NOEXCEPT_FALSE\nstruct __sal_NoAcquire {};\n')
        uno = tmp/'com/sun/star/uno'
        uno.mkdir(parents=True)
        (uno/'Reference.h').write_text('namespace css::uno { template<class T> class Reference; }\n')
        overlay(folder,tmp/'active')
        test(folder,include,tmp,False)
        test(tmp/'active',include,tmp,True)
