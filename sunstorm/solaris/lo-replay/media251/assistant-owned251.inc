std::map<OUString,std::unique_ptr<OwnedContainer251>> pages;
int findPage(const OUString& id) const {
    for(size_t i=0;i<part.pages.size();i++) if(part.pages[i]->id==id) return i;
    return -1;
}
int get_current_page() const override {return part.layout.value;}
int get_n_pages() const override {return int(part.pages.size());}
OUString get_page_ident(int index) const override {
    return index>=0 && index<int(part.pages.size())?part.pages[index]->id:OUString();
}
OUString get_current_page_ident() const override {return get_page_ident(get_current_page());}
OUString get_page_title(const OUString& id) const override {
    int i=findPage(id);return i<0?OUString():part.pages[i]->text;
}
void do_set_current_page(int i) override {
    if(i>=0 && i<int(part.pages.size())) part.layout.value=i;
}
void do_set_current_page(const OUString& id) override {
    do_set_current_page(findPage(id));
}
void do_set_page_index(const OUString& id,int target) override {
    int index=findPage(id);
    if(index<0 || target<0 || target>=get_n_pages()) return;
    auto current=get_current_page_ident();
    auto* page=part.pages[index];
    part.pages.erase(part.pages.begin()+index);
    part.pages.insert(part.pages.begin()+target,page);
    do_set_current_page(current);
}
void do_set_page_title(const OUString& id,const OUString& title) override {
    int i=findPage(id);if(i>=0) part.pages[i]->text=title;
}
void do_set_page_sensitive(const OUString& id,bool v) override {
    int i=findPage(id);if(i>=0) part.pages[i]->enabled=v;
}
Container* append_page(const OUString& id) override {
    auto& view=pages[id];
    if(!view) {
        auto& p=model->parts.emplace_back();
        p.id=id;p.type=u"WizardPage"_ustr;p.parent=&part;
        part.pages.push_back(&p);
        view=std::make_unique<OwnedContainer251>(model,p);
    }
    return view.get();
}
std::unique_ptr<Button> weld_button_for_response(int id) override {
    for(auto& p:model->parts) if(p.kind==ACTION251 && p.response==id)
        return std::make_unique<OwnedButton251>(model,p);
    return {};
}
void change_default_button(Button* oldButton,Button* newButton) override {
    auto* b=dynamic_cast<OwnedButton251*>(newButton);

    if(b) {model->defaultId=b->action251();return;}
    if(!newButton) model->defaultId=-1;else fail251(model->file,part.id,__func__);
}
void set_page_side_help_id(const OUString& id) override {
    part.help=id;
}
void set_page_side_image(const OUString& image) override {
    if(!image.isEmpty()) fail251(model->file,part.id,__func__);
}

