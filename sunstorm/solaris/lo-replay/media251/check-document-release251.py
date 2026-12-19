"""Exercise the production last-document callback with a controlled idle queue."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent.parent
m = runpy.run_path(str(here/'document-release.py'))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for key in ('header','app','shell'):
        path = root/m[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(subprocess.check_output(['git','show','HEAD:'+m[key]],cwd=here))
    m['adapt'](root)
    cpp = r'''
#include <cassert>
#include <memory>
#include <set>
#include <string>
#include <vector>
enum class TaskPriority { DEFAULT_IDLE };
struct Idle {
    static inline Idle* queued=nullptr;
    explicit Idle(const char*) {}
    void SetStatic(){}
    void SetPriority(TaskPriority){}
    virtual void Invoke()=0;
    bool IsActive(){return queued==this;}
    void Start(){assert(!queued);queued=this;}
    static void run(){auto* p=queued; queued=nullptr; assert(p); p->Invoke();}
};
struct Application {
    static inline bool modal=false, quit=false, main=true, running=true;
    static bool IsInModalMode(){return modal;}
    static bool IsQuit(){return quit;}
    static bool IsMainThread(){return main;}
    static bool IsInExecute(){return running;}
};
struct CacheOwner {
    std::string name;
    int drops=0;
    std::string getCacheName(){return name;}
    void dropCaches(){++drops;}
    static void ReleaseDocumentCaches();
};
struct lru_scale_cache {
    using key_value_pair_t=int;
    int count=5;
    template<class F> void remove_if(F f){if(f(1)) count=0;}
};
struct Data {
    struct {lru_scale_cache maScaleCache;} maGDIData;
    std::unique_ptr<int> mpBlendFrameCache=std::make_unique<int>(1);
    std::set<CacheOwner*> maCacheOwners;
} data;
Data* ImplGetSVData(){return &data;}
struct SfxApplication {
    std::vector<int> docs;
    static SfxApplication* Get();
    auto& GetObjectShells_Impl(){return docs;}
} app;
SfxApplication* SfxApplication::Get(){return &app;}
''' + m['release'] + m['idle'] + '''
void closeOne(){
    auto& rDocs=app.docs;
    auto it=rDocs.begin();
    if(it!=rDocs.end())
''' + m['remove'] + '''
}
int main(){
    CacheOwner glyph{"SalLayoutGlyphsCache"}, runs{"TextLayoutCache"},
               swap{"MemoryManager"}, ole{"SwOLELRUCache"};
    data.maCacheOwners={&glyph,&runs,&swap,&ole};
    app.docs={1,2};
    closeOne(); assert(!Idle::queued);
    closeOne(); assert(Idle::queued);
    app.docs={3}; Idle::run();
    assert(!glyph.drops && data.mpBlendFrameCache);
    closeOne(); app.docs={4}; closeOne();
    Application::modal=true; Idle::run(); Application::modal=false;
    app.docs={5}; closeOne(); Application::quit=true; Idle::run();
    app.docs={6}; closeOne(); assert(!Idle::queued); Application::quit=false;
    Application::main=false; app.docs={7}; closeOne(); assert(!Idle::queued);
    Application::main=true; Application::running=false;
    app.docs={8}; closeOne(); assert(!Idle::queued);
    assert(!glyph.drops && !runs.drops && data.mpBlendFrameCache);
    Application::running=true; app.docs={9}; closeOne(); Idle::run();
    assert(glyph.drops==1 && runs.drops==1 && !swap.drops && !ole.drops);
    assert(!data.mpBlendFrameCache && !data.maGDIData.maScaleCache.count);
}
'''
    binary=root/'release'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',binary],
                   input=cpp,text=True,check=True)
    subprocess.run([binary],check=True)
print('Document transitions, coalescing, shutdown and cache selection passed')
