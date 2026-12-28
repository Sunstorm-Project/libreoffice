// SPDX-License-Identifier: MPL-2.0
// Compare the upstream and overlay attachment code with observable shell actions.
#include <algorithm>
#include <any>
#include <cassert>
#include <iostream>
#include <memory>
#include <random>
#include <string>
#include <vector>
using sal_Int32 = int;
static int growth;
namespace css {
namespace uno {
template<typename T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    int getLength() const {return int(this->size());}
    bool hasElements() const {return !this->empty();}
    T* getArray() {return this->data();}
    void realloc(int count) {++growth; this->resize(count);}
};
template<typename T> using Reference=T*;
}
namespace beans {
struct XPropertySet {};
struct Any {
    std::any data;
    template<class T> bool operator>>=(T& out) const {
        if (auto p=std::any_cast<T>(&data)) {out=*p;return true;}
        return false;
    }
};
struct PropertyValue {std::string Name; Any Value; int Handle;};
}
}
using namespace css;
using namespace css::uno;
using Props=Sequence<beans::PropertyValue>;
namespace tools { struct Rectangle { int a,b,c,d; }; }
enum class MapUnit { Map100thMM };
struct MapMode { explicit MapMode(MapUnit) {} };
struct OutputDevice {
    static tools::Rectangle LogicToLogic(tools::Rectangle r, MapMode, MapMode) { return r; }
};
struct Shell {
    std::vector<int> events;
    MapUnit GetMapUnit() {return MapUnit::Map100thMM;}
    void SetVisArea(tools::Rectangle r) {events.insert(events.end(),{r.a,r.b,r.c,r.d});}
    void BreakMacroSign_Impl(bool value) {events.push_back(value?11:10);}
    void SetMacroCallsSeenWhileLoading() {events.push_back(12);}
    void SetPendingLinkUpdateInfobar() {events.push_back(13);}
    void AddDeferredFormControlImage(beans::XPropertySet* obj,const std::string& name) {
        assert(obj && name=="example");
        events.push_back(14);
    }
};
@SELECTION@
struct Model {
    Props m_seqArguments;
    Shell shell;
    void old(const Props& rArgs) {
        auto m_pData=this;
        auto pObjectShell=&shell;
@OLD@
    }
    void now(const Props& rArgs) {
        auto m_pData=this;
        auto pObjectShell=&shell;
@NEW@
    }
};
int main() {
    beans::XPropertySet ctrl;
    const Props remote={{"example",{&ctrl},1},{"other",{1},2}};
    const Props cases={{"WinExtent",{Sequence<int>{1,2,3,4}},0},
        {"WinExtent",{Sequence<int>{1,2}},0},{"BreakMacroSignature",{false},0},
        {"BreakMacroSignature",{true},0},{"MacroEventRead",{true},0},
        {"RemoteContentFound",{remote},0},{"Stream",{},0},{"InputStream",{},0},
        {"Password",{},0},{"EncryptionData",{},0},{"URL",{},0},{"Frame",{},0},
        {"DocumentTitle",{4},0},{"Extra",{7},0},{"Extra",{9},0},{"PasswordHint",{8},0}};
    std::mt19937 random(251);
    int oldGrowth=0;
    for (int iteration=0;iteration<4096;++iteration) {
        Props args;
        int count=iteration<130?iteration:random()%100;
        for(int i=0;i<count;++i) {
            // All retained, all removed, then mixed inputs at both
            // sides of the inline boundary and on longer sequences.
            const int index = iteration<44 ? 12+random()%4 :
                              iteration<88 ? random()%12 : random()%cases.size();
            args.push_back(cases[index]);
            args.back().Handle=i;
            if (random()%4==0) args.back().Value.data.reset();
        }
        Model old,now;
        growth=0;
        old.old(args);
        oldGrowth+=growth;
        growth=0;
        now.now(args);
        assert(!growth && old.shell.events==now.shell.events);
        assert(old.m_seqArguments.size()==now.m_seqArguments.size());
        for(int i=0;i<old.m_seqArguments.getLength();++i) {
            auto& a=old.m_seqArguments[i]; auto& b=now.m_seqArguments[i];
            assert(a.Name==b.Name && a.Handle==b.Handle);
            assert(b.Name=="DocumentTitle" || b.Name=="Extra" || b.Name=="PasswordHint");
            assert(a.Value.data.has_value()==b.Value.data.has_value());
            if(a.Value.data.has_value()) assert(std::any_cast<int>(a.Value.data)==std::any_cast<int>(b.Value.data));
        }
    }
    std::cout<<"4096 attachment cases, sequence realloc calls "<<oldGrowth<<" -> 0\n";
}
