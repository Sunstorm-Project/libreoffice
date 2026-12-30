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
