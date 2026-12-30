// SPDX-License-Identifier: MPL-2.0
// Stand-ins exercise the transformed methods, not the real Solaris UNO loader.
#include <algorithm>
#include <atomic>
#include <cassert>
#include <memory>
#include <mutex>
#include <optional>
#include <set>
#include <thread>
#include <vector>

namespace lang { using Locale = int; }
using LanguageType = int;
using OUString = int;
struct LanguageTag {
    int value;
    int getLocale() const { return value; }
    static int convertToLanguageType(int value, bool resolve) {
        assert(!resolve);
        return value;
    }
};
namespace css { namespace lang = ::lang; }
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    bool hasElements() const { return !this->empty(); }
};
namespace css::uno { using ::Sequence; }
template<class T> using Reference = std::shared_ptr<T>;
struct Exception {};
#define TOOLS_WARN_EXCEPTION(a,b) (++warnings)
int warnings, attempts, failDates, failNames, builds, charBuilds, created;
bool failCreate;
struct XLocaleData5 {
    Sequence<int> getDateAcceptancePatterns(int locale) {
        ++attempts;
        if (failDates > 0) { --failDates; throw Exception{}; }
        return {locale, 4};
    }
    Sequence<int> getAllInstalledLocaleNames() {
        if (failNames > 0) { --failNames; throw Exception{}; }
        return {0, 17, 17, 255};
    }
};
namespace comphelper {
int getProcessComponentContext() { return 1; }
Sequence<int> containerToSequence(const std::vector<int>& input) {
    return Sequence<int>(input.begin(),input.end());
}
}
namespace LocaleData2 {
auto create(int) {
    ++created;
    if (failCreate) throw Exception{};
    return std::make_shared<XLocaleData5>();
}
}
Sequence<int> gInstalledLocales;
struct LocaleDataWrapper {
    Reference<XLocaleData5> xLD;
    LanguageTag maLanguageTag;
    Sequence<int> aDateAcceptancePatterns;
    LocaleDataWrapper(LanguageTag tag, const std::vector<int>& dates)
        : xLD(LocaleData2::create(1)), maLanguageTag(tag) {
        ++builds;
        loadDateAcceptancePatterns(dates);
    }
    const Sequence<int>& getAllInstalledLocaleNames() const;
    static const Sequence<int>& getInstalledLocaleNames();
    void loadDateAcceptancePatterns(const std::vector<int>&);
};
struct SvNumberFormatter { static bool IsLocaleInstalled(int); };
struct CharClass { explicit CharClass(LanguageTag) { ++charBuilds; } };
struct SvtSysLocaleOptions {
    LanguageTag tag{1};
    std::vector<int> overrides;
    const LanguageTag& GetRealLanguageTag() const { return tag; }
    void AddListener(void*) {}
    void RemoveListener(void*) {}
};
enum ConfigurationHints { Locale = 1, DatePatterns = 2 };
namespace utl {
struct ConfigurationBroadcaster {};
struct ConfigurationListener {
    virtual ~ConfigurationListener() = default;
    virtual void ConfigurationChanged(ConfigurationBroadcaster*,ConfigurationHints) = 0;
};
}
// GENERATED
std::vector<int> SvtSysLocale_Impl::getDateAcceptancePatternsConfig() const {
    return aSysLocaleOptions.overrides;
}
int main() {
    SvtSysLocale_Impl sys;
    auto& opts = sys.aSysLocaleOptions;
    opts.tag = {7};
    opts.overrides = {11, 12};
    sys.ConfigurationChanged(nullptr, Locale);
    sys.ConfigurationChanged(nullptr, DatePatterns);
    assert(!builds && !charBuilds && !created);
    failCreate = true;
    try { SvNumberFormatter::IsLocaleInstalled(17); assert(false); } catch (Exception&) {}
    failCreate = false;
    failNames = 1;
    assert(!SvNumberFormatter::IsLocaleInstalled(17) && warnings == 1);
    for (int i=0; i<300; ++i)
        assert(SvNumberFormatter::IsLocaleInstalled(i) == (i==0 || i==17 || i==255));
    assert(created==3 && !builds && !attempts);
    failCreate = true;
    try { sys.GetLocaleData(); assert(false); } catch (Exception&) {}
    failCreate = false;
    std::vector<std::thread> readers;
    for (int i=0; i<8; ++i)
        readers.emplace_back([&] {
            const auto& data = sys.GetLocaleData();
            assert(data.aDateAcceptancePatterns == opts.overrides);
            assert(data.getAllInstalledLocaleNames().size()==4);
        });
    for (auto& t : readers) t.join();
    assert(builds==1 && !charBuilds && !attempts && created==5);
    opts.overrides.clear();
    sys.ConfigurationChanged(nullptr, DatePatterns);
    const auto* data = &sys.GetLocaleData();
    assert(data->aDateAcceptancePatterns == Sequence<int>({7,4}) && attempts==1);
    sys.GetCharClass();
    opts.tag = {8};
    failDates = 1;
    sys.ConfigurationChanged(nullptr, Locale);
    assert(&sys.GetLocaleData()==data && attempts==3 && charBuilds==2);
    assert(data->aDateAcceptancePatterns == Sequence<int>({8,4}));
    failDates = 2;
    sys.ConfigurationChanged(nullptr, DatePatterns);
    assert(data->aDateAcceptancePatterns.empty() && attempts==5 && warnings==4);
    assert(charBuilds==2 && builds==4);
}
