# SPDX-License-Identifier: MPL-2.0
"""Exercise all three generated ODF gates and Calc mapper lifetimes."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('calc-streams251.py')))
src = Path(sys.argv[1])
xml = src/'sc/source/filter/xml'
old = (xml/'xmlimprt.cxx').read_text()
reader = api['reader'](old)
exp = (xml/'xmlexprt.cxx').read_text()
writer = api['writer'](exp)
assert old.count('new XMLTableStylesContext(')==reader.count('new XMLTableStylesContext(')==1
assert reader.count('new XMLPropertySetMapper(')==4
ctor = reader[reader.index('ScXMLImport::ScXMLImport('):reader.index('ScXMLImport::~ScXMLImport()')]
assert 'new XMLPropertySetMapper(' not in ctor and 'new XMLScPropHdlFactory' not in ctor
assert 'new ScMyStylesImportHelper' in ctor
assert writer.count('new XMLPropertySetMapper(')==exp.count('new XMLPropertySetMapper(')
assert writer.index('const SvXMLExportFlags modifiers =') < writer.index('new XMLScPropHdlFactory')
assert writer.count('if (xScPropHdlFactory.is())')==2
for call in ('CollectSharedData(nTableCount, nShapesCount);','pDoc->CreateAllNoteCaptions();',
             'pChangeTrackingExportHelper->CollectAndWriteChanges();',
             'pChangeTrackingExportHelper->CollectAutoStyles();'):
    assert exp.count(call)==writer.count(call)>0,call
wrapper = api['wrapper']((xml/'xmlwrap.cxx').read_text())
assert wrapper.index('rDoc.CreateAllNoteCaptions();') < wrapper.index('if (rDoc.GetDrawLayer())') < wrapper.index('xDPS->getDrawPages()')
assert wrapper.count('xmloff::FixZOrder(')==1
assert writer.index('pSharedData.reset(new ScMySharedData(nTableCount));') < writer.index('if (pDoc && !pDoc->GetDrawLayer()') < writer.index('xDrawPageSupplier->getDrawPage()')
assert writer.count('typeid(model) == typeid(ScModelObj)')==1
assert writer.count('isNativeSheetModel(*GetModel().get())')==2
for change, text in [(api['reader'],reader),(api['writer'],writer),(api['wrapper'],wrapper)]:
    try:
        change(text)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate transformation')
group = reader[reader.index('    if (!xTableStylesPropertySetMapper.is())'):
               reader.index('    SvXMLImportContext* pContext = new XMLTableStylesContext(')]
gate = writer[writer.index('    const SvXMLExportFlags modifiers ='):
              writer.index('    pCellStyles.reset( new ScFormatRangeStyles() );')]
here = Path(__file__).parent
sw = runpy.run_path(str(here/'writer-streams251.py'))['generate'](src)
def unit(stem):
    return sw[Path('sw/source/filter/xml/'+stem+'.cxx')]
assert 'InitItemImport();' not in unit('xmlimp')
assert unit('xmlitemi').index('if (!m_pTableItemMapper)') < unit('xmlitemi').index('InitItemImport();') < unit('xmlitemi').index('m_pTableItemMapper->setMapEntries')
sw_exp = unit('xmlexp')
sw_gate = sw_exp[sw_exp.index('    const SvXMLExportFlags modifiers ='):sw_exp.index('        InitItemExport();')]
sw_resolvers = sw_exp[sw_exp.rindex('    const SvXMLExportFlags modifiers ='):
                      sw_exp.index('    rtl::Reference<SvXMLGraphicHelper> xGraphicStorageHandler;')]
for getter in ('GraphicStorageHandler', 'EmbeddedResolver'):
    assert sw_exp.count('!sideStream && !Get'+getter+'().is()') == 1
assert 'm_pTwipUnitConverter.reset(' in (src/'sw/source/filter/xml/xmliteme.cxx').read_text()
draw = runpy.run_path(str(here/'draw-streams251.py'))
with tempfile.TemporaryDirectory() as dest:
    draw['apply'](src,Path(dest))
    imp,exp = [(Path(dest)/path).read_text() for path in draw['sources']]
assert imp.index('if(!mxDocDrawPages.is())') < imp.index('if (bSideStream)') < imp.index('GetShapeImport()->enableHandleProgressBar()')
draw_gate = exp[exp.index('    const SvXMLExportFlags modifiers ='):exp.index('    if (bWriteStyles)')]
setup = exp[exp.index('void SAL_CALL SdXMLExport::setSourceDocument'):exp.index('// #82003# helper function')]
assert setup.count('if (bWriteStyles)')==4 and setup.count('if (!bSettingsOnly)')==1
assert setup.index('if (bWriteStyles)') < setup.index('new XMLSdPropHdlFactory') < setup.index('if (!bSettingsOnly)')
pages = setup[setup.index('if (!bSettingsOnly)'):setup.index('// add namespaces')]
assert pages.count('if (bWriteStyles)')==2 and pages.count('ImpRecursiveObjectCount(')==5
assert pages.index('maDrawNotesPagesHeaderFooterSettings.insert') < pages.index('if(!mnObjectCount)')
assert 'u"ObjectCount"_ustr, uno::Any(mnObjectCount)' in exp
assert setup.rindex('if (bWriteStyles)') < setup.index('GetShapeExport()->enableLayerExport()')
header = (src/'include/xmloff/xmlexp.hxx').read_text()
flags = header[header.index('enum class SvXMLExportFlags'):header.index('class XMLOFF_DLLPUBLIC SvXMLExport :')]
code = """
#include <cassert>
#include <memory>
#include <o3tl/typed_flags_set.hxx>
"""+flags+"""
int maps = 0, factories = 0, fail = 0;
struct XMLScPropHdlFactory { XMLScPropHdlFactory(){ ++factories; } };
template<typename T> struct Ref {
    std::shared_ptr<T> value;
    bool is() const { return bool(value); }
    void operator=(T* p) { value.reset(p); }
};
enum { aXMLScCellStylesProperties, aXMLScColumnStylesProperties,
       aXMLScRowStylesImportProperties, aXMLScTableStylesImportProperties };
struct XMLPropertySetMapper {
    XMLPropertySetMapper(int id, const Ref<XMLScPropHdlFactory>& f, bool exporting) {
        assert(f.is() && !exporting && id==maps%4);
        if (++maps==fail) throw fail;
    }
};
struct Reader {
    Ref<XMLScPropHdlFactory> xScPropHdlFactory;
    Ref<XMLPropertySetMapper> xCellStylesPropertySetMapper, xColumnStylesPropertySetMapper,
        xRowStylesPropertySetMapper, xTableStylesPropertySetMapper;
    void styles() {
"""+group+"""
    }
};
int builds = 0;
void start(SvXMLExportFlags flags) {
    auto getExportFlags = [flags]{return flags;};
"""+gate+"""
    ++builds;
}
bool writerTable(SvXMLExportFlags nExportFlags) {
"""+sw_gate+"""
        return true;
    return false;
}
bool writerResolvers(SvXMLExportFlags flags) {
    auto getExportFlags = [flags]{return flags;};
"""+sw_resolvers+"""
    return !sideStream;
}
void drawSetup(SvXMLExportFlags flags,bool styles,bool pages) {
    auto getExportFlags = [flags]{return flags;};
"""+draw_gate+"""
    assert(bWriteStyles == styles);
    assert(!bSettingsOnly == pages);
}
int main(){
    Reader reader;
    assert(!maps && !factories);
    reader.styles();
    reader.styles();
    assert(maps==4 && factories==1);
    for (int k=1;k<=4;k++) {
        Reader retry;
        maps=0;
        fail=k;
        try { retry.styles(); assert(false); } catch (int n) { assert(n==k); }
        maps=fail=0;
        retry.styles();
        retry.styles();
        assert(maps==4);
    }
    for(int i=0;i<65536;++i) {
        builds=0;
        if (i & ~o3tl::typed_flags<SvXMLExportFlags>::mask) continue;
        start(static_cast<SvXMLExportFlags>(i));
        int stream=i&~0x8400;
        const bool styles = stream!=1 && stream!=64;
        assert(builds==styles);
        assert(writerTable(static_cast<SvXMLExportFlags>(i))==styles);
        assert(writerResolvers(static_cast<SvXMLExportFlags>(i))==styles);
        drawSetup(static_cast<SvXMLExportFlags>(i),styles,stream!=64);
    }
}
"""
with tempfile.TemporaryDirectory() as folder:
    binary = Path(folder)/'streams'
    # Neither o3tl header consumes platform macros. Isolate the platform
    # config include while using both upstream operator definitions.
    (binary.parent/'sal').mkdir()
    (binary.parent/'sal/config.h').touch()
    subprocess.run(['c++','-I',binary.parent,'-I',src/'include','-x','c++','-std=c++17','-Wall','-Wextra','-Werror','-','-o',binary],
                   input=code,text=True,check=True)
    subprocess.run([binary],check=True)
print('Three ODF stream gates, Calc first and repeat styles, four failure positions and retry passed')

# Run the real style forwarding and late binding code with independent
# counters. Exercise both construction orders and replacing the context.
shared = runpy.run_path(str(here/'xml-storage-demand251.py'))
raw = (src/shared['unit']).read_text()
changed = shared['transform'](raw)
sw_imp = unit('xmlimp')
start = sw_imp[sw_imp.index('void SwXMLImport::startDocument()'):sw_imp.index('void SwXMLImport::endDocument()')]
assert start.index('if( !(getImportFlags() & (SvXMLImportFlags::CONTENT|SvXMLImportFlags::MASTERSTYLES)) )\n        return;') < start.index('GetGraphicStorageHandler()') < start.index('GetEmbeddedResolver()')
assert set(n for n in shared['readers'] if '.Writer.' in n)=={
    'com.sun.star.comp.Writer.XMLOasisMetaImporter','com.sun.star.comp.Writer.XMLOasisSettingsImporter'}
assert 'SetAutoStylesContext' not in reader
assert shared['shape_binding'] in shared['shape_styles']((src/shared['shape']).read_text())
code = r"""
#include <cassert>
#include <string>
#define ENABLE_WASM_STRIP_CHART 0
struct Styles {};
template<class T> struct Ref {
    T* value=nullptr;
    bool is() const {return value!=nullptr;}
    T* get() const {return value;}
    Ref& operator=(T* p){value=p;return *this;}
};
struct State {
    std::u16string implementationName;
""" + shared['sheet_query'] + """
};
struct Helper {
    Styles* styles=nullptr;
    int calls=0;
    Helper()=default;
    template<class T> explicit Helper(T&){}
    void setAutoStyleContext(Styles* s){++calls;styles=s;}
    void SetAutoStylesContext(Styles* s){++calls;styles=s;}
    void SetAutoStyles(Styles* s){++calls;styles=s;}
};
using XMLTableShapeImportHelper=Helper;
namespace xmloff {using OFormLayerXMLImport=Helper;}
struct SvXMLImport {
    bool legacy=false;
    State state;
    State* mpImpl=&state;
    Ref<Styles> mxAutoStyles;
    Ref<Helper> mxShapeImport, mxFormImport;
    Helper text,chart;
    Styles* GetAutoStyles(){return mxAutoStyles.get();}
    const auto& getImplementationName(){return state.implementationName;}
    Helper* GetTextImport(){return &text;}
    Helper* GetChartImport(){return &chart;}
    Helper* GetShapeImport(){
        if(!mxShapeImport.is())
            mxShapeImport=(!legacy && state.isSheetReader251()) ? createShape() : new Helper;
        return mxShapeImport.get();
    }
    Helper* GetFormImport(){
        if(!mxFormImport.is()) mxFormImport=legacy ? new Helper : createForm();
        return mxFormImport.get();
    }
    ~SvXMLImport(){delete mxFormImport.get();delete mxShapeImport.get();}
"""
def fragment(body, marker, offset=0):
    pos=body.index(marker)+offset
    return body[pos:body.index('\n}',pos)]
for key,body in [('prior',raw),('current',changed)]:
    code += '    void '+key+'(Styles* pAutoStyles){\n'+fragment(body,'    mxAutoStyles = pAutoStyles;')+'\n    }\n'
code += '''    Helper* createShape(){
        auto& rImporter=*this;
        auto* result=new XMLTableShapeImportHelper(*this);
        auto SetAutoStylesContext=[&](Styles* value){result->SetAutoStylesContext(value);};
''' + shared['shape_binding'] + '''
        return result;
    }
'''
code += '    Helper* createForm(){'+fragment(changed,'SvXMLImport::CreateFormImport()\n{',len('SvXMLImport::CreateFormImport()\n{'))+'''
    }
};
int main(){
    Styles one,two;
    for(auto name : {''' + ','.join('u"'+n+'"' for n in shared['readers']) + '''}){
        for(int mask=0;mask<4;++mask){
            SvXMLImport item;
            item.state.implementationName=name;
            bool calc=item.state.implementationName.find(u".Calc.")!=std::u16string::npos;
            if(mask&1) item.GetShapeImport();
            if(mask&2) item.GetFormImport();
            item.current(&one);
            assert(item.mxShapeImport.is()==(!calc || bool(mask&1)));
            assert(item.mxFormImport.is()==(!calc || bool(mask&2)));
            assert(item.text.styles==&one && item.chart.styles==&one);
            assert(item.GetShapeImport()->styles==&one && item.GetShapeImport()->calls==1);
            assert(item.GetFormImport()->styles==&one && item.GetFormImport()->calls==1);
            item.current(&two);
            assert(item.GetShapeImport()->styles==&two && item.GetShapeImport()->calls==2);
            assert(item.GetFormImport()->styles==&two && item.GetFormImport()->calls==2);
            item.current(nullptr);
            assert(!item.GetShapeImport()->styles && !item.GetFormImport()->styles);
        }
        SvXMLImport before;
        before.state.implementationName=name;
        before.legacy=true;
        before.prior(&one);
        assert(before.mxShapeImport.is() && before.mxFormImport.is());
        assert(before.GetShapeImport()->calls==1 && before.GetFormImport()->calls==1);
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'styles'
    subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Calc automatic styles, independent shape and form demand, replacement and clearing passed')
