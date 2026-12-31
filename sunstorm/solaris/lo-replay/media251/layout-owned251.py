if k=='Notebook':
    body.append(P("notebook-pages251.inc").read_text())
    body.append("""
    mutable std::map<OUString,std::unique_ptr<Container>> views;
    int get_current_page() const override {return part.layout.value;}
    int get_page_index(const OUString& id) const override {
        for(size_t i=0;i<part.pages.size();++i) if(part.pages[i]->tab==id) return int(i);
        return -1;
    }
    OUString get_page_ident(int i) const override {
        return i>=0 && i<int(part.pages.size())?part.pages[i]->tab:OUString();
    }
    OUString get_current_page_ident() const override {return get_page_ident(get_current_page());}
    void set_current_page(int i) override {
        if(i<0 || i>=int(part.pages.size()) || i==part.layout.value) return;
        part.layout.value=i;part.dirtyState=true;
        if(!part.ops.handle) return;
        if(model->panelsChanged || std::any_of(part.pages.begin(),part.pages.end(),
            [](Part251* page){return !page->content.expired();})) {
            model->requestMount251();
        } else if(!part.operate(BOOKSELECT251,&i)) fail251(model->file,part.id,__func__);
    }
    void set_current_page(const OUString& id) override {set_current_page(get_page_index(id));}
    int get_n_pages() const override {return int(part.pages.size());}
    void set_show_tabs(bool v) override {
        if(part.layout.hidden==!v) return;
        part.layout.hidden=!v;part.dirtyState=true;
        if(part.ops.handle) model->requestMount251();
    }
    void set_tab_label_text(const OUString& id,const OUString& text) override {
        int i=get_page_index(id);
        if(i<0) return;
        auto& page=*part.pages[i];
        if(page.text==text) return;
        page.text=text;page.dirtyText=true;
        if(page.ops.handle && !part.layout.hidden && !model->panelsChanged) {
            OString bytes;
            if(!FormModel251::encode(text,bytes)) fail251(model->file,part.id,__func__);
            tablabel251 arg{bytes.getStr()};
            if(!page.operate(TABLABEL251,reinterpret_cast<int*>(&arg)))
                fail251(model->file,part.id,__func__);
        }
    }
    OUString get_tab_label_text(const OUString& id) const override {
        int i=get_page_index(id);
        return i<0?OUString():part.pages[i]->text;
    }
    Container* get_page(const OUString& id) const override {
        int i=get_page_index(id);
        if(i<0) return nullptr;
        auto& view=views[id];
        if(!view) view=std::make_unique<OwnedContainer251>(model,*part.pages[i]);
        return view.get();
    }
    void changed251(Part251& p) override {
        if(&p!=&part || p.requested<0) return;
        int i=p.requested;p.requested=-1;
        if(i==get_current_page()) return;
        if(m_aLeavePageHdl.IsSet() && !m_aLeavePageHdl.Call(get_current_page_ident())) return;
        set_current_page(i);
        m_aEnterPageHdl.Call(get_current_page_ident());
    }
    """)
elif k=='Paned':
    body.append("""int get_position() const override {
        int pos=part.layout.value;
        if(part.ops.handle && !part.operate(READSPLIT251,&pos))
            fail251(model->file,part.id,__func__);
        return pos;
    }
    void set_position(int v) override {
        if(part.ops.handle && !part.operate(WRITESPLIT251,&v))
            fail251(model->file,part.id,__func__);
        part.layout.value=v;part.dirtyState=true;
    }""")
elif k=='Expander':
    body.append("""bool get_expanded() const override {return part.active;}
    void set_expanded(bool v) override {
        if(part.active==v) return;
        part.active=v;part.dirtyState=true;
        int expanded=v;
        if(part.ops.handle && !part.operate(EXPANDED251,&expanded))
            fail251(model->file,part.id,__func__);
    }
    void changed251(Part251& v) override {if(&v==&part) signal_expanded();}
""")
elif k=='ScrolledWindow':
    body.append("""void changed251(Part251& p) override {
        if(&p!=&part) return;
        if(p.scrollingAxis==1) signal_vadjustment_value_changed();
        else if(p.scrollingAxis==0) signal_hadjustment_value_changed();
    }
    void configureAxis251(int axis,int value,int upper,int step,int jump,int page) {
        auto& a=axis251(axis);
        a.value=value;a.upper=upper;a.step=step;a.jump=jump;a.page=page;
        a.mask|=31;
        if(model->stripView==&part && model->strip) static_cast<StripHost251*>(model->strip.get())->refresh();
        if(part.ops.handle && !part.operate(WRITEAXIS251,&axis)) fail251(model->file,part.id,__func__);
    }""")
    for i,axis in enumerate('hv'):
        body.append(f"""void {axis}adjustment_configure(int v,int upper,int step,int jump,int page) override {{
            configureAxis251({i},v,upper,step,jump,page);
        }}
        void set_{axis}policy(VclPolicyType policy) override {{
            if(part.policies[{i}]==policy) return;
            part.policies[{i}]=policy;
            part.packPolicies251();
            part.dirtyState=true;
            if(model->stripView==&part) {{
                if(model->strip) static_cast<StripHost251*>(model->strip.get())->refresh();
            }} else if(part.ops.handle && !part.operate(VIEWPOLICY251,&part.layout.count))
                fail251(model->file,part.id,__func__);
        }}
        VclPolicyType get_{axis}policy() const override {{return part.policies[{i}];}}""")
