// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <iostream>
#include <string_view>
#include <variant>
#include <vector>
namespace officecfg::Office::Recovery {
struct RecoveryList {
    static inline int reads;
    static inline bool entries;
    static RecoveryList* get() { static RecoveryList list; ++reads; return &list; }
    bool hasElements() const { return entries; }
};
namespace RecoveryInfo {
struct Crashed {
    static inline bool value;
    static inline int reads;
    static bool get() { ++reads; return value; }
};
struct SessionData {
    static inline bool value;
    static inline int reads;
    static bool get() { ++reads; return value; }
};
}
}
struct CrashReporter {
    static inline bool exists;
    static bool crashReportInfoExists() { return exists; }
};
using namespace officecfg::Office::Recovery;
using namespace RecoveryInfo;
@SAVED@
struct Command {
    bool WantsToLoadDocument() const { return flags&1; }
    bool IsInvisible() const { return flags&2; }
    bool IsHeadless() const { return flags&4; }
    bool IsQuickstart() const { return flags&8; }
    unsigned flags;
};
struct SvtModuleOptions {
    enum class EModule { STARTMODULE };
    static inline bool installed;
    bool IsModuleInstalled(EModule) { return installed; }
};
enum class VclInputFlags { APPEVENT };
struct Application {
    static inline bool event;
    static bool AnyInput(VclInputFlags) { return event; }
};
bool backing(Command rCmdLineArgs) {
@BACKING@
        return true;
    return false;
}
bool recover(bool bDisableRecovery, bool& bExistsRecoveryData) {
@RECOVER@
            return true;
        return false;
}
using OUString=std::string_view;
using sal_Int32=int;
namespace css::frame { struct XDispatch {}; }
namespace css::task { struct XStatusIndicator {}; }
namespace css::uno { template<class T> using Reference=T*; }
struct Value {
    std::variant<bool,int,OUString,css::task::XStatusIndicator*> data;
    template<class T> bool operator>>=(T& out) const {
        if(auto p=std::get_if<T>(&data)) { out=*p; return true; }
        return false;
    }
};
struct Item { OUString Name; Value ValueData; };
struct Args : std::vector<Item> {
    using vector::vector;
    int getLength() const { return int(size()); }
};
constexpr OUString PROP_AUTOSAVE_STATE="AutoSaveState", PROP_DISPATCH_ASYNCHRON="DispatchAsynchron",
    PROP_PROGRESS="StatusIndicator", PROP_SAVEPATH="SavePath", PROP_ENTRY_ID="EntryID";
struct Probe : css::frame::XDispatch {
    struct Params {
        int m_nWorkingEntryID{};
        OUString m_sSavePath{};
        css::task::XStatusIndicator* m_xProgress{};
        css::frame::XDispatch* m_xHoldRefForAsyncOpAlive{};
    } aParams;
    bool bAsync{}, autosave{};
    void read(const Args& lArguments) {
@READER@
        autosave=read251(PROP_AUTOSAVE_STATE,true);
@FIELDS@
    }
};
int main() {
    for (unsigned i=0;i<128;++i) {
        RecoveryList::entries=i&16;
        SvtModuleOptions::installed=i&32;
        Application::event=i&64;
        RecoveryList::reads=0;
        assert(backing({i})==(i==32));
        assert(RecoveryList::reads==int(!(i&15) && (i&32)));
    }
    for (unsigned i=0;i<32;++i) {
        RecoveryList::entries=i&1;
        SessionData::value=i&2;
        Crashed::value=i&4;
        CrashReporter::exists=i&8;
        bool disabled=i&16, entries=false;
        RecoveryList::reads=SessionData::reads=Crashed::reads=0;
        bool show=recover(disabled,entries);
        assert(entries==(RecoveryList::entries && !SessionData::value));
        assert(show==(!disabled && (entries || Crashed::value || (HAVE_FEATURE_BREAKPAD && CrashReporter::exists))));
        assert(RecoveryList::reads==1 && SessionData::reads==int(RecoveryList::entries));
        assert(Crashed::reads==int(!disabled && !entries));
    }
    Probe p;
    css::task::XStatusIndicator indicator;
    p.read({{"EntryID",{1}},{"SavePath",{OUString("file:///x")}},{"StatusIndicator",{&indicator}},
            {"EntryID",{42}},{"DispatchAsynchron",{true}},{"AutoSaveState",{false}}});
    assert(p.aParams.m_nWorkingEntryID==42 && p.aParams.m_xProgress==&indicator);
    assert(p.aParams.m_sSavePath=="file:///x" && p.aParams.m_xHoldRefForAsyncOpAlive==&p);
    assert(p.bAsync && !p.autosave);
    p.read({{"EntryID",{7}},{"EntryID",{false}},{"DispatchAsynchron",{2}}});
    assert(p.aParams.m_nWorkingEntryID==-1 && !p.bAsync && p.autosave);
    p.read({});
    assert(p.aParams.m_sSavePath.empty() && !p.aParams.m_xProgress);
    std::cout<<"Backing and recovery decisions and dispatch fields passed, Breakpad "<<HAVE_FEATURE_BREAKPAD<<'\n';
}
