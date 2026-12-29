# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated lookups and first-use paths with native Cairo."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

src = Path(sys.argv[1])
ops = runpy.run_path(str(Path(__file__).with_name('desktop-drawing251.py')))
old = {Path(p).stem:(src/p).read_text() for p in ops['drawing']}
new = {Path(p).stem:f(old[Path(p).stem]) for p,f in ops['drawing'].items()}


def section(s, first, last):
    a=s.index(first)
    return s[a:s.index(last,a)]


code = r"""
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdlib>
#include <cairo.h>
#include <iterator>
#include <memory>
#include <string>
#include <vector>
using namespace std::string_literals;
using OUString = std::u16string;
using OString = std::string;
using sal_uInt32 = unsigned;
using sal_UCS4 = unsigned;
namespace o3tl {
template<typename E, typename T> struct enumarray : std::array<T, unsigned(E::LAST)+1> {
    T& operator[](E id) { return this->at(unsigned(id)); }
    const T& operator[](E id) const { return this->at(unsigned(id)); }
};
}
struct EnumContext {
"""
header = (src/'include/vcl/EnumContext.hxx').read_text()
checks = []
for kind,miss in [('Application','NONE'),('Context','Unknown')]:
    code += section(header,'enum class '+kind,'};')+'};\n'
    code += f'static {kind} Get{kind}Enum(const OUString&); static const OUString& Get{kind}Name({kind});\n'
    for name,id in re.findall(r'AddEntry\(u"([^"]+)"_ustr, (?:EnumContext::)?'+kind+r'::(\w+)\);',old['EnumContext']):
        checks.append(f'assert(E::Get{kind}Enum(u"{name}")==E::{kind}::{id});')
        checks.append(f'assert(E::Get{kind}Name(E::{kind}::{id})==u"{name}");')
    for bad in ('','!','TextObjectX','zzzz'):
        checks.append(f'assert(E::Get{kind}Enum(u"{bad}")==E::{kind}::{miss});')
code += '}; using E=EnumContext;\n'
code += section(new['EnumContext'],'static const auto& namesApplication251','} // end').replace('_ustr','s')
items = re.findall(r'\{ PointerStyle::(\w+), "([^"]+)"',old['ITiledRenderable'])
code += 'enum class PointerStyle { Null,'+','.join(k for k,v in items)+' };\n'
code += section(new['ITiledRenderable'],'OString pointerName251','ITiledRenderable::~').replace('_ostr','s')
for k,v in items:
    checks.append(f'assert(pointerName251(PointerStyle::{k})=="{v}");')
assert len(checks)==143
code += """
struct ImplFontCharMap;
using ImplFontCharMapRef = std::shared_ptr<ImplFontCharMap>;
struct ImplFontCharMap {
    std::vector<unsigned> maRangeCodes;
    int mnCharCount;
    explicit ImplFontCharMap(std::vector<unsigned>);
    ~ImplFontCharMap();
    static const ImplFontCharMapRef& getDefaultMap(bool);
    bool isDefaultMap() const;
};
"""
code += section(new['fontcharmap'],'constexpr sal_uInt32','FontCharMap::FontCharMap(')
code += """
namespace basegfx { using B2DPolygon = int; using B2DPolyPolygon = std::vector<int>; }
static int created;
static cairo_t* make(cairo_surface_t* s) { ++created; return cairo_create(s); }
#define cairo_create make
void addB2DPolygonToPathGeometry(cairo_t* c, int n) {
    cairo_move_to(c,n,1);
    cairo_line_to(c,n,2);
}
"""
code += section(new['cairopixelprocessor2d'],'struct CairoContextHolder','    sal_Int64 getEstimatedSize')+'};\n'
code += section(new['cairopixelprocessor2d'],'static bool disableDownScale251','constexpr unsigned long nMinimal')
code += '\nusing sal_Int32=int;\nstatic int properties;\n'
props = re.findall(r'{ (UPN_\w+),\s+(UPH_\w+) }',old['iprcache'])
assert len(props)==6
for i,(name,handle) in enumerate(props,1):
    code += f'#define {name} (++properties, u"{name}"s)\n#define {handle} {i}\n'
code += section(new['iprcache'],'#define NUM_FLUSH_PROPS','static void lcl_Add')
code += section(new['iprcache'],'static bool lcl_IsFlushProperty','void FlushListener::SetDicList')
code += """
int main(int argc, char**) {
    assert(properties==0);
    assert(disableDownScale251()==(argc==2));
    if (argc==2) unsetenv("SAL_DISABLE_CAIRO_DOWNSCALE");
    else setenv("SAL_DISABLE_CAIRO_DOWNSCALE","1",1);
    assert(disableDownScale251()==(argc==2));
    assert(properties==0);
    for(int n=0;n<=6;++n) assert(lcl_IsFlushProperty(n));
    assert(!lcl_IsFlushProperty(7) && properties==6);
    assert(flushProperties251()[6].aPropName.empty() && flushProperties251()[7].aPropName.empty());
    assert(created==0);
    for (int i=0;i<2;++i) {
""" + '\n'.join(checks) + """
        assert(E::GetApplicationName(E::Application::WriterVariants).empty());
        assert(E::GetApplicationName(E::Application::DrawImpress).empty());
        assert(E::GetContextName(E::Context::Unknown).empty());
        assert(pointerName251(PointerStyle::Null)=="default");
    }
    auto& a=ImplFontCharMap::getDefaultMap(false);
    auto& b=ImplFontCharMap::getDefaultMap(true);
    assert(a!=b && a->isDefaultMap() && b->isDefaultMap());
    assert(a->maRangeCodes[1]==0xd800 && b->maRangeCodes[1]==0x100);
    assert(a==ImplFontCharMap::getDefaultMap(false) && b==ImplFontCharMap::getDefaultMap(true));
    assert(!ImplFontCharMap({32,0xd800}).isDefaultMap());
    assert(created==0);
    CairoPathHelper single(7);
    assert(created==1);
    CairoPathHelper multi(basegfx::B2DPolyPolygon{3,4});
    CairoPathHelper empty(basegfx::B2DPolyPolygon{});
    assert(created==1 && empty.getCairoPath()->num_data==0);
    assert(single.getCairoPath()->num_data==4 && single.getCairoPath()->data[1].point.x==7);
    assert(multi.getCairoPath()->num_data==8 && multi.getCairoPath()->data[5].point.x==4);
}
"""
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'check'
    flags = subprocess.check_output(['pkg-config','--cflags','--libs','cairo'],text=True).split()
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-o',exe,'-x','c++','-',*flags],input=code,text=True,check=True)
    subprocess.run(['env','-u','SAL_DISABLE_CAIRO_DOWNSCALE',exe],check=True)
    subprocess.run(['env','SAL_DISABLE_CAIRO_DOWNSCALE=',exe,'disabled'],check=True)
print('Checked 55 context names, 25 cursors, default font ranges, spell properties, scaling and reusable Cairo paths')
