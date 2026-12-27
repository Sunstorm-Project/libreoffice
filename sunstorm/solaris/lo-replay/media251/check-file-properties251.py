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
    start = body.rindex('\n',0,body.index('TaskManager::insertDefaultProperties( std::unique_lock'))+1
    return types, ctor+methods+body[start:body.index('\n}',start)+2]


def test(src, include, tmp, candidate):
    types, methods = extract(src)
    body = (src/'filtask.cxx').read_text()
    header = (src/'filtask.hxx').read_text()
    start = header.index('            PropertySet properties;')
    fields = header[start:header.index('            std::vector< Notifier* > notifier;',start)]
    if candidate:
        for signature in ('void TaskManager::UnqPathData::compact251(',
                          'void TaskManager::UnqPathData::restore251(', 'static const uno::Any& fileValue251(', 'static void fillRow251('):
            start = body.index(signature)
            methods += '\n' + body[start:body.index('\n}',start)+2]
        row = '    fillRow251(it->second, properties, seq, creatable251_);'
        start = body.index('    using Creation = UnqPathData::Creation;')
        move = body[body.index('                if (aOldName == aNewName)'):body.index('                if (itnew != m_aContent.end())')]
        clear = body[body.index('            it->second.properties.clear();'):body.index('\n        }',body.index('            it->second.properties.clear();'))]
        if body.count('fillRow251(it->second, properties, seq, creatable251_);') != 2 or body.count('aAny = fileValue251(it->second, *it1, creatable251_);') != 1:
            raise ValueError('review property value consumers')
    else:
        start = body.index('        std::transform(properties.begin(), properties.end(), seq.getArray(),')
        row = '    auto& propset = it->second.properties;\n' + body[start:body.index('            });',start)+len('            });')]
        start = body.index('    it1 = properties.find( ', body.index('it1->setValue( uno::Any( aDateTime ) );'))
        move = clear = ''
    info = body[start:body.index('\n}',start)]
    code = r'''
#include "o3tl/sorted_vector.hxx"
#include "rtl/ref.hxx"
using oslInterlockedCount = int;
#define osl_atomic_increment(p) __sync_add_and_fetch((p),1)
#define osl_atomic_decrement(p) __sync_sub_and_fetch((p),1)
#include <memory>
#include <vector>
#include <string>
#include <mutex>
#include <unordered_map>
#include <iostream>
using OUString = std::string;
using sal_Int32 = int;
using sal_Int16 = short;
namespace css {
namespace ucb { using ContentInfo = int; }
namespace uno {
using Type = std::string;
struct Any: std::string {
    using std::string::string;
    Any(const std::string& v):std::string(v){}
    bool hasValue() const {return !empty();}
};
template<class T> struct Sequence: std::vector<T> {
    using std::vector<T>::vector;
    T* getArray() { return this->data(); }
    bool hasElements() const { return !this->empty(); }
    const T* getConstArray() const {return this->data();}
    operator Any() const { return this->empty() ? "empty" : "both"; }
};
}
namespace beans { struct Property { OUString Name; }; }
namespace beans { enum PropertyState { PropertyState_AMBIGUOUS_VALUE, Default, Direct }; }
}
using namespace css;
const OUString ContentType("ContentType");
const OUString CreatableContentsInfo("prop8");
class TaskManager {
public:
''' + types + r'''
    using Notifier = int;
    struct UnqPathData {
''' + fields + r'''
        std::vector<Notifier*> notifier;
        struct View {bool live=false; bool is() const {return live;}} xS,xC,xA;
    };
    static inline int calls = 0;
    static inline bool descriptorFail = false;
    uno::Sequence<ucb::ContentInfo> creatable251_;
    static uno::Sequence<ucb::ContentInfo> queryCreatableContentsInfo() {
        ++calls;
        if (descriptorFail) throw 1;
        return {1,2};
    }
    using ContentMap = std::unordered_map<OUString, UnqPathData>;
    PropertySet m_aDefaultProperties;
    ContentMap m_aContent;
    bool fail = false;
    void load(ContentMap::iterator it, bool create) {
#ifdef TRIAL
        it->second.restore251(m_aDefaultProperties);
#else
        (void)it;
#endif
        assert(!create);
        if (fail) throw 1;
    }
    uno::Sequence<uno::Any> readRow(ContentMap::iterator, const uno::Sequence<beans::Property>&);
    void commit(ContentMap::iterator, bool, bool);
#ifdef TRIAL
    ContentMap::iterator
#else
    void
#endif
    insertDefaultProperties(std::unique_lock<std::mutex>&, const OUString&);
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
uno::Sequence<uno::Any> TaskManager::readRow(ContentMap::iterator it, const uno::Sequence<beans::Property>& properties) {
    uno::Sequence<uno::Any> seq(properties.size());
''' + row + r'''
    return seq;
}
void TaskManager::commit(ContentMap::iterator it, bool isDirectory, bool valid) {
    const int osl_FileStatus_Mask_Type = 1;
    struct Status { bool valid; bool isValid(int) const { return valid; } } aFileStatus{valid};
#ifndef TRIAL
    auto& properties = it->second.properties;
    auto it1 = properties.end();
#endif
''' + info + r'''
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
    assert(t.readRow(t.m_aContent.find("a"),{}).empty());
    auto row = t.readRow(t.m_aContent.find("a"),{{"prop9"},{"unknown"},{"custom"},{"prop9"}});
    assert(row.size()==4 && row[0]=="saved" && row[1].empty() && row[2]=="saved" && row[3]=="saved");
    row[0]="other";
    assert(find(custom,"prop9")->getValue()=="saved");
    auto file = t.m_aContent.find("b"), folder = t.m_aContent.find("a");
    auto describe = [&](auto it) {
        auto values=t.readRow(it,{{"prop8"},{"unknown"},{"prop8"}});
        assert(values.size()==3 && values[0]==values[2] && values[1].empty());
        return values[0];
    };
    t.commit(file,false,true);
    assert(t.calls==0 && describe(file)=="empty");
    for (int i=0;i<1000;++i) {
        t.commit(folder,true,true);
        t.commit(file,false,false);
        assert(t.readRow(folder,{{"prop9"}})[0]=="saved");
        assert(t.readRow(file,{{"prop1"}})[0]=="changed");
    }
    std::cout << "descriptor builds before first directory request " << t.calls << "\n";
#ifdef TRIAL
    assert(t.calls==0);
    t.commit(file,false,true);
    assert(describe(file)=="empty" && t.calls==0);
#else
    assert(t.calls==2000);
#endif
    t.descriptorFail=true;
    try {
        t.commit(folder,true,true);
        (void)describe(folder);
        assert(false);
    } catch (int) {}
    t.descriptorFail=false;
#ifdef TRIAL
    assert(t.calls==1 && describe(folder)=="both" && t.calls==2);
#else
    t.commit(folder,true,true);
    assert(describe(folder)=="both");
#endif
    for (int i=0;i<1000;++i) {
        t.commit(file,false,false);
        t.commit(folder,true,true);
        assert(describe(file)=="both" && describe(folder)=="both");
        t.commit(file,false,true);
        assert(describe(file)=="empty");
    }
#ifdef TRIAL
    assert(t.calls==2);
    {
        auto& m_aContent=t.m_aContent;
        auto& m_aDefaultProperties=defaults;
        for(int j=0;j<1000;++j) {
            auto& data=m_aContent.at("file"+std::to_string(j));
            for(int k=0;k<6;++k)
                find(data.properties,"prop"+std::to_string(k))->setValue(std::to_string(j+k));
            data.compact251(defaults);
            assert(data.properties.empty() && data.saved251.size()==7);
        }
        for(int j=999;j>=0;--j) {
            auto it=t.insertDefaultProperties(guard,"file"+std::to_string(j));
            for(int k=0;k<6;++k)
                assert(find(it->second.properties,"prop"+std::to_string(k))->getValue()==std::to_string(j+k));
        }
        auto& snapshot=t.insertDefaultProperties(guard,"snapshot")->second;
        auto pack=[&]{snapshot.compact251(defaults);};
        for(unsigned bits=0;bits<256;++bits) {
            for(unsigned j=0;j<8;++j)
                snapshot.properties[j].setValue(bits&(1u<<j)?"present":"");
            t.commit(m_aContent.find("snapshot"),true,true);
            pack();
            assert(snapshot.properties.empty() && snapshot.savedMask251);
            assert(snapshot.saved251.size()==1+__builtin_popcount(bits&254));
            t.insertDefaultProperties(guard,"snapshot");
            assert(snapshot.properties.size()==15 && snapshot.saved251.empty());
            for(unsigned j=0;j<8;++j)
                assert(snapshot.properties[j].getValue()==(bits&(1u<<j)?"present":""));
            assert(describe(m_aContent.find("snapshot"))=="both");
        }
        snapshot.notifier.push_back(nullptr);
        pack();
        assert(!snapshot.savedMask251);
        snapshot.notifier.clear();
        for(auto view:{&snapshot.xA,&snapshot.xC,&snapshot.xS}) {
            view->live=true;
            pack();
            assert(!snapshot.savedMask251);
            view->live=false;
        }
        m_aContent.at("b").compact251(defaults);
        assert(!local.empty());
        m_aContent.at("a").compact251(defaults);
        assert(!custom.empty());
        using Notifier = TaskManager::Notifier;
        using UnqPathData = TaskManager::UnqPathData;
        t.insertDefaultProperties(guard,"source");
        t.commit(m_aContent.find("source"),true,true);
        m_aContent.at("source").compact251(defaults);
        m_aContent.max_load_factor(0.125f);
        auto buckets=m_aContent.bucket_count();
        const OUString aOldName="source", aNewName="dest";
        for (int j=0;j<1;++j) {
            auto itold=m_aContent.find(aOldName);
''' + move + r'''
        }
        assert(m_aContent.bucket_count()!=buckets && m_aContent.find(aOldName)==m_aContent.end());
        auto it=m_aContent.find(aNewName);
        assert(describe(it)=="both");
        t.commit(it,false,true);
        it->second.compact251(defaults);
''' + clear + r'''
        t.insertDefaultProperties(guard,aNewName);
        assert(describe(m_aContent.find(aNewName)).empty());
    }
#else
    assert(t.calls==4002);
#endif
    for (int mask=0; mask<256; ++mask) {
        auto& subset = t.m_aContent["subset"].properties;
        subset.clear();
        for (int j=0;j<8;++j)
            if (mask & (1<<j))
                subset.insert(P(false,"prop"+std::to_string(j),42,"other","saved",beans::Direct,1));
        for (auto key : {"A","prop15","zz"})
            subset.insert(P(false,key,99,"other","extra",beans::Direct,1));
        for (int repeat=0;repeat<2;++repeat) {
            t.insertDefaultProperties(guard,"subset");
            assert(subset.size()==18);
            for (int j=0;j<14;++j) {
                auto value=find(subset,"prop"+std::to_string(j));
                assert(value!=subset.end() && value->getHandle()==((mask & (1<<j))?42:-1));
            }
        }
    }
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
