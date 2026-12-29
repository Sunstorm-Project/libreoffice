# SPDX-License-Identifier: MPL-2.0
"""Exercise generated interim controls, resource selection and errors without X."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'interim-forms251.py'))
root = Path(sys.argv[1]).resolve()
model = (here/'owned251.hxx').read_text()
helpers = model[model.index('static bool sameInterim251'):model.index('#include "owned-adapters251.inc"')]
code = r'''
#include <algorithm>
#include <cassert>
#include <cstring>
#include <deque>
#include <fstream>
#include <memory>
#include <string>
using sal_uInt64=unsigned long long;
struct OUString: std::u16string {
    using std::u16string::u16string;
    OUString(std::u16string s):std::u16string(s){}
    OUString copy(int start,int n) const {return substr(start,n);}
    int lastIndexOf(char c) const {return rfind(c);}
};
static OUString operator""_ustr(const char16_t* p,size_t n){return OUString(p,n);}
static OUString operator+(const OUString& a,const char*){return a+u"/";}
constexpr int osl_File_OpenFlag_Read=1;
static int opens;
static bool shortRead,hook=true;
namespace osl {
struct File {
    enum { E_None=0 };
    std::ifstream in;
    File(const OUString& s):in(std::string(s.begin(),s.end()),std::ios::binary){}
    int open(int){++opens;return !in;}
    int getSize(sal_uInt64& n){in.seekg(0,std::ios::end);n=in.tellg();in.seekg(0);return !in;}
    int read(char* data,size_t n,sal_uInt64& got){
        in.read(data,n); got=in.gcount()-shortRead; return !in;
    }
};
}
[[noreturn]] void fail251(const OUString&,const OUString&,const char* reason){throw reason;}
enum {SCROLL251,PUSH251,COMBO251,CANVAS251,VIEW251};
struct edit251 {int editable,columns;};
struct Surface251 {};
struct ComboState251 {};
struct Part251 {
    OUString id,type,help;
    Part251 *parent=nullptr,*logicalParent=nullptr;
    int kind=-1,stripIcon=0;
    bool visible=true;
    struct {int cell[2],span[2],width,height,vertical;} layout{};
    struct {int canFocus;edit251* edit;} ops{};
    std::unique_ptr<edit251> edit;
    std::unique_ptr<ComboState251> combo;
    std::unique_ptr<Surface251> surface;
    struct Range {int vertical;} range{};
    Range& rangeState251(){return range;}
};
struct FormModel251 {
    OUString file,dialogId;
    bool embedded=false,interimHost=false;
    struct {int modal,resizable;} window{};
    int stripStart=0,stripEnd=0;
    Part251 *stripView=nullptr,*stripCanvas=nullptr;
    std::deque<Part251> parts;
    size_t indexed=0;
    void indexParsed251(){indexed=parts.size();}
    bool rangeHook251(){return hook;}
};
''' + helpers + ops['generate'](root) + r'''
int main() {
    auto load=[](const OUString& file,FormModel251& m){
        m.file=file;
        return interimParts251(m,u"ui/"_ustr);
    };
    FormModel251 other;
    assert(!load(u"ordinary.ui",other) && !opens);
    for(int pass=0;pass<2;++pass){
        FormModel251 bars,tabs,rtl,pos,input;
        assert(load(u"svt/ui/scrollbars.ui",bars));
        assert(bars.dialogId==u"ScrollBars" && bars.indexed==3);
        assert(bars.parts[1].range.vertical && !bars.parts[2].range.vertical);
        assert(bars.parts[2].help==u"svt/ui/scrollbars/horizontal");
        assert(load(u"svt/ui/tabbuttons.ui",tabs));
        assert(load(u"svt/ui/tabbuttonsmirrored.ui",rtl));
        // RTL reverses button IDs and also reverses navigation arrows.
        const int mirrored[]={0,4,3,2,1,5};
        for(int i=1;i<=5;++i){
            assert(tabs.parts[i].stripIcon==i && rtl.parts[6-i].stripIcon==mirrored[i]);
            assert(tabs.parts[i].id==rtl.parts[6-i].id && !tabs.parts[i].visible);
        }
        assert(tabs.stripStart==6 && rtl.stripEnd==6);
        assert(load(u"modules/scalc/ui/posbox.ui",pos));
        auto& c=pos.parts[1];
        assert(pos.indexed==2 && c.combo && c.edit && c.edit->editable && c.edit->columns==20);
        assert(c.ops.edit==c.edit.get() && c.id==u"pos_window");
        assert(load(u"modules/scalc/ui/inputbar.ui",input));
        auto& p=input.parts;
        assert(input.interimHost && input.embedded && input.indexed==8);
        assert(p[1].stripIcon==6 && p[2].stripIcon==7 && p[2].layout.cell[0]==2);
        assert(input.stripView==&p[4] && input.stripCanvas==&p[7] && p[7].surface);
        assert(p[7].logicalParent==&p[6] && p[7].parent==&p[4] && !p[4].parent);
        assert(p[7].id==u"sc_input_window" && p[7].ops.canFocus && p[7].visible);
    }
    assert(opens==10);
    auto name=u"svt/ui/scrollbars.ui"_ustr;
    for(int i=0;i<3;++i){
        FormModel251 f;
        shortRead=i==0;
        hook=i!=1;
        if(i==2) assert(std::remove("ui/svt/ui/scrollbars.ui")==0);
        try {load(name,f);assert(false);}catch(const char*){}
    }
    auto path="ui/modules/scalc/ui/inputbar.ui";
    {std::fstream f(path);f.seekp(4000);f.put('!');}
    FormModel251 modified,shorter;
    assert(!load(u"modules/scalc/ui/inputbar.ui",modified) && modified.parts.empty());
    {std::ofstream f(path);f<<"changed";}
    assert(!load(u"modules/scalc/ui/inputbar.ui",shorter) && shorter.parts.empty());
}
'''
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for name in ops['resources']:
        target = tmp/'ui'/name
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(ops['source'](root,name).read_bytes())
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o','verify'],input=code,text=True,cwd=tmp,check=True)
    subprocess.run(['./verify'],cwd=tmp,check=True)
print('Checked five native interim models, repeat use, overrides, missing resources and hook failure')
