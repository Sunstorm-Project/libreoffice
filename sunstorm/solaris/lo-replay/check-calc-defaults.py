# SPDX-License-Identifier: MPL-2.0
"""Exercise the replayed Calc collection with a small host generator and two styles."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sc = Path(sys.argv[1])/'sc'
p = sc/'inc'

header=(p/'tablestyle.hxx').read_text().split('class SC_DLLPUBLIC ScTableStyles\n')[1].split('\n};')[0]
src=(sc/'source/core/data/tablestyle.cxx').read_text()
impl=src[src.index('ScTableStyles::ScTableStyles('):]
query=impl[impl.index('const ScTableStyle* ScTableStyles::GetTableStyle('):].split('\nnamespace')[0]
json=impl[impl.index('void ScTableStyles::generateJSON('):].split('    auto aStylesArray')[0]
assert json.endswith('    EnsureDefaults();\n')
impl=impl.split('\nnamespace')[0]
data=r"""
#include <cassert>
#include <utility>
#include <memory>
#include <stdexcept>
#include <string>
#include <unordered_map>
#define SAL_DLLPRIVATE
using OUString=std::string;
constexpr int SID_TABLE_STYLES=1;
struct SfxBindings { int changes=0; void Invalidate(int id) { assert(id==1); ++changes; } };
namespace model { struct ColorSet { int color; }; }
namespace tools { struct JsonWriter {}; }
struct ScTableStyle {
    OUString name;
    bool builtin;
    int color;
    const OUString& GetName() const { return name; }
    bool IsOOXMLDefault() const { return builtin; }
};
struct ScDocument;
struct ScTableStyleGenerator {
 static void generateDefaultStyles(ScDocument&, const model::ColorSet&);
};
class ScTableStyles
"""+header+'\n};\n'+impl+query+json+'(void)rWriter;\n}\n'+r"""
struct ScDocument {
    SfxBindings bindings;
    ScTableStyles styles{&bindings};
    int calls=0;
    bool fail=false;
};
static auto style(const OUString& name, int color, bool builtin=false) {
    return std::make_unique<ScTableStyle>(ScTableStyle{name,builtin,color});
}
void ScTableStyleGenerator::generateDefaultStyles(ScDocument& doc,const model::ColorSet& colors) {
    ++doc.calls;
    doc.styles.ClearOOXMLDefaultStyles();
    doc.styles.AddTableStyle(style("Light1",colors.color,true));
    if(doc.fail)throw std::runtime_error("generation failure");
    doc.styles.AddTableStyle(style("Dark1",colors.color,true));
}
int main(){
    model::ColorSet original{42};
    ScDocument a,b,c,d,e,f;
    for(auto doc: {&a,&b,&c,&d,&e,&f}) {
        assert(!doc->styles.HasTableStyle());
        doc->styles.DeferDefaults(*doc,original);
        assert(doc->bindings.changes==1);
        for(int i=0;i<1000;++i)assert(doc->styles.HasTableStyle());
        assert(!doc->calls);
    }
    original.color=17;
    auto& view=std::as_const(a.styles);
    auto entry=view.GetTableStyle("Light1");
    assert(entry && entry->color==42 && !view.GetTableStyle("unknown"));
    assert(view.GetTableStyle("Light1")==entry && a.calls==1);
    b.styles.AddTableStyle(style("Light1",99));
    b.styles.AddTableStyle(style("custom",7));
    assert(b.styles.GetTableStyle("Light1")->color==42 && b.calls==1);
    ScTableStyleGenerator::generateDefaultStyles(b,original);
    assert(b.styles.GetTableStyle("Dark1")->color==17 && b.calls==2);
    assert(b.styles.GetTableStyle("custom")->color==7);
    c.styles.ClearOOXMLDefaultStyles();
    assert(!c.styles.HasTableStyle() && !c.styles.GetTableStyle("Light1") && !c.calls);
    ScTableStyleGenerator::generateDefaultStyles(d,original);
    assert(d.styles.GetTableStyle("Light1")->color==17 && d.calls==1);
    e.fail=true;
    try {e.styles.GetTableStyle("Dark1");assert(false);}catch(const std::runtime_error&){}
    assert(e.calls==1 && e.styles.HasTableStyle());
    e.fail=false;
    assert(e.styles.GetTableStyle("Dark1")->color==42 && e.calls==2);
    tools::JsonWriter writer;
    f.styles.generateJSON(writer);
    f.styles.generateJSON(writer);
    assert(f.calls==1);
}
"""

with TemporaryDirectory() as tmp:
    path = Path(tmp)/'test.cxx'
    path.write_text(data)
    program = path.with_suffix('')
    subprocess.run(['clang++', '-std=c++20', '-O1', '-g', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', path, '-o', program], check=True)
    subprocess.run([program], check=True)
print('Calc table style collection passed deferred use, replacement, clear and retry checks')
