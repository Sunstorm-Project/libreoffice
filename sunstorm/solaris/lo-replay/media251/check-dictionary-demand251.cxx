// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <map>
#include <memory>
#include <set>
#include <vector>
#include <stdexcept>
#define SAL_CALL
#define DBG_ASSERT(condition, message) assert(condition)
using sal_Bool = bool;
using OUString = int;
using LanguageType = int;
struct MutexGuard { explicit MutexGuard(int) {} };
int GetLinguMutex() { return 0; }
namespace osl { using ::MutexGuard; }
namespace uno {
using Any = int;
template<typename T> using Sequence = std::vector<T>;
template<typename T> struct Reference : std::shared_ptr<T> {
    Reference(T* p=nullptr):std::shared_ptr<T>(p) {}
    bool is() const { return this->get()!=nullptr; }
};
}
namespace css { namespace uno = ::uno; }
namespace rtl = uno;
struct XDictionaryListEventListener {};
int snapshots, reads, registered, removed, searches, listeners;
bool settingsError, connectionError;
struct LinguOptions { LinguOptions() { ++snapshots; } };
constexpr int UPH_ACTIVE_DICTIONARIES=1;
struct SvtLinguConfig {
    SvtLinguConfig GetProperty(int n) {
        assert(n==1);
        ++reads;
        if (settingsError) throw std::runtime_error("settings");
        return {};
    }
    template<typename T> T get() const { return {42}; }
};
struct DicList;
struct MyAppExitListener {
    DicList& owner;
    explicit MyAppExitListener(DicList& list):owner(list) {}
    void Activate();
    void Deactivate() { ++removed; }
};
struct DicEvtListenerHelper {
    explicit DicEvtListenerHelper(DicList*) {}
    bool AddDicListEvtListener(const uno::Reference<XDictionaryListEventListener>&) {
        ++listeners;
        return true;
    }
};
struct DicList {
    @OPTIONS@
    int aEvtListeners;
    bool bInCreation, bDisposing;
    uno::Reference<DicEvtListenerHelper> mxDicEvtLstnrHelper;
    uno::Reference<MyAppExitListener> mxExitListener;
    using DictionaryVec_t = std::vector<int>;
    DictionaryVec_t aDicList;
    DicList();
    ~DicList();
    void initialize(const uno::Sequence<uno::Any>&);
    bool addDictionaryListEventListener(const uno::Reference<XDictionaryListEventListener>&,bool);
    void CreateDicList();
    @ACCESS@
};
void MyAppExitListener::Activate() {
    if (connectionError) throw std::runtime_error("desktop");
    if (!CONTROL) {
        assert(owner.bInCreation);
        owner.GetOrCreateDicList();
    }
    ++registered;
}
@LIFETIME@
@LISTEN@
@START@
    ++searches;
#if CONTROL
    bInCreation = false;
#else
    assert(aActiveDics==std::vector<int>{42});
#endif
    aDicList.push_back(7);
}
struct SpellCache {
    using WordList_t = std::set<int>;
    using LangWordList_t = std::map<int,WordList_t>;
    LangWordList_t aWordLists;
    void Flush();
    bool CheckWord(const OUString&, LanguageType);
    void AddWord(const OUString&, LanguageType);
};
@CACHE@
int main() {
    {
        DicList list;
        assert(list.addDictionaryListEventListener(new XDictionaryListEventListener,false));
        assert(listeners==1 && snapshots==CONTROL && registered==CONTROL && !reads && !searches);
        list.bDisposing = true;
        if (!CONTROL) assert(list.GetOrCreateDicList().empty());
    }
    assert(removed==CONTROL);
    {
        DicList list;
        if (!CONTROL) {
            for (int i=0;i<2;++i) {
                settingsError = i==0;
                connectionError = i==1;
                try { list.GetOrCreateDicList(); assert(false); }
                catch(const std::runtime_error&) {}
                assert(!list.bInCreation && !list.mxExitListener.is() && !searches);
            }
            connectionError = false;
        }
        assert(list.GetOrCreateDicList().at(0)==7);
        assert(list.GetOrCreateDicList().size()==1 && searches==1);
        assert(!list.bInCreation && registered==CONTROL+1);
    }
    {
        DicList list;
        list.initialize({});
        assert(list.GetOrCreateDicList().size()==1 && searches==2);
    }
    assert(registered==removed && removed==CONTROL+2);
    SpellCache cache;
    for (int i=0;i<128;++i) assert(!cache.CheckWord(1,i));
    assert(cache.aWordLists.size()==(CONTROL ? 128 : 0));
    cache.AddWord(1,17);
    assert(cache.CheckWord(1,17) && !cache.CheckWord(1,18));
    cache.Flush();
    assert(!cache.CheckWord(1,17));
}
