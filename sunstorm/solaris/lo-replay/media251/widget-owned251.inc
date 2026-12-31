std::unique_ptr<Container> weld_parent() const override {return parentContainer251(model,part);}
void applyBackground251(int role) {part.ops.background=role;part.operate(APPLY251);}
void set_stack_background() override {applyBackground251(PANEL_BG251);}
void set_toolbar_background() override {applyBackground251(TOOL_BG251);}
void set_title_background() override {applyBackground251(TITLE_BG251);}
void set_highlight_background() override {applyBackground251(SELECTED_BG251);}
// CDE owns interface colors, including explicit requests from LO themes.
void set_background(const Color&) override {applyBackground251(PANEL_BG251);}
void set_can_focus(bool v) override {part.ops.canFocus=v;part.operate(APPLY251);}
void grab_focus() override {
    for(auto& row:model->parts) row.ops.inputFlags&=~INITIAL251;
    part.ops.inputFlags|=INITIAL251;
    if(part.ops.handle && !part.operate(FOCUS251)) fail251(model->file,part.id,__func__);
}
bool has_focus() const override {return part.operate(HASFOCUS251);}
bool has_child_focus() const override {return part.operate(HASCHILDFOCUS251);}
void grab_mouse() override {if(!model->capture251(part,GRAB251)) fail251(model->file,part.id,__func__);}
void release_mouse() override {model->capture251(part,UNGRAB251);}
bool has_mouse_grab() const override {return model->capture251(part,HASGRAB251);}
void set_busy_cursor(bool v) override {part.ops.busy=v;part.operate(APPLY251);}
void freeze() override {++part.ops.frozen;part.operate(APPLY251);}
void thaw() override {if(part.ops.frozen>0) --part.ops.frozen;part.operate(APPLY251);}
void queue_resize() override {part.operate(RESIZE251);}
void call_attention_to() override {if(!part.operate(ATTENTION251)) fail251(model->file,part.id,__func__);}
void set_size_request(int w,int h) override {
    part.ops.width=part.layout.width=w;part.ops.height=part.layout.height=h;
    part.operate(RESIZE251);
}
Size get_size_request() const override {return Size(part.layout.width,part.layout.height);}
Size get_preferred_size() const override {
    int dims[6]={};
    if(part.operate(GEOMETRY251,dims)) return Size(dims[4],dims[5]);
    auto size=get_pixel_size(strip_mnemonic(part.text));
    return Size(part.layout.width>0?part.layout.width:size.Width()+part.ops.start+part.ops.end,
                part.layout.height>0?part.layout.height:size.Height()+part.ops.top+part.ops.bottom);
}
bool get_extents_relative_to(const Widget& relative,int& x,int& y,int& w,int& h) const override {
    auto* peer=dynamic_cast<const Peer251*>(&relative);
    int a[6]={},b[6]={};
    if(!peer || !part.operate(GEOMETRY251,a) || !peer->part251()->operate(GEOMETRY251,b)) return false;
    x=a[0]-b[0];y=a[1]-b[1];w=a[2];h=a[3];return true;
}
void expandAxis251(unsigned axis,bool v) {
    if(bool(part.layout.grow&axis)==v) return;
    if(v) part.layout.grow|=axis;
    else part.layout.grow&=~axis;
    if(part.parent && (part.parent->kind==GRID251 || part.parent->kind==GROUPBOX251))
        model->layoutChanged251();
}
void set_hexpand(bool v) override {expandAxis251(GROW_X251,v);}
void set_vexpand(bool v) override {expandAxis251(GROW_Y251,v);}
void set_margin_start(int v) override {part.ops.start=v;part.operate(APPLY251);}
void set_margin_end(int v) override {part.ops.end=v;part.operate(APPLY251);}
void set_margin_top(int v) override {part.ops.top=v;part.operate(APPLY251);}
void set_margin_bottom(int v) override {part.ops.bottom=v;part.operate(APPLY251);}
int get_margin_start() const override {return part.ops.start;}
int get_margin_end() const override {return part.ops.end;}
void set_accessible_name(const OUString& v) override {part.accessibleName=v;}
void set_accessible_description(const OUString& v) override {part.description=v;}
void set_accessible_relation_labeled_by(weld::Widget* label) override {
    if(!label) {part.labeledBy=nullptr;return;}
    auto* peer=dynamic_cast<Peer251*>(label);
    if(peer) {
        auto* target=peer->part251();
        // Same-form parts outlive the temporary Weld wrappers.
        for(auto& row:model->parts) if(&row==target && target!=&part) {
            part.labeledBy=target;
            return;
        }
    }
    fail251(model->file,part.id,__func__);
}
OUString get_accessible_name() const override {
    if(!part.accessibleName.isEmpty()) return part.accessibleName;
    const auto& source=part.labeledBy?*part.labeledBy:part;
    return source.accessibleName.isEmpty()?strip_mnemonic(source.text):source.accessibleName;
}
OUString get_accessible_description() const override {return part.description;}
OUString get_accessible_id() const override {return part.id;}
void set_buildable_name(const OUString& v) override {part.buildable=v;}
OUString get_buildable_name() const override {return part.buildable.isEmpty()?part.id:part.buildable;}
void set_help_id(const OUString& id) override {part.help=id;}
OUString get_help_id() const override {return part.help;}
void set_tooltip_text(const OUString& text) override {
    if(part.tip==text) return;
    part.tip=text;
    part.tipBytes.clear();
    FormModel251::setTip251(part);
    if(part.ops.handle && !part.operate(TOOLTIP251)) fail251(model->file,part.id,__func__);
}
OUString get_tooltip_text() const override {return part.tip;}
void set_cursor_data(void* data) override {part.cursorData=data;}
OUString strip_mnemonic(const OUString& v) const override {return v.replaceFirst("~","");}
OUString escape_ui_str(const OUString& v) const override {return v.replaceAll("~","~~");}
ScopedVclPtr<VirtualDevice> create_virtual_device() const override {
    return VclPtr<VirtualDevice>::Create(*Application::GetDefaultDevice(),DeviceFormat::WITH_ALPHA);
}
OutputDevice& metrics251() const {
    return model->parent?*model->parent->GetOutDev():*Application::GetDefaultDevice();
}
Size get_pixel_size(const OUString& text) const override {return model->measure251(part,text);}
float get_approximate_digit_width() const override {
    return std::max(1.f,float(model->measure251(part,u"0123456789"_ustr).Width())/10);
}
int get_text_height() const override {return model->measure251(part,OUString()).Height();}
vcl::Font get_font() override {return part.style && part.style->font?*part.style->font:metrics251().GetFont();}
bool get_direction() const override {return part.rtl;}
void set_direction(bool rtl) override {
    if(rtl) fail251(model->file,part.id,__func__);
    part.rtl=rtl;
}
css::uno::Reference<css::datatransfer::clipboard::XClipboard> get_clipboard() const override {
    return GetSystemClipboard();
}
void set_background() override {applyBackground251(PANEL_BG251);}
css::uno::Reference<css::datatransfer::dnd::XDropTarget> get_drop_target() override {
    using Target=css::datatransfer::dnd::XDropTarget;
    using Create=Target* (*)(void**);
    model->materialize251(part);
    if(!part.dropTarget.is()) {
        auto create=reinterpret_cast<Create>(FormModel251::drop_targetHook251());
        if(!create) fail251(model->file,part.id,__func__);
        part.dropTarget=css::uno::Reference<Target>(create(&part.ops.target),SAL_NO_ACQUIRE);
        if(!part.dropTarget.is()) fail251(model->file,part.id,__func__);
    }
    if(part.ops.handle && !part.operate(ATTACHDROP251)) fail251(model->file,part.id,__func__);
    return part.dropTarget;
}
