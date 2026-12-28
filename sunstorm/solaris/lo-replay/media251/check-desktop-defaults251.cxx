// SPDX-License-Identifier: MPL-2.0
// Run the generated startup hooks with native settings and configuration probes.
#include <cassert>
#include <iostream>
#include <vector>
enum class MouseMiddleButtonAction { AutoScroll, PasteSelection };
struct MouseSettings {
    MouseMiddleButtonAction action = MouseMiddleButtonAction::AutoScroll;
    MouseMiddleButtonAction GetMiddleButtonAction() const { return action; }
    void SetMiddleButtonAction(MouseMiddleButtonAction a) { action=a; }
};
struct AllSettings {
    int palette, pointer, font;
    MouseSettings mouse{};
    MouseSettings GetMouseSettings() const { return mouse; }
    void SetMouseSettings(MouseSettings m) { mouse=m; }
};
struct Application {
    static inline AllSettings current{4,5,6};
    static inline int merges{}, publishes{};
    static AllSettings GetSettings() { return current; }
    static void MergeSystemSettings(AllSettings& s) {
        assert(s.pointer==5 && s.font==6);
        assert(s.mouse.action==MouseMiddleButtonAction::PasteSelection);
        s.palette += 10;
        ++merges;
    }
    static void SetSettings(const AllSettings& s) { current=s; ++publishes; }
};
struct Desktop : Application { void OverrideSystemSettings(AllSettings&); };
struct SvtTabAppearanceCfg { static void SetApplicationDefaults(Application*); };
@APPEARANCE@
@DESKTOP@
struct SubstitutionStruct { int sFont, sReplaceBy; bool bReplaceAlways, bReplaceOnScreenOnly; };
enum class AddFontSubstituteFlags { NONE=0, ALWAYS=1, ScreenOnly=2 };
void operator|=(AddFontSubstituteFlags& a, AddFontSubstituteFlags b) {
    a = AddFontSubstituteFlags(int(a)|int(b));
}
struct OutputDevice {
    static inline bool active{};
    static inline std::vector<int> rules;
    static void BeginFontSubstitution() { assert(!active); active=true; }
    static void RemoveFontsSubstitute() { assert(active); rules.clear(); }
    static void AddFontSubstitute(int a,int b,AddFontSubstituteFlags flags) {
        assert(active && b==a+1);
        rules.push_back(10*a+int(flags));
    }
    static void EndFontSubstitution() { assert(active); active=false; }
};
namespace css::container { struct XHierarchicalNameAccess {}; }
template<class T> using Reference = int;
namespace utl::ConfigManager {
    int opens;
    int acquireTree(const char16_t*) { return ++opens; }
}
bool enabled;
int reads;
bool enabled251(int tree) { assert(tree==utl::ConfigManager::opens); return enabled; }
std::vector<SubstitutionStruct> pairs251(int tree) {
    assert(tree==utl::ConfigManager::opens);
    ++reads;
    return {{1,2,false,false},{2,3,true,false},{3,4,false,true},{4,5,true,true}};
}
@ENABLED@
@PAIRS@
@APPLY@
int main() {
    Desktop app;
    for (int i=1;i<=2;++i) {
        SvtTabAppearanceCfg::SetApplicationDefaults(&app);
        app.OverrideSystemSettings(Application::current);
        assert(Application::merges==i && Application::publishes==i);
        assert(Application::current.palette==4+10*i);
    }
    for (bool state : {false,true,true,false}) {
        enabled=state;
        const int before=reads, opens=utl::ConfigManager::opens;
        ApplyFontSubstitutionsToVcl();
        assert(!OutputDevice::active && utl::ConfigManager::opens==opens+1);
        assert(reads==before+int(state));
        if (state) assert((OutputDevice::rules==std::vector<int>{10,21,32,43}));
        else assert(OutputDevice::rules.empty());
    }
    assert(!IsFontSubstitutionsEnabled() && GetFontSubstitutions().size()==4 && reads==3);
    std::cout<<"Native merge, refresh, disabled, enabled, repeat and clear passed\n";
}
