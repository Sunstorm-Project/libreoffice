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
