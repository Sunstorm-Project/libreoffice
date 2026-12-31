# SPDX-License-Identifier: MPL-2.0
"""Test the Calc initial page-break damage algorithm and pinned source."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile

api=runpy.run_path(str(Path(__file__).with_name('calc-grid251.py')))
original=Path(sys.argv[1]).read_text()
trial=api['transform'](original)
for call in ('rDoc.UpdatePageBreaks(nCurrentTab);','pDocSh->SetModified(bModified);',
             'maShowPageBreaksTimer.Start();','rDoc.SetPageSize( nCurrentTab, aPageSize);'):
    if trial.count(call)!=original.count(call) or not trial.count(call):
        raise ValueError(('review grid timer operation',call))
assert 'pDocSh->PostPaint(0, 0, nCurrentTab' not in trial
assert trial.count('pane->Invalidate(pane->PixelToLogic(')==2
code=r'''
#include <cassert>
#include <vector>
#include <cstdint>
enum class ScBreakType {NONE, Auto, Manual};
''' + api['helper'] + r'''
template<typename Index> void check(Index maximum)
{
    std::vector<BreakEdge251<Index>> edges;
    int probes=0;
    auto hidden=[&](Index n,Index* end) {
        ++probes;
        if(n>=9 && n<=maximum-5) {
            *end=maximum-5;
            return true;
        }
        return false;
    };
    auto old=[](Index n) {
        if(n==4) return ScBreakType::Manual;
        return n==6 ? ScBreakType::Auto : ScBreakType::NONE;
    };
    auto now=[](Index n) {
        if(n==4) return ScBreakType::Manual;
        return n==7 ? ScBreakType::Auto : ScBreakType::NONE;
    };
    std::vector<Index> result;
    auto add=[&](Index n){result.push_back(n);};
    rememberEdges251(edges,Index(0),Index(7),maximum,hidden,old);
    changedEdges251(edges,old,add);
    assert(result.empty());
    changedEdges251(edges,now,add);
    assert((result==std::vector<Index>{5,6}));
    result.clear();
    edges.clear();
    rememberEdges251(edges,Index(8),maximum,maximum,hidden,old);
    changedEdges251(edges,now,add);
    assert((result==std::vector<Index>{8}));
    assert(edges.back().cell==maximum-1 && probes<32);
    edges.clear();
    rememberEdges251(edges,Index(10),maximum,maximum,hidden,now);
    assert(edges.front().cell==maximum-4);
}
using SCCOL=int16_t;
using SCROW=int32_t;
using ScSplitPos=int;
int WhichH(int i){return i%2;}
int WhichV(int i){return i/2;}
namespace sc {enum class ViewOption {PAGEBREAKS};}
namespace tools {struct Rectangle {int x,y,right,bottom;};}
struct Pane {
    bool visible=true;
    std::vector<tools::Rectangle> damage;
    bool IsVisible() const {return visible;}
    int Width() const {return 130;}
    int Height() const {return 80;}
    struct Size {int Width() const {return 130;} int Height() const {return 80;}};
    Size GetOutputSizePixel() const {return {};}
    tools::Rectangle PixelToLogic(tools::Rectangle r){return r;}
    void Invalidate(tools::Rectangle r){damage.push_back(r);}
};
struct Doc {
    bool rtl=false,updated=false;
    bool IsLayoutRTL(int) const {return rtl;}
    SCCOL MaxCol() const {return 16383;}
    SCROW MaxRow() const {return 1048575;}
    bool ColHidden(SCCOL,int,SCCOL*,SCCOL*) const {return false;}
    bool RowHidden(SCROW,int,SCROW*,SCROW*) const {return false;}
    ScBreakType HasColBreak(SCCOL c,int) const {
        return updated && c%7==0 ? ScBreakType::Auto : ScBreakType::NONE;
    }
    ScBreakType HasRowBreak(SCROW r,int) const {
        return !updated && r%5==0 ? ScBreakType::Manual : ScBreakType::NONE;
    }
};
struct SfxViewShell {
    static SfxViewShell* first;
    static SfxViewShell* GetFirst(){return first;}
    static SfxViewShell* GetNext(SfxViewShell&){return nullptr;}
    virtual ~SfxViewShell()=default;
};
SfxViewShell* SfxViewShell::first=nullptr;
struct ScTabViewShell: SfxViewShell {
    Pane panes[4];
    Doc doc;
    bool guides=true;
    auto& GetViewData(){return *this;}
    auto* GetView(){return this;}
    auto& GetDocument(){return doc;}
    auto& GetOptions(){return *this;}
    bool GetOption(sc::ViewOption){return guides;}
    int CurrentTabForData(){return 0;}
    Pane* GetWindowByPos(int pos){return panes+pos;}
    SCCOL GetPosX(int n){return n*14;}
    SCROW GetPosY(int n){return n*10;}
    int VisibleCellsX(int){return 13;}
    int VisibleCellsY(int){return 8;}
    struct Point {int x,y;int X()const{return x;}int Y()const{return y;}};
    Point GetScrPos(SCCOL c,SCROW r,int pos){
        int x=(c-GetPosX(WhichH(pos)))*10;
        return {doc.rtl ? 129-x : x,(r-GetPosY(WhichV(pos)))*10};
    }
};
void repaint(Doc& rDoc,int nCurrentTab) {
''' + api['before'] + 'rDoc.updated=true;' + api['after'] + r'''
}
int main() {
    check<int16_t>(16383);
    check<int32_t>(1048575);
    for(bool rtl:{false,true}) {
        ScTabViewShell view;
        SfxViewShell::first=&view;
        view.doc.rtl=rtl;
        view.panes[3].visible=false;
        repaint(view.doc,0);
        for(int i=0;i<3;++i){
            const auto& damage=view.panes[i].damage;
            assert(damage.size()==2);
            assert(damage[0].x==(rtl?59:68) && damage[0].right==damage[0].x+2);
            assert(damage[0].y==0 && damage[0].bottom==79);
            assert(damage[1].x==0 && damage[1].right==129);
            assert(damage[1].y==48 && damage[1].bottom==50);
        }
        assert(view.panes[3].damage.empty());
        view.guides=false;
        view.doc.updated=false;
        repaint(view.doc,0);
        assert(view.panes[0].damage.size()==2);
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'grid'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Calc page breaks, hidden spans, split panes, clipped edges and RTL passed')
