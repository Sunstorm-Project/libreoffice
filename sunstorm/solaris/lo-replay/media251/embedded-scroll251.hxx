// A clipping window in the office layout. Only Xt draws and handles input.
class ScrollHost251 final : public SystemChildWindow {
    using Notify=void(*)(void*,int,int);
    using Sync=int(*)(void*,const Scroll251*,int,Notify);
    Sync sync;
    void* owner;
    Notify notify;
    Part251& part;
    int thickness;
public:
    ScrollHost251(vcl::Window* parent,Part251& p,void* key,Notify cb,int width)
        :SystemChildWindow(parent,0),sync(reinterpret_cast<Sync>(
            dlsym(FormModel251::plugin(),"sst251_embedded_scroll_v1"))),
         owner(key),notify(cb),part(p),thickness(width) {
        set_hexpand(true);
        set_vexpand(true);
    }
    ~ScrollHost251() override {disposeOnce();}
    void dispose() override {
        if(sync) sync(owner,nullptr,0,nullptr);
        sync=nullptr;
        SystemChildWindow::dispose();
    }
    Size GetOptimalSize() const override {
        const int length=4*thickness;
        return part.rangeState251().vertical?Size(thickness,length):Size(length,thickness);
    }
    void Resize() override {SystemChildWindow::Resize();refresh();}
    void refresh() {
        if(!sync || !GetSystemData()) fail251({},part.id,"scroll host");
        const auto& r=part.rangeState251();
        auto size=GetOutputSizePixel();
        int w=size.Width(),h=size.Height();
        if(!part.visible || w<=0 || h<=0) {
            sync(owner,nullptr,0,nullptr);
            return;
        }
        Scroll251 s{0,0,w,h,!r.vertical,part.enabled && IsInputEnabled(),
            r.lower,r.upper,r.size,r.value,std::max(1,r.step),std::max(1,r.page),
            static_cast<unsigned long>(GetParentWindowHandle()),nullptr};
        // Weld updates range, thumb and position separately. Never feed an
        // intermediate invalid tuple back into the document model.
        long long span=static_cast<long long>(s.max)-s.min;
        if(span<=s.visible || s.visible<=0 || span>INT_MAX) {
            s.min=s.value=0;s.max=s.visible=s.line=s.page=1;s.enabled=0;
        } else s.value=std::clamp(s.value,s.min,s.max-s.visible);
        if(!sync(owner,&s,r.reverse,notify)) fail251({},part.id,"XmScrollBar");
    }
    void update(int width) {
        if(width!=thickness) { thickness=width;queue_resize(); }
        Show(part.visible);
        refresh();
    }
};
