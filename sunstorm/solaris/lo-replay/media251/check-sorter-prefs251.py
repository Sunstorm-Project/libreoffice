"""Exercise the actual sorter visibility code with counting settings providers."""
from pathlib import Path
import runpy
import subprocess
import tempfile

adapt = runpy.run_path(str(Path(__file__).resolve().parents[1]/'sorter-prefs.py'))['adapt']
preamble = r'''
#include <cassert>
#include <optional>
#include <set>
#include <string>
using OUString = std::string;
int reads, writes, commits;
bool failRead, failCommit, kit;
namespace o3tl { bool IsRunningUnitTest() { return true; } }
namespace comphelper {
struct LibreOfficeKit { static bool isActive() { return kit; } };
struct ConfigurationChanges {
    static ConfigurationChanges* create() {
        static ConfigurationChanges batch;
        return &batch;
    }
    void commit() { if(failCommit) throw 2; ++commits; }
};
}
struct FrameworkHelper {
    static constexpr auto msImpressViewURL="impress", msOutlineViewURL="outline",
        msNotesViewURL="notes", msHandoutViewURL="handout", msSlideSorterURL="sorter",
        msDrawViewURL="draw";
};
template<int N> struct Option {
    static inline std::optional<bool> value;
    static std::optional<bool> get() {
        ++reads;
        if(failRead) throw 1;
        return value;
    }
    static void set(bool v, comphelper::ConfigurationChanges*) { ++writes; value=v; }
};
namespace officecfg::Office::Impress::MultiPaneGUI::SlideSorterBar::Visible {
using ImpressView=Option<0>; using OutlineView=Option<1>; using NotesView=Option<2>;
using HandoutView=Option<3>; using SlideSorterView=Option<4>; using DrawView=Option<5>;
}
struct SlideSorterModule {
    std::set<OUString> maActiveMainViewContainer;
    unsigned mnLoadedViews=0, mnSavedViews=0;
    void AddActiveMainView(const OUString& s) { maActiveMainViewContainer.insert(s); }
    bool IsResourceActive(const OUString&);
    void SaveResourceState();
    void LoadVisibility(const OUString&);
    void request(bool bActivation) {
        struct View { OUString getResourceURL() { return "draw"; } } view;
        View* aCenterViews[]={&view};
        {
REQUEST
        }
    }
    SlideSorterModule() {
INIT
    }
};
'''
tests = r'''
int main() {
    SlideSorterModule s;
    assert(reads==0);
    s.SaveResourceState();
    assert(!commits && !writes);
    failRead=true;
    try { s.IsResourceActive("draw"); assert(false); } catch(int e) { assert(e==1); }
    failRead=false;
    assert(s.IsResourceActive("draw") && s.IsResourceActive("draw") && reads==2);
    s.request(true);
    s.request(false);
    s.request(true);
    s.SaveResourceState();
    assert(!commits && !writes && reads==2);
    s.request(false);
    failCommit=true;
    try { s.SaveResourceState(); assert(false); } catch(int e) { assert(e==2); }
    failCommit=false;
    s.SaveResourceState();
    s.SaveResourceState();
    assert(writes==2 && commits==1 && !Option<5>::value.value());
    SlideSorterModule other;
    assert(!other.IsResourceActive("draw"));
    assert(other.IsResourceActive("impress") && other.IsResourceActive("outline"));
    assert(other.IsResourceActive("notes") && !other.IsResourceActive("handout"));
    assert(!other.IsResourceActive("sorter") && reads==8);
    Option<4>::value=true;
    kit=true;
    SlideSorterModule gated;
    assert(!gated.IsResourceActive("impress") && !gated.IsResourceActive("sorter"));
    gated.SaveResourceState();
    assert(commits==1 && writes==2);
}
'''


def exercise(folder, changed):
    s = (folder/'SlideSorterModule.cxx').read_text()
    ctor = s.split('    UpdateViewTabBar(nullptr);', 1)[1].split(
        '    mxConfigurationController->addConfigurationChangeListener(', 1)[0]
    request = s.split('    if (aCenterViews.size() == 1)\n    {',1)[1].split('\n    }\n}',1)[0]
    body = preamble.replace('INIT', ctor).replace('REQUEST', request)
    for name in ['SaveResourceState', 'IsResourceActive'] + (['LoadVisibility'] if changed else []):
        start = s.index('SlideSorterModule::'+name)
        body += s[s.rindex('\n',0,start):s.index('\n}',start)+2]+'\n'
    body += tests if changed else '''
int main() {
    SlideSorterModule s;
    assert(reads==6);
    s.SaveResourceState();
    assert(writes==6 && commits==1);
}
'''
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-x','c++','-','-o',folder/'test'],
                   input=body, text=True, check=True)
    subprocess.run([folder/'test'], check=True)


with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    for ext in ('cxx', 'hxx'):
        name = 'SlideSorterModule.'+ext
        (folder/name).write_bytes(subprocess.check_output(
            ['git','show','HEAD:sd/source/ui/framework/module/'+name],cwd=Path(__file__).parent))
    exercise(folder, False)
    adapt(folder)
    exercise(folder, True)
    print('control, first and repeated reads, toggles, retry and gated views passed')
