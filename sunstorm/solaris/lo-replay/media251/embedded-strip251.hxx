class StripHost251 final : public SystemChildWindow {
    using Sync=int(*)(void**,unsigned long,void*,void(*)(void*,int,int,int,int,int),int,int,int,int,int,int);
    FormModel251& model;
    Sync sync;
#include "embedded-canvas251.inc"
    static void event(void* data,int what,int x,int y,int button,int state) {
        SolarMutexGuard guard;
        auto handler=static_cast<Part251*>(data)->stripEvent;
        if(handler) handler(what,x,y,button,state);
    }
    void remove(Part251& p) {
        if(p.stripHandle) sync(&p.stripHandle,0,nullptr,nullptr,0,0,0,0,0,0);
    }
    static int request(int n) { return n>0?n:18; }
public:
    StripHost251(vcl::Window* parent,FormModel251& m)
        :SystemChildWindow(parent,0),model(m),
         sync(reinterpret_cast<Sync>(FormModel251::stripHook251())) {
        set_hexpand(true);set_vexpand(true);
    }
    ~StripHost251() override {disposeOnce();}
    void GetFocus() override {
        SystemChildWindow::GetFocus();
        if(isDisposed()) return;
        auto notify=model.editorFocus;
        if(notify) notify(true);
    }
    void LoseFocus() override {
        SystemChildWindow::LoseFocus();
        if(isDisposed()) return;
        auto notify=model.editorFocus;
        if(notify) notify(false);
    }
    void dispose() override {
        if(model.stripCanvas && (canvasShell || scrolling)) positionEditor(Size(0,0));
        for(auto& p:model.parts) remove(p);
        SystemChildWindow::dispose();
    }
    Size GetOptimalSize() const override {
        int w=model.stripStart+model.stripEnd,h=1;
        for(auto& p:model.parts) if(p.stripIcon && p.visible) {
            w+=request(p.layout.width);
            h=std::max(h,request(p.layout.height));
        }
        if(model.stripCanvas) {
            w+=std::max(80,model.stripCanvas->layout.width);
            h=std::max(h,request(model.stripCanvas->layout.height));
        }
        return Size(w,h);
    }
    void Resize() override {SystemChildWindow::Resize();refresh();}
    void refresh() {
        if(!sync || !GetSystemData()) fail251(model.file,{},"strip host");
        int x=model.stripStart;
        auto size=GetOutputSizePixel();
        if(model.stripCanvas) x=positionEditor(size);
        for(auto& p:model.parts) if(p.stripIcon) {
            if(!p.visible || !p.stripEvent) {remove(p);continue;}
            int w=request(p.layout.width),h=request(p.layout.height);
            if(size.Height()>0) h=std::min(h,int(size.Height()));
            if(!sync(&p.stripHandle,GetParentWindowHandle(),&p,event,p.stripIcon,x,
                     std::max(0,(int(size.Height())-h)/2),w,h,p.enabled && IsInputEnabled()))
                fail251(model.file,p.id,"XmPushButton");
            x+=w;
        }
    }
};
