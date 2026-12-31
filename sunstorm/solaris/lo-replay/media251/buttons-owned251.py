# Shared response handling. Called from owned251.py after class-specific bodies.
if k=='Button':
    body[:]=[frag for frag in body if 'int action251() const' not in frag]
    body.append("""
    int action251() const {return part.response;}
    Button* delegate251() const {return const_cast<OwnedButton251*>(this);}
    bool belongs251(const FormModel251* m) const {return m==model.get();}
    void connect_clicked(const Link<Button&,void>& link) override {
        const bool routed=bool(part.click);
        Button::connect_clicked(link);
        if(link.IsSet()) {
            part.click={this,[](void* key){
                auto& button=*static_cast<OwnedButton251*>(key);
                auto handler=button.m_aClickHdl;
                handler.Call(button);
            }};
        } else part.click.disconnect(this);
        if(routed!=bool(part.click) && part.kind==ACTION251 && part.ops.handle)
            model->layoutChanged251();
    }""")
if k in ('Dialog','Assistant','MessageDialog'):
    body[:]=[frag.replace('hold->wizard && !hold->running','!hold->running') for frag in body]
    body.append("""
    bool is_default_button(const Button* candidate) const override {
        auto* button=dynamic_cast<const OwnedButton251*>(candidate);
        return button && button->belongs251(model.get()) && model->defaultId>=0 &&
            button->action251()==model->defaultId;
    }
    void add_button(const OUString& text,int response,const OUString& help) override {
        auto& p=model->parts.emplace_back();
        p.kind=ACTION251;p.type=u"GtkButton"_ustr;
        p.id=u"response-"_ustr+OUString::number(response);
        p.response=response;p.text=text;p.help=help;
        p.visible=true;p.enabled=true;
        p.logicalParent=&part;
        model->layoutChanged251();
    }""")
if k in ('Dialog','MessageDialog'):
    body.append("""
    std::unique_ptr<Button> weld_button_for_response(int id) override {
        for(auto& p:model->parts)
            if(p.kind==ACTION251 && p.response==id)
                return std::make_unique<OwnedButton251>(model,p);
        return {};
    }
    void change_default_button(Button*,Button* next) override {
        if(!next) {model->setDefault251(-1);return;}
        auto* button=dynamic_cast<OwnedButton251*>(next);
        if(button && button->belongs251(model.get())) model->setDefault251(button->action251());
    }""")
