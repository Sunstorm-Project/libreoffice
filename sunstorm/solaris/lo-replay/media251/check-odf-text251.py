# SPDX-License-Identifier: MPL-2.0
"""Exercise generated ODF accesses with counted providers and injected faults."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('odf-text251.py')))
section = api['section']
src = Path(sys.argv[1])
reader, writer = [(src/unit).read_text() for unit in api['sources']]
imp = api['importer'](reader)
exp = api['exporter'](writer)
for invalid in (reader+'\n// m_xFrameImpPrMap\n', reader.replace('TextFramesSupplier','Unknown')):
    try:
        api['importer'](invalid)
    except ValueError:
        continue
    raise AssertionError('unexpected owner accepted')

def ctor(text):
    return section(text, 'XMLTextImportHelper::XMLTextImportHelper(',
                   'XMLTextImportHelper::~XMLTextImportHelper()')


for token in ['new XMLTextPropertySetMapper(', '->getStyleFamilies()', '->getEmbeddedObjects()',
              '->getGraphicObjects()', '->getTextFrames()']:
    if token not in ctor(reader) or token in ctor(imp):
        raise ValueError(token)
if ('m_xFrameImpPrMap' in imp or exp.count('m_xFramePropMapper =')!=1
        or exp.count('enumerateShapes()')!=3 or '->GetShapes()->createEnumeration()' in exp):
    raise ValueError('review ODF ownership')

members = section(imp,'    uno::Reference<frame::XModel> const model251;',
                  '    uno::Reference<container::XIndexReplace> m_xChapterNumbering;')
members += section(imp,'    std::optional<Names251> m_xTextFrames;',
                  '    uno::Reference<lang::XMultiServiceFactory> m_xServiceFactory;')
members += section(imp,'    Names251 findFrame251(', '    void InitOutlineStylesCandidates()')
members += section(imp,'    std::unique_ptr< SvXMLImportPropertyMapper > m_xParaImpPrMap;',
                   '    std::unique_ptr<SvI18NMap>')
styles = section(imp,'XMLTextImportHelper::GetParaStyles() const',
                 'uno::Reference<container::XIndexReplace> const&')
mappers = section(imp,'XMLTextImportHelper::GetParaImportPropertySetMapper() const',
                  '    return m_xImpl->m_xRubyImpPrMap.get();')
getters = ('Names251 const& '+styles+'SvXMLImportPropertyMapper* '+mappers
           +'    return m_xImpl->m_xRubyImpPrMap.get();\n}\n').replace('XMLTextImportHelper::','')
bounds = section(exp,'    class BoundFrameSets\n','\n}\n\n#ifdef DBG_UTIL')
bounds += section(exp,'const BoundFrames* BoundFrameSets::GetTexts()', 'void FieldParamExporter::Export()')

program = r"""
#include <cassert>
#include <memory>
#include <optional>
#include <string_view>
using OUString = std::u16string_view;
constexpr OUString operator""_ustr(const char16_t* s, size_t n) { return {s,n}; }
enum { UNO_QUERY, UNO_SET_THROW };
struct Model {
    int id;
    int calls[5]{}, reads=0, checks=0, enums=0, indexes=0;
    Model* children[5]{};
    bool fail=false;
    Model* request(int i) {
        ++calls[i];
        if(fail) throw 1;
        return children[i];
    }
    Model* getStyleFamilies() {return request(0);}
    Model* getTextFrames() {return request(1);}
    Model* getGraphicObjects() {return request(2);}
    Model* getEmbeddedObjects() {return request(3);}
    Model* getDrawPage() {return request(4);}
    bool hasByName(OUString name) {
        ++checks;
        return name!=u"CellStyles" && (name!=u"obj" || id==3);
    }
    Model* getByName(OUString) {++reads; if(fail) throw 2; return this;}
    Model* createEnumeration() {++enums; return this;}
};
namespace uno {
template<class T> struct Reference {
    Model* p;
    Reference(Model* value=nullptr):p(value){}
    Reference(Reference const& ref,int):p(ref.p){}
    Model* operator->() const {return p;}
    bool is() const {return p!=nullptr;}
    void set(Model* value,int mode=UNO_QUERY) {
        if(!value && mode==UNO_SET_THROW) throw 3;
        p=value;
    }
};
}
using uno::Reference;
using XStyleFamiliesSupplier=Model;
using XTextFramesSupplier=Model;
using XTextGraphicObjectsSupplier=Model;
using XTextEmbeddedObjectsSupplier=Model;
using XDrawPageSupplier=Model;
using XEnumerationAccess=Model;
using XEnumeration=Model;
using XInterface=Model;
namespace frame {using XModel=Model;}
namespace container {using XNameContainer=Model;using XNameAccess=Model;}
enum class TextPropMap {PARA,TEXT,SECTION,RUBY};
namespace rtl {template<class T>using Reference=std::shared_ptr<T>;}
int maps,alive;
struct XMLPropertySetMapper {
    TextPropMap kind;
    explicit XMLPropertySetMapper(TextPropMap k,bool exporting):kind(k){
        assert(!exporting);++maps;++alive;
    }
    ~XMLPropertySetMapper(){--alive;}
};
using XMLTextPropertySetMapper=XMLPropertySetMapper;
struct SvXMLImportPropertyMapper {
    rtl::Reference<XMLPropertySetMapper> data;
    SvXMLImportPropertyMapper(decltype(data) d,int& fail):data(d){if(fail) throw 4;}
    virtual ~SvXMLImportPropertyMapper()=default;
};
struct XMLTextImportPropertyMapper : SvXMLImportPropertyMapper {
    using SvXMLImportPropertyMapper::SvXMLImportPropertyMapper;
};
struct Reader {
    Reader* m_xImpl=this;
    int m_rSvXMLImport=0;
    explicit Reader(Model* m):model251(m){}
""" + members + getters + r"""
};
bool lcl_TextContentsUnfiltered(){return true;}
bool lcl_ShapeFilter(){return false;}
struct BoundFrames {
    using filter_t=bool (*)();
    BoundFrames(Reference<Model> source,filter_t filter) {
        if (!source.is()) return;
        assert(filter==(source->id==4 ? lcl_ShapeFilter : lcl_TextContentsUnfiltered));
        ++source->indexes;
        if (source->fail) throw 5;
    }
};
""" + bounds + r"""
int main() {
    Model model{0}, families{0}, frames{1}, graphics{2}, objects{3}, shapes{4};
    model.children[0]=&families;
    model.children[1]=&frames;
    model.children[2]=&graphics;
    model.children[3]=&objects;
    model.children[4]=&shapes;
    {
        Reader r(&model);
        assert(!maps);
        r.m_rSvXMLImport=1;
        try {r.GetTextImportPropertySetMapper();assert(false);}catch(int n){assert(n==4);}
        assert(!alive);
        r.m_rSvXMLImport=0;
        auto* text=r.GetTextImportPropertySetMapper();
        assert(text==r.GetTextImportPropertySetMapper() && text->data->kind==TextPropMap::TEXT);
        assert(r.GetSectionImportPropertySetMapper()->data->kind==TextPropMap::SECTION);
        assert(r.GetParaImportPropertySetMapper()->data->kind==TextPropMap::PARA);
        auto* ruby=r.GetRubyImportPropertySetMapper();
        assert(ruby->data->kind==TextPropMap::RUBY && !dynamic_cast<XMLTextImportPropertyMapper*>(ruby));
        assert(maps==5 && alive==4);
        for (auto n:model.calls) assert(!n);
        families.fail=true;
        try { r.GetParaStyles();assert(false); } catch(int n){assert(n==2);}
        families.fail=false;
        assert(r.GetParaStyles().is() && r.GetParaStyles().is());
        assert(!r.GetCellStyles().is() && !r.GetCellStyles().is());
        assert(families.checks==3 && families.reads==2 && model.calls[0]==1);
        assert(r.GetTextStyles().is() && r.GetPageStyles().is());
        assert(r.GetFrameStyles().is() && r.GetNumberingStyles().is());
        assert(model.calls[0]==1 && families.reads==6);
        assert(r.findFrame251(u"frame").p==&frames && !model.calls[2] && !model.calls[3]);
        assert(r.findFrame251(u"obj").p==&objects && r.findFrame251(u"obj").p==&objects);
        assert(model.calls[1]==1 && model.calls[2]==1 && model.calls[3]==1);
    }
    assert(!alive);
    Reader absent(nullptr);
    assert(!absent.GetPageStyles().is() && !absent.findFrame251(u"frame").is());
    BoundFrameSets writer{Reference<Model>(&model)};
    assert(!model.calls[4]);
    model.fail=true;
    try {writer.enumerateShapes();assert(false);} catch(int n){assert(n==1);}
    model.fail=false;
    assert(writer.enumerateShapes().is() && writer.enumerateShapes().is());
    assert(shapes.enums==2 && !shapes.indexes && model.calls[4]==2 && model.calls[1]==1);
    shapes.fail=true;
    try {writer.GetShapes();assert(false);}catch(int n){assert(n==5);}
    shapes.fail=false;
    auto index=writer.GetShapes();
    assert(index==writer.GetShapes() && shapes.indexes==2 && model.calls[4]==2);
    assert(writer.GetTexts() && writer.enumerateTexts().is() && frames.indexes==1);
    assert(writer.GetGraphics() && writer.GetEmbeddeds());
    assert(model.calls[1]==2 && model.calls[2]==2 && model.calls[3]==2);
    model.children[1]=nullptr;
    BoundFrameSets missing{Reference<Model>(&model)};
    assert(!missing.enumerateTexts().is() && missing.GetTexts() && model.calls[1]==3);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'odf'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=program,text=True,check=True)
    subprocess.run([exe],check=True)
print('ODF import and export construction, first use, repeat, release and provider errors passed')
