    using Mount=int(*)(void**,unsigned long,canvas251*,int,int,int);
    using Adjust=int(*)(void*,const Scroll251*,int,void(*)(void*,int,int));
    void* canvasShell=nullptr;
    bool scrolling=false;
    static void adjust(void* key,int value,int) {
        SolarMutexGuard guard;
        auto& p=*static_cast<Part251*>(key);
        if(!p.adjustments) return;
        p.adjustments[1].value=value;
        auto send=p.notifyScroll;
        if(send) send();
    }
    int positionEditor(Size size) {
        auto& area=*model.stripCanvas;
        auto& view=*model.stripView;
        static auto mount=reinterpret_cast<Mount>(dlsym(FormModel251::plugin(),"sst251_embedded_canvas_v1"));
        static auto bar=reinterpret_cast<Adjust>(dlsym(FormModel251::plugin(),"sst251_embedded_scroll_v1"));
        if(!mount || !bar) fail251(model.file,area.id,"embedded canvas plugin");
        auto& c=area.surface->callbacks;
        int end=size.Width()-model.stripEnd;
        for(auto& p:model.parts) if(p.stripIcon && p.visible) end-=request(p.layout.width);
        end=std::max(1,end);
        const int h=size.Height();
        if(h<=0 || size.Width()<=0 || !area.surface->draw || !area.visible) {
            if(scrolling) bar(&view,nullptr,0,nullptr);
            scrolling=false;
            if(canvasShell) mount(&canvasShell,0,&c,0,0,0);
            return end;
        }
        auto* a=view.adjustments?&view.adjustments[1]:nullptr;
        int width=end;
        if(a && view.managedScroll && view.policies[1]!=VclPolicyType::NEVER &&
           (view.policies[1]==VclPolicyType::ALWAYS || a->upper>a->page) && end>20) {
            const int thickness=std::min(end-1,a->thickness>0?a->thickness:15);
            width-=thickness;
            int upper=std::max(1,a->upper),page=std::clamp(a->page,1,upper);
            Scroll251 s{width,0,thickness,h,0,upper>page && view.enabled,0,upper,page,
                std::clamp(a->value,0,upper-page),std::max(1,a->step),std::max(1,a->jump),
                static_cast<unsigned long>(GetParentWindowHandle()),nullptr};
            if(!bar(&view,&s,0,adjust)) fail251(model.file,view.id,"embedded scrollbar");
            scrolling=true;
        } else if(scrolling) {
            bar(&view,nullptr,0,nullptr);
            scrolling=false;
        }
        if(!mount(&canvasShell,GetParentWindowHandle(),&c,width,h,area.enabled && IsInputEnabled()))
            fail251(model.file,area.id,"embedded drawing area");
        return end;
    }
