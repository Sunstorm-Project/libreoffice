// SPDX-License-Identifier: MPL-2.0
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <string_view>
#include <unordered_map>
using sal_Int16=int16_t;
using sal_uInt8=uint8_t;
using sal_uInt16=uint16_t;
using sal_uInt32=uint32_t;
using OUString=std::string_view;
constexpr OUString operator""_ustr(const char* p,size_t n) { return {p,n}; }
constexpr OUString EMPTY_OUSTRING{};
#define DBG_ASSERT(x,y) ((void)0)
@IDS@
namespace css::beans::PropertyAttribute {
constexpr int BOUND=2, MAYBEDEFAULT=64, MAYBEVOID=1, TRANSIENT=8;
}
namespace css::uno { using Type=int; }
int typeRequests;
template<int N> struct Kind { static constexpr int id=N; };
namespace cppu {
template<class T> struct UnoType {
    static const int& get() { ++typeRequests; return T::id; }
};
}

struct Container {
    int id=0;
    bool is() const { return id!=0; }
};
struct SdrPageWindow {
    mutable Container peer;
    mutable int creations=0;
    const Container& GetControlContainer(bool create=true) const {
        if (create && !peer.is()) { ++creations; peer.id=10; }
        return peer;
    }
};
struct SdrPageView {
    SdrPageWindow windows[3];
    unsigned PageWindowCount() const { return 3; }
    const auto* GetPageWindow(unsigned i) const { return windows+i; }
};
struct OutputDevice { SdrPageWindow* window; };
struct E3dView {
    int base=0,removed=0,last=0;
    E3dView* m_pImpl=this;
    void DeleteDeviceFromPaintView(OutputDevice&) { ++base; }
    void removeWindow(Container c) { assert(c.is()); ++removed; last=c.id; }
    auto findPageWindow(E3dView*,OutputDevice* d) { return d->window; }
};
namespace before {
@OLD@
}; }
namespace after {
@NEW@
}; }

template<class T> void checkView(bool lazy) {
    SdrPageView page;
    page.windows[1].peer.id=77;
    OutputDevice absent{nullptr}, unused{page.windows}, live{page.windows+1};
    T view;
    view.DeleteDeviceFromPaintView(absent);
    view.DeleteDeviceFromPaintView(unused);
    assert(view.base==2 && (page.windows[0].creations==0)==lazy);
    view.DeleteDeviceFromPaintView(live);
    assert(view.base==3 && view.removed==(lazy ? 1 : 2) && view.last==77);
    view.DeactivateControls(nullptr);
    view.DeactivateControls(&page);
    assert(view.removed==(lazy ? 2 : 5) && (page.windows[2].creations==0)==lazy);
    if (lazy) {
        page.windows[2].GetControlContainer();
        view.DeactivateControls(&page);
        assert(view.removed==4 && view.last==10 && page.windows[2].creations==1);
    }
}

int main() {
    checkView<before::View>(false);
    checkView<after::View>(true);
    const auto& expected=before::ImplGetPropertyInfos();
    assert(expected.size()==180 && typeRequests==180);
    typeRequests=0;
    for (auto const& [name,info]:expected) {
        const auto id=info.nPropId;
        assert(after::GetPropertyId(name)==id && after::GetPropertyName(id)==name);
        assert(&after::GetPropertyName(id)==&after::GetPropertyName(id));
        assert(after::GetPropertyAttribs(id)==before::GetPropertyAttribs(id));
        assert(after::DoesDependOnOthers(id)==before::DoesDependOnOthers(id));
    }
    assert(typeRequests==0);
    for (auto const& [name,info]:expected)
        assert(*after::GetPropertyType(info.nPropId)==info.aType);
    assert(typeRequests==180);
    for (auto name: {"","unknown","align","Align ","Zzzzz"})
        assert(after::GetPropertyId(name)==before::GetPropertyId(name));
    for (unsigned i=0; i<=65535; ++i)
        assert(bool(before::ImplGetImplPropertyInfo(i))==bool(after::property251(i)));
    std::puts("No unused peers created. Existing peers removed. 180 rows and 65536 ID slots matched.");
}
