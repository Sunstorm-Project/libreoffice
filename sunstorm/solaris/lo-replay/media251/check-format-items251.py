# SPDX-License-Identifier: MPL-2.0
"""Compare generated font and selection handling with the pinned original."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile


def render(src):
    path = src/'editeng/source/editeng/editdoc.cxx'
    edit = runpy.run_path(str(Path(__file__).with_name('format-items251.py')))['document']

    def body(text):
        return text[text.index('void CreateFont( SvxFont&'):text.index('void EditDoc::CreateDefFont(')]

    before = body(path.read_text())
    after = body(edit(path.read_text()))
    keys = sorted(set(re.findall(r'\bEE_CHAR_\w+', before)))
    assert len(keys) == 21
    getters = sorted(set(re.findall(r'\.(Get\w+)\(\)', before))-{'GetFontSize'})
    setters = sorted(set(re.findall(r'rFont\.(Set\w+)\(', before)))
    return preamble + '\n'.join(
        '    const Value& '+name+'() const {return value;}' for name in getters) + '\n};\n' + (
        '\n'.join('using '+name+'=SfxPoolItem;' for name in
                  sorted(set(re.findall(r'\bSvx\w+Item\b', before))))) + (
        '\nenum { '+', '.join(keys)+' };\n') + model + '\n'.join(
        '    void '+name+'(int v){calls.emplace_back('+str(i)+', v);}'
        for i,name in enumerate(setters)) + '\n};\n' + (
        'namespace vcl {using Font=SvxFont;}\n') + before.replace('void CreateFont(', 'void Original(') + after + selection(src) + tests



def selection(src):
    recipe = runpy.run_path(str(Path(__file__).with_name('format-items251.py')))
    result = []
    for version in ('Baseline', 'Trial'):
        def read(unit, edit):
            s = (src/'editeng/source/editeng'/(unit+'.cxx')).read_text()
            return recipe[edit](s) if version == 'Trial' else s

        content = read('ContentNode', 'content')
        start = content.index('const SfxPoolItem& ContentAttribs::GetItem(')
        getter = content[start:content.index('bool ContentAttribs::HasItem(', start)]
        engine = read('impedit5', 'engine')
        begin = engine.index('            {', engine.index('// and then paragraph formatting and template...'))
        end = engine.index('\n            }\n        }\n    }\n\n    // fill empty slots', begin)
        result.append('namespace '+version+' {\n'+node+getter+choose+engine[begin:end]+'\n}}\n}\n')
    return ''.join(result)


node = r'''
struct Style {
    SfxItemSet items;
    const SfxItemSet& GetItemSet() const {return items;}
};
struct ContentAttribs {
    SfxItemSet maAttribSet;
    const Style* mpStyle=nullptr;
    const SfxItemSet& GetItems() const {return maAttribSet;}
    const SfxPoolItem& GetItem(sal_uInt16) const;
    const ContentAttribs& GetContentAttribs() const {return *this;}
};
'''

choose = r'''
enum class EditEngineAttribs {All,Hard};
void collect(SfxItemSet& aCurSet,const SfxItemSet& direct,const SfxItemSet& style,
             bool useStyle,bool all,sal_uInt16 nWhich){
    Style sheet{style};
    ContentAttribs paragraph{direct,useStyle?&sheet:nullptr};
    auto pNode=&paragraph;
    const auto nOnlyHardAttrib=all?EditEngineAttribs::All:EditEngineAttribs::Hard;
    constexpr int EE_PARA_END=0;
'''

preamble = r'''
#include <array>
#include <cassert>
#include <iostream>
#include <utility>
#include <vector>
using sal_uInt16=unsigned short;
using sal_uInt8=unsigned char;
using SvtScriptType=int;
constexpr int ALIGN_BASELINE=1;
namespace FontKerning { enum {NONE, FontSpecific}; }
int GetScriptItemId(int id,int script){return id+21*script;}
struct Value {
    int n;
    operator int() const {return n;}
    bool IsTransparent() const {return n%2;}
};
struct Size {
    int w,h;
    Size(int width,int height):w(width),h(height){}
    int Width() const {return w;}
    operator int() const {return w+100*h;}
};
struct SfxPoolItem {
    Value value;
    bool operator!=(const SfxPoolItem& other) const {return value.n!=other.value.n;}
'''

model = r'''
enum class SfxItemState { UNKNOWN, DEFAULT, SET, INVALID, DISABLED };
struct SfxItemSet {
    mutable int probes=0;
    std::array<int,63> modes{};
    std::array<SfxPoolItem,63> local{},parent{},defaults{};
    SfxItemState GetItemState(int id) const {
        ++probes;
        switch(modes.at(id)){
            case 0:return SfxItemState::UNKNOWN;
            case 1:return SfxItemState::DEFAULT;
            case 2:return SfxItemState::INVALID;
            case 3:return SfxItemState::DISABLED;
            default:return SfxItemState::SET;
        }
    }
    int result=-1;
    void Put(const SfxPoolItem& item){result=item.value.n;}
    void InvalidateItem(int){result=-2;}
    SfxItemState GetItemState(int id,bool inherited,const SfxPoolItem** value=nullptr) const {
        auto state=GetItemState(id);
        if (!inherited && modes.at(id)==5) return SfxItemState::DEFAULT;
        if (value && state==SfxItemState::SET) *value=&selected(id);
        return state;
    }
    const SfxPoolItem& selected(int id) const {
        return modes.at(id)==4 ? local.at(id) : parent.at(id);
    }
    bool HasItem(int id,const SfxPoolItem** value) const {
        bool hit=GetItemState(id)==SfxItemState::SET;
        *value=hit ? &selected(id) : nullptr;
        return hit;
    }
    const SfxPoolItem& Get(int id) const {
        ++probes;
        return modes.at(id)>=4 ? selected(id) : defaults.at(id);
    }
};
struct SvxFont {
    std::vector<std::pair<int,int>> calls;
    Size GetFontSize() const {return {13,28};}
    bool operator==(const SvxFont& o) const {return calls==o.calls;}
'''

tests = r'''
int main(){
    int selections=0;
    for(int i=0;i<6;++i) for(int j=0;j<6;++j) for(int k=0;k<6;++k)
    for(int flags=0;flags<16;++flags){
        int id=flags&1;
        SfxItemSet a,direct,style;
        a.modes[id]=i; direct.modes[id]=j; style.modes[id]=k;
        for(auto* set:{&a,&direct,&style}){
            int v=(flags&8)?10:(set==&a?20:set==&direct?30:40);
            set->local[id].value.n=v;
            set->parent[id].value.n=v+1;
            set->defaults[id].value.n=v+2;
        }
        auto b=a;
        Baseline::collect(a,direct,style,flags&2,flags&4,id);
        Trial::collect(b,direct,style,flags&2,flags&4,id);
        assert(a.result==b.result && b.probes==1 && a.probes>=b.probes);
        ++selections;
    }
    std::cout<<selections<<" selection outcomes matched\n";
    int cases=0;
    for (int script=0;script<3;++script)
    for (int layer=0;layer<2;++layer)
    for (int seed=0;seed<512;++seed){
        SfxItemSet a;
        unsigned state=seed;
        for(int i=0;i<63;++i){
            state=state*1664525u+1013904223u;
            a.modes[i]=seed<6 ? seed : (state>>16)%6;
            a.local[i].value.n=i+1;
            a.parent[i].value.n=i+101;
            a.defaults[i].value.n=i+201;
        }
        SfxItemSet b=a;
        SvxFont oldFont,newFont;
        Original(oldFont,a,layer,script);
        CreateFont(newFont,b,layer,script);
        assert(oldFont==newFont);
        assert(b.probes==21 && a.probes>=b.probes);
        if(!layer && (seed==4 || seed==5)) assert(a.probes==42);
        ++cases;
    }
    std::cout<<cases<<" setter streams matched, populated overlay probes 42 to 21\n";
}
'''

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'probe'
        source = exe.with_suffix('.cxx')
        source.write_text(render(Path(sys.argv[1])))
        subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror',source,'-o',exe],check=True)
        subprocess.run([exe],check=True)
