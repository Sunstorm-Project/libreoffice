"""Run the transformed SdrModel lazy methods against instrumented dependencies."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

m = runpy.run_path(str(Path(__file__).with_name('drawing-demand251.py')))
s = m['render']((Path(sys.argv[1])/m['unit']).read_text())
constructor = s[s.index('SdrModel::SdrModel('):s.index('SdrModel::~SdrModel(')]
if any(key in constructor for key in ('initTheme(', 'm_pChainingOutliner', 'mpTheme')):
    raise ValueError('eager allocation remains')


def method(signature, indent=''):
    i = s.index(signature)
    return s[i:s.index('\n'+indent+'}',i)+2+len(indent)]


body = r'''
#include <cassert>
#include <memory>
#include <utility>
#include <stdexcept>
#include <string>
using namespace std::string_literals;
struct SdrTextObj {};
enum class OutlinerMode { TextObject };
static int editors, defaults, colors, live;
static bool failEditor, failColor;
struct SdrOutliner {
    const SdrTextObj* object = nullptr;
    int pool = 0;
    SdrOutliner(){ ++editors; ++live; }
    ~SdrOutliner(){ --live; }
    void SetTextObj(const SdrTextObj* p){ object=p; }
};
namespace model {
struct ColorSet { int value; };
struct Theme {
    std::shared_ptr<ColorSet> c;
    explicit Theme(std::u16string){}
    void setColorSet(std::shared_ptr<ColorSet> x){ c=x; }
};
}
namespace svx::ColorSets {
model::ColorSet current{123};
auto getDefault(){
    ++colors;
    if(failColor) throw std::runtime_error("palette");
    return &current;
}
}
struct Impl {
    bool mbNeedsDefaultTheme=true;
    std::shared_ptr<model::Theme> mpTheme;
    INIT
};
struct SdrModel {
    int pool=42;
    std::unique_ptr<Impl> mpImpl = std::make_unique<Impl>();
    std::unique_ptr<SdrOutliner> m_pChainingOutliner;
    void ImpSetOutlinerDefaults(SdrOutliner* p, bool init){
        assert(init); ++defaults;
        if(failEditor) throw std::runtime_error("editor");
        p->pool=pool;
    }
    SdrOutliner& GetChainingOutliner(const SdrTextObj*) const;
    void setTheme(std::shared_ptr<model::Theme> const&);
    std::shared_ptr<model::Theme> const& getTheme() const;
};
auto SdrMakeOutliner(OutlinerMode, SdrModel&){return std::make_unique<SdrOutliner>();}
METHODS
int main(){
    {
        SdrModel doc;
        doc.setTheme({});
        assert(!doc.getTheme() && !colors);
        auto custom=std::make_shared<model::Theme>(u"Custom");
        doc.setTheme(custom);
        assert(doc.getTheme()==custom && !colors && !editors);
    }
    {
        SdrModel doc;
        failColor=true;
        try { doc.getTheme(); assert(false); } catch(std::runtime_error const&) {}
        assert(colors==1 && !doc.mpImpl->mpTheme);
        failColor=false;
        auto theme=doc.getTheme();
        svx::ColorSets::current.value=456;
        assert(theme->c->value==123 && doc.getTheme()==theme && colors==2);
        doc.setTheme({});
        assert(!doc.getTheme() && colors==2 && !editors);
        SdrTextObj a,b;
        failEditor=true;
        try { doc.GetChainingOutliner(&a); assert(false); } catch(std::runtime_error const&) {}
        assert(!live && !doc.m_pChainingOutliner);
        doc.pool=99;
        failEditor=false;
        auto& one=doc.GetChainingOutliner(&a);
        assert(one.pool==99 && one.object==&a);
        auto& two=doc.GetChainingOutliner(&b);
        assert(&one==&two && two.object==&b && live==1 && editors==2 && defaults==2);
    }
    assert(!live);
}
'''
methods = [method(x) for x in ('SdrOutliner& SdrModel::GetChainingOutliner(',
           'void SdrModel::setTheme(', 'std::shared_ptr<model::Theme> const& SdrModel::getTheme(')]
body = body.replace('INIT',method('void initTheme()', '    ').replace('_ustr','s')).replace(
    'METHODS','\n'.join(methods))
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',exe],input=body,text=True,check=True)
    subprocess.run([exe],check=True)
print('unused, explicit, first, repeat, failure, retry and destruction checks passed')
