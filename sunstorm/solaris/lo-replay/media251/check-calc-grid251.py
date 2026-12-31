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
assert 'pDocSh->PostPaint(damage, PaintPartFlags::Grid, 0, 0)' in trial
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
int main() {
    check<int16_t>(16383);
    check<int32_t>(1048575);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'grid'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Calc page break addition, removal, unchanged flags, hidden spans and final edges passed')
