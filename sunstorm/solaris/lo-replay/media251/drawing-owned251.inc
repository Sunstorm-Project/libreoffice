VclPtr<VirtualDevice> device;
Point pointer;
OutputDevice& get_ref_device() override {
    if(!device) device=VclPtr<VirtualDevice>::Create();
    return *device;
}
void bind251() {
    if(model->stripCanvas==&part) {
        model->editorFocus={this,[](void* opaque,bool focused) {
            auto* self=static_cast<OwnedDrawingArea251*>(opaque);
            auto keep=self->model;
            self->part.ops.focus=focused;
            if(focused) self->signal_focus_in();
            else self->signal_focus_out();
        }};
    }
    part.surface->callbacks.key=[](void* opaque,int press,unsigned long sym,unsigned state,const char* bytes,int len)->int {
        try {return static_cast<OwnedDrawingArea251*>(opaque)->dispatchKey251(press,sym,state,bytes,len);}
        catch(...) {return 0;}
    };
    part.surface->callbacks.keyOwner=this;
    part.surface->draw=[this](int w,int h,int x,int y,int dx,int dy) {
        auto& d=get_ref_device();
        Size size(w,h);
        if(d.GetOutputSizePixel()!=size) {
            if(!device->SetOutputSizePixel(size)) return;
            signal_size_allocate(size);
        }
        tools::Rectangle rect(Point(x,y),Size(dx,dy));
        auto logical=d.PixelToLogic(rect);
        // The backing device survives exposes. Text painters draw only
        // current glyphs, so clear stale pixels inside the damage first.
        d.Erase(logical);
        m_aDrawHdl.Call({d,logical});
        part.surface->offset=rect.TopLeft();
        part.surface->bitmap=d.GetBitmap(logical.TopLeft(),logical.GetSize());
    };
    part.surface->mouse=[this](int kind,int x,int y,int button,int state)->int {
        pointer=Point(x,y);
        sal_uInt16 buttons=(button==1 || (state&256)?MOUSE_LEFT:0) |
            (button==2 || (state&512)?MOUSE_MIDDLE:0) | (button==3 || (state&1024)?MOUSE_RIGHT:0);
        sal_uInt16 mods=(state&1?KEY_SHIFT:0)|(state&4?KEY_MOD1:0)|(state&8?KEY_MOD2:0);
        MouseEvent e(pointer,1,MouseEventModifiers::NONE,buttons,mods);
        return kind==1?signal_mouse_press(e):kind==2?signal_mouse_release(e):signal_mouse_motion(e);
    };
}
void queue_draw() override {part.surface->invalidate();}
void queue_draw_area(int x,int y,int w,int h) override {
    if(w>0 && h>0) part.surface->invalidate(x,y,w,h);
}
Point get_pointer_position() const override {return pointer;}
void draw(OutputDevice& output,const Point& pos,const Size& pixels) override {
    if(pixels.Width()<=0 || pixels.Height()<=0) return;
    if(!m_aDrawHdl.IsSet()) fail251(model->file,part.id,__func__);
    auto guard=output.ScopedPush();
    auto mode=output.GetMapMode();
    mode.SetOrigin(mode.GetOrigin()+pos);
    output.SetMapMode(mode);
    tools::Rectangle area(Point(),output.PixelToLogic(pixels));
    output.IntersectClipRegion(area);
    m_aDrawHdl.Call({output,area});
}
void configureCanvas251() {
    auto& c=part.surface->callbacks;
    if(c.widget && c.configure) c.configure(c.widget);
}
void set_cursor(PointerStyle style) override {
    int shape;
    switch(style) {
        case PointerStyle::Arrow:shape=XC_left_ptr;break;
        case PointerStyle::Null:shape=-2;break;
        case PointerStyle::Wait:shape=XC_watch;break;
        case PointerStyle::Help:shape=XC_question_arrow;break;
        case PointerStyle::Cross:shape=XC_crosshair;break;
        case PointerStyle::Text:shape=XC_xterm;break;
        case PointerStyle::Hand:shape=XC_hand1;break;
        case PointerStyle::RefHand:shape=XC_hand2;break;
        case PointerStyle::Move:case PointerStyle::MovePoint:case PointerStyle::MoveData:shape=XC_fleur;break;
        case PointerStyle::WindowNSize:case PointerStyle::NSize:shape=XC_top_side;break;
        case PointerStyle::WindowSSize:case PointerStyle::SSize:shape=XC_bottom_side;break;
        case PointerStyle::WindowWSize:case PointerStyle::WSize:shape=XC_left_side;break;
        case PointerStyle::WindowESize:case PointerStyle::ESize:shape=XC_right_side;break;
        case PointerStyle::WindowNWSize:case PointerStyle::NWSize:shape=XC_top_left_corner;break;
        case PointerStyle::WindowNESize:case PointerStyle::NESize:shape=XC_top_right_corner;break;
        case PointerStyle::WindowSWSize:case PointerStyle::SWSize:shape=XC_bottom_left_corner;break;
        case PointerStyle::WindowSESize:case PointerStyle::SESize:shape=XC_bottom_right_corner;break;
        case PointerStyle::HSplit:case PointerStyle::HSizeBar:shape=XC_sb_h_double_arrow;break;
        case PointerStyle::VSplit:case PointerStyle::VSizeBar:shape=XC_sb_v_double_arrow;break;
        case PointerStyle::Pen:shape=XC_pencil;break;
        case PointerStyle::NotAllowed:case PointerStyle::ChainNotAllowed:shape=XC_pirate;break;
        case PointerStyle::Magnify:shape=XC_target;break;
        case PointerStyle::Rotate:shape=XC_exchange;break;
        case PointerStyle::Fill:shape=XC_spraycan;break;
        default:fail251(model->file,part.id,__func__);return;
    }
    part.surface->callbacks.cursorShape=shape;
    configureCanvas251();
}
void set_input_context(const InputContext& ctx) override {
    part.surface->callbacks.imFlags=int(ctx.GetOptions());
    configureCanvas251();
}
void im_context_set_cursor_location(const tools::Rectangle& r,int width) override {
    auto& c=part.surface->callbacks;
    c.spotX=r.Left();c.spotY=r.Top();c.spotWidth=width;c.spotHeight=r.GetHeight();
    configureCanvas251();
}
int dispatchKey251(int press,unsigned long key,unsigned state,const char* bytes,int count) {
    sal_uInt16 code=localKey251(key);
    sal_uInt16 mods=(state&1?KEY_SHIFT:0)|(state&4?KEY_MOD1:0)|(state&8?KEY_MOD2:0)|(state&64?KEY_MOD3:0);
    OUString text=count?OStringToOUString(OString(bytes,count),osl_getThreadTextEncoding()):OUString();
    auto token=life251();
    bool handled=false;
    for(int i=0;i==0 || i<text.getLength();++i) {
        KeyEvent event(text.isEmpty()?0:text[i],vcl::KeyCode(i?0:code,mods));
        handled=(press?signal_key_press(event):signal_key_release(event)) || handled;
        if(token.expired()) break;
    }
    return handled;
}
#include "drawing-accessible251.inc"
