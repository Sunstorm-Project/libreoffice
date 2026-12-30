# SPDX-License-Identifier: MPL-2.0
"""Exercise generated cache visitors and number binding without a guest or SDK."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'odf-services.py'))
src = Path(sys.argv[1])
files = ops['generate'](src)
unit = ops['export_unit']
old = (src/unit).read_text()
exporter = files[Path(unit)]
features = runpy.run_path(str(here/'media251/feature-constructors251.py'))
trial = features['specialize'](unit, old)
assert features['transform'](exporter, features['tables'][unit]) == trial
assert old.count('new SvXMLNumFmtExport(') == 4
assert trial.count('mpImpl->bindNumbers(') == 4
assert trial.count('mpImpl->requireNumbers();') == 5
assert trial.count('mpNumExport->SetWasUsed(') == trial.count('mpNumExport->GetWasUsed(') == 1
uri = trial[trial.index('OUString SvXMLExport::GetRelativeReference'):]
assert trial.count('uri::UriReferenceFactory::create(') == 1
assert uri.index("sValue[0] != '#'") < uri.index('uri::UriReferenceFactory::create(') < uri.index('try\n')
assert uri.index('try\n') < uri.index('mxUriReferenceFactory->parse(')
code = """
#include <cassert>
#include <memory>
#include <optional>
#include <vector>
struct Table { int id = 0; bool is() const { return id != 0; } };
"""
calls = []
for module, (name, model, stem, component, prefix) in ops['editors'].items():
    path = Path(module)/'source/filter/xml'/(stem+'.cxx')
    assert '::svx::DropUnusedNamedItems(' in (src/path).read_text()
    body = files[path]
    assert '::svx::DropUnusedNamedItems(' not in body
    assert body.count('->visitCachedDrawingTables(') == body.count('xCancel->cancel();') == 1
    if module == 'sw':
        assert 'pModel->peekPropertyHelper()' in body
    header = files[Path(module)/'inc'/name]
    start = header.index('    template<class Visitor> void visitCachedDrawingTables')
    visitor = header[start:header.index('\n    }', start)+6]
    fields = ('GradientTable HatchTable BitmapTable TransGradientTable MarkerTable DashTable'
              if module != 'sc' else 'GradTab HatchTab BitmapTab TrGradTab MarkerTab DashTab')
    code += 'struct '+model+' {\n'
    for field in fields.split():
        code += '    Table '+prefix+field+';\n'
    code += visitor + '\n};\n'
    calls.append('    check<'+model+'>();')
code += """
template<class T> void check() {
    for (int mask = 0; mask < 64; ++mask) {
        T cache{{mask&1}, {mask&2}, {mask&4}, {mask&8}, {mask&16}, {mask&32}};
        std::vector<int> seen;
        cache.visitCachedDrawingTables([&](const auto& table) { seen.push_back(table.id); });
        std::vector<int> expected;
        for (int bit = 1; bit < 64; bit *= 2)
            if (mask & bit) expected.push_back(bit);
        assert(seen == expected);
    }
}
namespace css {
namespace util { struct XNumberFormatsSupplier {}; }
namespace uno { template<class T> struct Reference { int id; }; }
}
struct SvXMLExport {};
enum SvXMLExportFlags { META=1, SETTINGS=2, AUTOSTYLES=4, STYLES=8 };
using Supplier = css::uno::Reference<css::util::XNumberFormatsSupplier>;
int created = 0;
struct SvXMLNumFmtExport {
    int id;
    SvXMLNumFmtExport(SvXMLExport&, const Supplier& s): id(s.id) {
        if (id < 0) throw id;
        ++created;
    }
};
struct Impl {
"""
code += exporter[exporter.index('    struct PendingNumbers'):exporter.index('    ::comphelper::UnoInterfaceToUniqueIdentifierMapper')]
code += """
};
int main() {
""" + '\n'.join(calls) + """
    SvXMLExport owner;
    std::unique_ptr<SvXMLNumFmtExport> slot;
    Impl impl;
    impl.requireNumbers();
    impl.bindNumbers(owner,slot,{1},META);
    impl.bindNumbers(owner,slot,{2},SETTINGS);
    assert(!slot && !created);
    impl.requireNumbers();
    impl.requireNumbers();
    assert(slot && slot->id==2 && created==1);
    impl.bindNumbers(owner,slot,{3},STYLES);
    assert(slot && slot->id==3 && created==2);
    impl.bindNumbers(owner,slot,{4},AUTOSTYLES);
    assert(slot && slot->id==4 && created==3);
    impl.bindNumbers(owner,slot,{5},META);
    slot.reset(new SvXMLNumFmtExport(owner,{6}));
    impl.requireNumbers();
    assert(slot->id==6 && created==4);
    impl.bindNumbers(owner,slot,{-1},SETTINGS);
    for (int i=0;i<2;++i) {
        try { impl.requireNumbers(); assert(false); }
        catch (int id) { assert(id==-1 && !slot && created==4); }
    }
}
"""
with tempfile.TemporaryDirectory() as temp:
    binary = Path(temp)/'services'
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',binary],
                   input=code,text=True,check=True)
    subprocess.run([binary],check=True)
print('ODF host checks passed for 192 cache combinations, numeric binding and URI factory placement')

assert trial.count('mpImpl->graphicHandler(') == 3
assert trial.count('mpImpl->objectResolver(') == 2
assert trial.count('mxGraphicStorageHandler->') == trial.count('mxEmbeddedResolver->') == 0
assert trial.index('resolvers(mpImpl->stream)') < trial.index('mxHandler->startDocument();')
assert trial.index('mxHandler->endDocument();') < trial.index('resolvers.close();')
scope = trial[trial.index('    struct StreamResolvers'):trial.index('    // Non-style streams')]
fixture_base = """
#include <utility>
#include <string>
#include <cassert>
#include <memory>
#define SAL_WARN(a,b) ++warnings
const char16_t* operator""_ustr(const char16_t* s, std::size_t) { return s; }
int warnings, created[2], disposed[2];
bool failClose, missing;
struct Provider {
    int id;
    explicit Provider(int i): id(i) { ++created[id]; }
    void dispose() { ++disposed[id]; if (failClose) throw id; }
    std::shared_ptr<Provider> createInstance(const char16_t*) {
        return missing ? nullptr : std::make_shared<Provider>(1);
    }
};
namespace uno {
enum Query { UNO_QUERY_THROW };
struct RuntimeException { explicit RuntimeException(const char16_t*) {} };
template<class T> struct Reference {
    std::shared_ptr<T> p;
    Reference() = default;
    Reference(std::shared_ptr<T> obj): p(obj) {}
    Reference(const Reference& r, Query q) { set(r.p,q); }
    void set(std::shared_ptr<T> obj, Query) { if (!obj) throw 7; p=obj; }
    bool is() const { return bool(p); }
    void clear() { p.reset(); }
    T* operator->() const { return p.get(); }
};
}
namespace lang { using XComponent=Provider; using XMultiServiceFactory=Provider; }
namespace document { using XGraphicStorageHandler=Provider; using XEmbeddedObjectResolver=Provider; }
namespace frame { using XModel=Provider; }
enum class SvXMLGraphicHelperMode { Write, Read };
struct SvXMLGraphicHelper {
    static auto Create(void*, SvXMLGraphicHelperMode) { return std::make_shared<Provider>(0); }
};
struct Impl {
"""
fixture = fixture_base + scope + """
};
int main() {
    Impl impl;
    using Scope = Impl::StreamResolvers;
    uno::Reference<Provider> none, supplied(std::make_shared<Provider>(0));
    created[0]=0;
    assert(!impl.graphicHandler(none).is() && !impl.objectResolver(none,none).is());
    for (int i=0;i<2;++i) {
        Scope stream(impl.stream);
        assert(impl.graphicHandler(supplied).p==supplied.p);
        assert(impl.objectResolver(supplied,none).p==supplied.p);
        stream.close();
    }
    assert(!impl.stream && !created[0] && !created[1] && !disposed[0]);
    for (int i=1;i<=2;++i) {
        Scope stream(impl.stream);
        missing=true;
        try { impl.objectResolver(none,supplied); assert(false); } catch (int n) { assert(n==7); }
        missing=false;
        for (int j=0;j<3;++j) {
            assert(impl.objectResolver(none,supplied).is());
            assert(impl.graphicHandler(none).is());
        }
        { Scope nested(impl.stream); assert(impl.stream==&nested); }
        assert(impl.stream==&stream && created[0]==i && created[1]==i);
        stream.close();
        assert(!impl.stream && disposed[0]==i && disposed[1]==i);
    }
    failClose=true;
    for(int n: {0,9}) {
        try {
            Scope stream(impl.stream);
            impl.graphicHandler(none);
            impl.objectResolver(none,supplied);
            if (n) throw n;
            stream.close();
            assert(false);
        } catch (int error) { assert(error==n); }
    }
    assert(!impl.stream && warnings==3 && disposed[0]==4 && disposed[1]==4);
}
"""
with tempfile.TemporaryDirectory() as temp:
    binary = Path(temp)/'resolvers'
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',binary],
                   input=fixture,text=True,check=True)
    subprocess.run([binary],check=True)
print('ODF export resolver ownership, first use, overrides, retries and failure cleanup passed')

# Exercise the same provider model against the concrete editor reader
# selection, independent first uses, failed queries and disposal on abort.
imports = runpy.run_path(str(here/'media251/xml-storage-demand251.py'))
reader = imports['transform']((src/imports['unit']).read_text())
assert reader.count('mpImpl->graphicsFor251(')==reader.count('mpImpl->objectsFor251(')==3
assert reader.count('mpImpl->closeImport251();')==2
assert reader.index('if( IsPackageURL( rURL ) )',reader.index('SvXMLImport::ResolveEmbeddedObjectURL(')) < reader.index('mpImpl->objectsFor251(')
for name in imports['readers']:
    path = ('xmloff/source/draw/sdxmlimp.cxx' if name.startswith('XMLDraw') else
            'sw/source/filter/xml/xmlimp.cxx' if '.Writer.' in name else 'sc/source/filter/xml/xmlimprt.cxx')
    assert 'u"'+name+'"_ustr' in (src/path).read_text()
fixture = fixture_base + imports['resolver_state'] + '''
    std::u16string implementationName;
    void start() {
        auto* mpImpl = this;
''' + imports['begin_import'] + '''
    }
};
int main() {
    Impl impl;
    uno::Reference<Provider> none, supplied(std::make_shared<Provider>(0));
    created[0]=0;
    impl.implementationName=u"custom";
    impl.start();
    assert(!impl.importing251);
    for(auto name : {''' + ','.join('u"'+name+'"' for name in imports['readers']) + '''}) {
        impl.implementationName=name;
        impl.start();
        assert(impl.importing251);
        assert(impl.graphicsFor251(supplied).p==supplied.p);
        assert(impl.objectsFor251(supplied,none).p==supplied.p);
        impl.closeImport251();
        assert(!impl.importing251 && !created[0] && !created[1] && !disposed[0]);
    }
    for(int i=1;i<=2;++i) {
        impl.start();
        missing=true;
        try { impl.objectsFor251(none,supplied); assert(false); } catch(int n){ assert(n==7); }
        missing=false;
        for(int j=0;j<3;++j) assert(impl.objectsFor251(none,supplied).is());
        assert(created[1]==i && created[0]==i-1);
        for(int j=0;j<3;++j) assert(impl.graphicsFor251(none).is());
        assert(created[0]==i);
        failClose=i==2;
        try { impl.closeImport251(); assert(!failClose); } catch(int n){ assert(failClose && n==0); }
        impl.closeImport251();
        assert(!impl.importing251 && disposed[0]==i && disposed[1]==i);
        assert(!impl.graphicsFor251(none).is() && !impl.objectsFor251(none,none).is());
    }
    assert(warnings==1);
}
'''
with tempfile.TemporaryDirectory() as temp:
    binary = Path(temp)/'reader'
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',binary],
                   input=fixture,text=True,check=True)
    subprocess.run([binary],check=True)
print('Draw, Calc and Writer side stream import resolver selection, overrides, first use, retry and cleanup passed')
