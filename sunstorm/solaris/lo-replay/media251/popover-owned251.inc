void popup_at_rect(Widget* parent,const tools::Rectangle& rect,Placement placement) override {
    if(model->pageHost) fail251(model->file,part.id,"popover already embedded");
    if(model->running) return;
    const auto window=model->popupAnchor251(parent,part.id);
    // Both document and widget anchors can outlive their Weld wrapper.
    openPopup251(window,placement==Placement::Under?rect.Left():rect.Right(),
                 placement==Placement::Under?rect.Bottom():rect.Top(),[]{});
}
void popdown() override {
    if(model->running) {auto hold=model;hold->complete(RET_CANCEL);}
}
void resize_to_request() override {
    if(model->running) {
        using Resize=void(*)(void*);
        auto resize=reinterpret_cast<Resize>(FormModel251::resize_popupHook251());
        if(!resize) fail251(model->file,part.id,__func__);
        resize(model.get());
    }
}

void openPopup251(unsigned long window,int x,int y,std::function<void()> closed) override {
    auto hold=model;
    if(!window || hold->running || hold->pageHost) fail251(hold->file,part.id,__func__);
    hold->popupWindow=window;
    hold->anchorX=x;hold->anchorY=y;
    auto token=life251();
    bool ok=hold->begin(hold,[this,token,closed=std::move(closed)](sal_Int32){
        closed();
        if(!token.expired()) signal_closed();
    });
    if(!ok) hold->popupWindow=0;
    if(!ok) fail251(hold->file,part.id,__func__);
}
void closePopup251() override {popdown();}
