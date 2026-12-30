# SPDX-License-Identifier: MPL-2.0
"""Exercise the production scan and scheduler with counted outliner requests."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('draw-spelling251.py')))
source = (Path(sys.argv[1])/(api['stem']+'.cxx')).read_text()
before = source.index('void SdDrawDocument::StartOnlineSpelling')
end = '// Spell object (for OnlineSpelling)'

fixture = r'''
#include <cassert>
#include <memory>
#include <vector>
using sal_uInt16 = unsigned short;
enum class SdrObjKind { Text, Group };
enum class SdrIterMode { Flat, DeepNoGroups };
struct Prompt { bool custom=false; bool isEmpty() { return !custom; } };
struct SdrObject;
using SdPage = std::vector<SdrObject*>;
struct SdrObject {
    bool placeholder=false, text=true, paragraph=true;
    Prompt prompt;
    SdPage children;
    bool GetOutlinerParaObject(){return paragraph;}
    bool IsEmptyPresObj(){return placeholder;}
    Prompt GetCustomPromptText(){return prompt;}
    bool HasText(){return text;}
    auto GetObjIdentifier(){return children.empty()?SdrObjKind::Text:SdrObjKind::Group;}
    auto GetSubList(){return &children;}
};
using SdrObjGroup=SdrObject;
using SdrTextObj=SdrObject;
auto DynCastSdrTextObj(SdrObject* p){return p;}
struct SdrObjListIter {
    const SdPage* list;
    unsigned n=0;
    SdrObjListIter(const SdPage* p,SdrIterMode):list(p){}
    bool IsMore(){return n<list->size();}
    auto Next(){return list->at(n++);}
};
struct ShapeList {
    SdPage list;
    unsigned i=0;
    bool hasMore(){return i<list.size();}
    bool hasShape(SdrObject& o){for(auto* p:list) if(p==&o)return true;return false;}
    void addShape(SdrObject& o){list.push_back(&o);}
    void removeShape(SdrObject& o){assert(hasShape(o));for(auto& p:list)if(p==&o)p=nullptr;}
    void seekShape(unsigned n){i=n;}
    auto getNextShape(){return list.at(i++);}
};
enum class TaskPriority { LOWEST };
struct Idle {
    explicit Idle(const char*){}
    void SetPriority(TaskPriority){}
    void SetInvokeHandler(int){}
    void Start(){}
};
#define LINK(...) 0
#define IMPL_LINK_NOARG(T,M,A,R) R T::M(A)
using Timer=int;
using XSpellChecker1=int;
using XHyphenator=int;
template<class T> struct Reference { Reference(int){} bool is(){return true;} };
namespace LinguMgr { int GetSpellChecker(){return 1;} int GetHyphenator(){return 1;} }
struct SdOutliner {
    void SetSpeller(Reference<int>){}
    void SetHyphenator(Reference<int>){}
    void SetDefaultLanguage(int){}
};
struct SdDrawDocument {
    SdDrawDocument* mpDocSh=this;
    bool mbInitialOnlineSpellingEnabled=true,mbOnlineSpell=true,locked=false;
    bool IsReadOnly(){return locked;}
    int requests=0,checked=0,meLanguage=0;
    SdOutliner editor;
    SdOutliner* GetInternalOutliner(){++requests;return &editor;}
    std::unique_ptr<ShapeList> mpOnlineSpellingList;
    std::unique_ptr<Idle> mpOnlineSpellingIdle;
    std::unique_ptr<int> mpOnlineSearchItem{new int};
    SdPage normal,master;
    int GetPageCount(){return 1;}
    int GetMasterPageCount(){return 1;}
    auto GetPage(int){return &normal;}
    auto GetMasterPage(int){return &master;}
    void StartOnlineSpelling(bool force=false);
    void StopOnlineSpelling(){mpOnlineSpellingList.reset();mpOnlineSpellingIdle.reset();}
    void FillOnlineSpellingList(const SdPage*);
    void OnlineSpellingHdl(Timer*);
    void SpellObject(SdrTextObj* pObj);
    void InsertObject(SdrObject*);
    void RemoveObject(SdrObject*);
};
'''
cases = '''
int main(){
    SdDrawDocument doc;
    SdrObject prompt,custom,word,empty,group;
    prompt.placeholder=custom.placeholder=true;
    custom.prompt.custom=true;
    empty.text=false;
    group.paragraph=false;
    group.children={&prompt,&empty};
    doc.master={&prompt,&group};
    doc.StartOnlineSpelling();
    if (doc.requests) return 7;
    assert(!doc.mpOnlineSpellingIdle && !doc.mpOnlineSearchItem && !doc.mbInitialOnlineSpellingEnabled);
    doc.locked=true;
    doc.StartOnlineSpelling(true);
    assert(!doc.requests);
    doc.locked=false;
    group.children.push_back(&word);
    doc.normal={&custom};
    doc.StartOnlineSpelling(true);
    assert(doc.requests==1 && doc.mpOnlineSpellingIdle);
    doc.RemoveObject(&prompt);
    doc.InsertObject(&empty);
    assert(!doc.mpOnlineSpellingList->hasShape(empty));
    while(doc.mpOnlineSpellingIdle) doc.OnlineSpellingHdl(nullptr);
    assert(doc.checked==2);
    doc.StartOnlineSpelling(true);
    word.placeholder=true;
    doc.RemoveObject(&custom);
    while(doc.mpOnlineSpellingIdle) doc.OnlineSpellingHdl(nullptr);
    assert(doc.checked==2);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'scan.cxx'
    for text,expected in [(source,7),(api['transform'](source),0)]:
        scan = text[before:text.index(end)]
        guard = text[text.index('void SdDrawDocument::SpellObject'):text.index('    mbHasOnlineSpellErrors = false;',text.index(end))]
        mutation = text[text.index('void SdDrawDocument::InsertObject'):text.index('IMPL_LINK(SdDrawDocument, OnlineSpellEventHdl')]
        path.write_text(fixture+scan+guard+'    ++checked;\n}\n'+mutation+cases)
        exe = path.with_suffix('')
        subprocess.run(['c++','-std=c++17',str(path),'-o',str(exe)],check=True)
        status = subprocess.run([str(exe)]).returncode
        if status!=expected:
            raise ValueError((expected,status))
print('Draw scan control and deferred scheduling passed')
