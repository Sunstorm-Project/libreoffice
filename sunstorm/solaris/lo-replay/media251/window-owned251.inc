bool allowHelp251(Widget* source) override {
    auto handler=m_aHelpRequestHdl;
    return !handler.IsSet() || handler.Call(source?*source:*this);
}
void syncWindow251(int op) const {
    auto& w=model->window;
    if(w.session && (!w.invoke || !w.invoke(w.session,op)))
        fail251(model->file,part.id,__func__);
}
void window_move(int x,int y) override {
    auto& w=model->window;
    w.x=x;w.y=y;w.placed=1;w.center=0;w.track=0;
    syncWindow251(WPLACE251);
}
bool get_resizable() const override {return model->window.resizable;}
Size get_size() const override {
    syncWindow251(WREADSIZE251);
    auto& w=model->window;
    return Size(w.width>0?w.width:std::max(0,part.layout.width),
                w.height>0?w.height:std::max(0,part.layout.height));
}
Point get_position() const override {
    syncWindow251(WREAD251);
    return Point(model->window.x,model->window.y);
}
bool has_toplevel_focus() const override {
    auto& w=model->window;
    return w.session && w.invoke(w.session,WFOCUS251);
}
void present() override {
    if(!model->window.session) fail251(model->file,part.id,__func__);
    syncWindow251(WPRESENT251);
}
void set_modal(bool modal) override {
    model->window.modal=modal;
    syncWindow251(WMODAL251);
}
bool get_modal() const override {return model->window.modal;}
void set_centered_on_parent(bool track) override {
    auto& w=model->window;
    w.center=1;w.track=track;w.placed=0;
    syncWindow251(WPLACE251);
}
void resize_to_request() override {
    auto& w=model->window;
    w.width=std::max(0,part.layout.width);
    w.height=std::max(0,part.layout.height);
    syncWindow251(WSIZE251);
}
SystemEnvData get_system_data() const override {
    SystemEnvData result;
    auto& w=model->window;
    if(w.session) {
        result.pDisplay=w.display;result.pVisual=w.visual;result.nScreen=w.screen;
        result.SetWindowHandle(w.xid);
    }
    return result;
}
OUString get_window_state(vcl::WindowDataMask mask) const override {
    vcl::WindowData data;
    data.setPos(get_position());data.setSize(get_size());
    mask &= vcl::WindowDataMask::PosSize;
    if(!model->window.placed && !model->window.session) mask &= ~vcl::WindowDataMask::Pos;
    if(!data.width() || !data.height()) mask &= ~vcl::WindowDataMask::Size;
    data.setMask(mask);
    return data.toStr();
}
void set_window_state(const OUString& state) override {
    if(state.isEmpty()) return;
    vcl::WindowData data(state);
    auto& w=model->window;
    auto mask=data.mask();
    if(mask & vcl::WindowDataMask::Width) w.width=data.width();
    if(mask & vcl::WindowDataMask::Height) w.height=data.height();
    if(mask & vcl::WindowDataMask::Size) syncWindow251(WSIZE251);
    if(mask & vcl::WindowDataMask::Pos)
        window_move((mask & vcl::WindowDataMask::X)?data.x():w.x,
                    (mask & vcl::WindowDataMask::Y)?data.y():w.y);
}
VclPtr<VirtualDevice> screenshot() override {
    auto size=get_size();
    auto image=VclPtr<VirtualDevice>::Create();
    if(!model->window.session || !image->SetOutputSizePixel(size)) fail251(model->file,part.id,__func__);
    draw(*image,Point(),size);
    return image;
}
ScreenShotCollection collect_screenshot_data() override {
    ScreenShotCollection result;
    int root[6]={};
    if(!part.operate(VISIBLEGEOMETRY251,root)) return result;
    result.emplace_back(part.help,basegfx::B2IRange(0,0,root[2],root[3]));
    for(const auto* item:model->rows) {
        int box[6]={};
        if(!item->visible || !item->operate(VISIBLEGEOMETRY251,box)) continue;
        int x=box[0]-root[0],y=box[1]-root[1];
        if(box[2]>0 && box[3]>0)
            result.emplace_back(item->help,basegfx::B2IRange(x,y,x+box[2],y+box[3]));
    }
    return result;
}
void collapse(weld::Widget& edit,weld::Widget* button) override {
    auto index=[this](weld::Widget* w)->int {
        auto* peer=dynamic_cast<Peer251*>(w);
        if(peer) {
            auto it=std::find(model->rows.begin(),model->rows.end(),peer->part251());
            if(it!=model->rows.end()) return int(it-model->rows.begin());
        }
        fail251(model->file,part.id,"collapse control");
    };
    auto& w=model->window;
    if(!w.session) fail251(model->file,part.id,__func__);
    w.editIndex=index(&edit);
    w.buttonIndex=button?index(button):-1;
    syncWindow251(WCOLLAPSE251);
}
void undo_collapse() override {syncWindow251(WRESTORE251);}
