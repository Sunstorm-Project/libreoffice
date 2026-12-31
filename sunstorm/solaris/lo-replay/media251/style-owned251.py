if k in ('Label','Button','MenuButton','ToggleButton','TextView','Entry','ComboBox','SpinButton','FormattedSpinButton'):
    body.append(P('style-owned251.inc').read_text())
if k=='TextView':
    body.append('''void set_monospace(bool on) override {
        auto& s=style251state();auto f=s.font?*s.font:metrics251().GetFont();
        requestFont251(f,on);
    }''')
if k=='ComboBox':
    body.append('void set_entry_font(const vcl::Font& f) override {set_font(f);}')
if k=='Label':
    body.append('''void set_label_type(LabelType role) override {
        auto& s=style251state().native;s.roleSet=1;s.role=int(role);applyStyle251();
    }''')
if k in ('ComboBox','Entry','SpinButton','FormattedSpinButton'):
    prefix='entry_' if k=='ComboBox' else ''
    body.append('''void set_@message_type(EntryMessageType role) override {
        auto& s=style251state().native;s.roleSet=1;s.role=int(role);applyStyle251();
    }
    void set_@placeholder_text(const OUString& text) override {
        auto& s=style251state();
        if(!FormModel251::encode(text,s.placeholder)) fail251(model->file,part.id,__func__);
        s.native.hint=s.placeholder.getStr();applyStyle251();
    }'''.replace('@',prefix))
    if k!='ComboBox':
        body.append('''void set_overwrite_mode(bool on) override {style251state().native.overwrite=on;applyStyle251();}
        bool get_overwrite_mode() const override {return part.style && part.style->native.overwrite;}''')
if k=='ProgressBar':
    body.append('''OUString get_text() const override {return part.text;}
    void set_text(const OUString& value) override {
        if(!part.style) part.style=std::make_unique<Style251>();
        auto& s=*part.style;
        if(!FormModel251::encode(value,s.caption)) fail251(model->file,part.id,__func__);
        part.text=value;s.native.caption=s.caption.getStr();part.ops.style=&s.native;
        if(part.ops.handle && !part.operate(STYLE251)) fail251(model->file,part.id,__func__);
    }''')
if k in ('CheckButton','RadioButton','LinkButton'):
    body.append('''void set_label_wrap(bool wrap) override {
        if(!part.style) part.style=std::make_unique<Style251>();
        part.ops.style=&part.style->native;
        part.ops.style->wrap=wrap;
        if(part.ops.handle) {
            if(wrap) part.operate(STYLE251);
            else part.dirtyText=true;
        }
    }''')
if k=='Label':
    body.append('''void set_mnemonic_widget(Widget* target) override {
        auto* peer=dynamic_cast<Peer251*>(target);
        Part251* selected=nullptr;
        if(peer) for(auto& row:model->parts) if(&row==peer->part251()) selected=&row;
        if(target && !selected) fail251(model->file,part.id,__func__);
        for(auto& row:model->parts) if(row.labeledBy==&part) row.labeledBy=nullptr;
        style251state().native.mnemonic=selected?&selected->ops:nullptr;
        if(selected) selected->labeledBy=&part;
    }''')
if k=='Frame':
    body.append('''OUString get_label() const override {
        return part.frameTitle?part.frameTitle->text:part.text;
    }
    void set_label(const OUString& value) override {
        auto& title=part.frameTitle?*part.frameTitle:part;
        title.text=value;
        title.dirtyText=true;
    }''')
if k in ('Label','Entry','SpinButton','FormattedSpinButton','TextView'):
    body.append('''void set_font_color(const Color& color) override {
        auto& s=style251state().native;
        s.ink=color==COL_AUTO || color.IsTransparent() ? -1 :
            (int(color.GetRed())<<16) | (int(color.GetGreen())<<8) | int(color.GetBlue());
        s.inkSet=1;
        applyStyle251();
    }''')
