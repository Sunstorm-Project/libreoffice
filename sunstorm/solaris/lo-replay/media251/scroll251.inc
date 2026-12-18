#include <dlfcn.h>
#include <cstdio>
#include <vcl/sysdata.hxx>
#include "scroll251.h"
namespace {
void change251(void *key,int value) {
    VclPtr<ScrollBar> bar(static_cast<ScrollBar*>(key));
    if (!bar->isDisposed() && bar->IsReallyVisible() && bar->IsEnabled() && bar->IsInputEnabled())
        bar->DoScroll(value);
}
bool sync251(ScrollBar *bar,bool show) {
    using Hook=int(*)(void*,const Scroll251*);
    static void *module=dlopen("libvclplug_genlo.so",RTLD_LAZY);
    static Hook fn=module ? reinterpret_cast<Hook>(dlsym(module,"sst251_scroll")) : nullptr;
    if(!show || !bar->IsReallyVisible()) {
        if(fn) fn(bar,nullptr);
        return false;
    }
    if(!fn) {
        std::fprintf(stderr,"Motif: scrollbar plugin sst251_scroll is unavailable\n");
        return false;
    }
    const char* reason="missing X11 system data";
    if(bar->IsRTLEnabled()) reason="unsupported right-to-left layout";
    else {
        auto *sys=bar->GetSystemData();
        if(sys) {
            auto p=bar->OutputToScreenPixel(Point(0,0));
            auto size=bar->GetOutputSizePixel();
            Scroll251 s{int(p.X()),int(p.Y()),int(size.Width()),int(size.Height()),
                (bar->GetStyle() & WB_HORZ)!=0,bar->IsEnabled() && bar->IsInputEnabled(),
                int(bar->GetRangeMin()),int(bar->GetRangeMax()),int(bar->GetVisibleSize()),
                int(bar->GetThumbPos()),int(bar->GetLineSize()),int(bar->GetPageSize()),
                sys->GetWindowHandle(bar->ImplGetFrame()),change251};
            if(s.max>=s.min && (s.max==s.min || s.visible>=static_cast<long long>(s.max)-s.min)) {
                // No scrollable content. A full, insensitive thumb represents this
                // without passing Motif an empty range or changing document state.
                s.min=s.value=0;s.max=s.visible=s.line=s.page=1;s.enabled=0;
            }
            if(scroll_valid251(&s)) {
                if(fn(bar,&s)) return true;
                reason="Xt registration or widget creation failed";
            } else reason="unsupported dimensions, parent window, or range";
        }
    }
    fn(bar,nullptr);
    std::fprintf(stderr,"Motif: scrollbar unavailable: %s\n",reason);
    return false;
}
}
