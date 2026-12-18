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
        if(i>=0 && i<int(part.pages.size())) {part.layout.value=i;part.dirtyState=true;}
    }
    void set_current_page(const OUString& id) override {set_current_page(get_page_index(id));}
    int get_n_pages() const override {return int(part.pages.size());}
    void set_show_tabs(bool v) override {
        {part.layout.hidden=!v;part.dirtyState=true;}
    }
    void set_tab_label_text(const OUString& id,const OUString& text) override {
        int i=get_page_index(id);
        if(i>=0) {part.pages[i]->text=text;part.pages[i]->dirtyText=true;}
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
    body.append("""int get_position() const override {return part.layout.value;}
    void set_position(int v) override {{part.layout.value=v;part.dirtyState=true;}}""")
elif k=='Expander':
    body.append("""bool get_expanded() const override {return part.active;}
    void set_expanded(bool v) override {{part.active=v;part.dirtyState=true;}}
    void changed251(Part251& v) override {if(&v==&part) signal_expanded();}
""")
elif k=='ScrolledWindow':
    for axis in 'hv':
        body.append(f"""void set_{axis}policy(VclPolicyType policy) override {{
            if(model->stripView==&part) {{
                part.policies[{int(axis=='v')}]=policy;
                if(model->strip) static_cast<StripHost251*>(model->strip.get())->refresh();
            }}
            else if(policy==VclPolicyType::NEVER) fail251(model->file,part.id,__func__);
            else {{part.layout.value=policy==VclPolicyType::ALWAYS;part.dirtyState=true;}}
        }}
        VclPolicyType get_{axis}policy() const override {{
            if(model->stripView==&part) return part.policies[{int(axis=='v')}];
            return part.layout.value?VclPolicyType::ALWAYS:VclPolicyType::AUTOMATIC;
        }}""")
