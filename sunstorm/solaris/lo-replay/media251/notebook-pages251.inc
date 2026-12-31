void indexPages251() {
    part.layout.count=int(part.pages.size());
    for(auto* page:part.pages) page->order=model->nextOrder++;
    part.dirtyState=true;
    if(part.ops.handle) model->requestMount251();
}
void insert_page(const OUString& id,const OUString& label,int pos,const OUString* icon) override {
    if(get_page_index(id)>=0 || id.isEmpty())
        fail251(model->file,part.id,__func__);
    const int count=get_n_pages();
    if(pos<0 || pos>count) pos=count;
    std::unique_ptr<Surface251> art;
    if(icon && !icon->isEmpty()) {
        art=std::make_unique<Surface251>();
        art->name=*icon;
        if(!part.layout.hidden && !art->prepare(layout251{})) fail251(model->file,part.id,__func__);
    }
    // Part addresses are held by Weld peers. Grow the deque only at the end.
    model->parts.emplace_back();
    auto& page=model->parts.back();
    page.kind=PAGE251;
    page.logicalParent=page.parent=&part;
    page.type=u"MotifNotebookPage"_ustr;
    page.id=part.id+u"/"_ustr+id;
    page.tab=id;
    page.text=label;
    page.visible=true;
    page.layout.grow=GROW_X251|GROW_Y251;
    page.layout.vertical=1;
    page.surface=std::move(art);
    if(page.surface && !part.layout.hidden) page.ops.icon=&page.surface->callbacks;
    part.pages.insert(part.pages.begin()+pos,&page);
    if(!count) part.layout.value=0;
    else if(pos<=part.layout.value) ++part.layout.value;
    indexPages251();
}
void remove_page(const OUString& id) override {
    int pos=get_page_index(id);
    if(pos<0) return;
    auto* page=part.pages[pos];
    views.erase(id);
    part.pages.erase(part.pages.begin()+pos);
    if(pos<part.layout.value) --part.layout.value;
    part.layout.value=std::min(part.layout.value,get_n_pages()-1);
    page->detached=true;
    page->visible=false;
    // The old Xt hierarchy borrows this part until its callbacks return.
    if(!page->ops.handle) {page->ops.icon=nullptr;page->surface.reset();}
    page->id.clear();
    page->tab.clear();
    page->text.clear();
    // Never erase from the middle, which invalidates unrelated Part references.
    if(!page->ops.handle && page->type==u"MotifNotebookPage" && page==&model->parts.back() &&
       std::none_of(model->peers.begin(),model->peers.end(),[page](auto* peer){return peer->part251()==page;}) &&
       std::none_of(model->parts.begin(),model->parts.end(),[page](auto& row){
           return row.logicalParent==page || row.parent==page || row.labeledBy==page || row.frameTitle==page;
       })) model->parts.pop_back();
    indexPages251();
}
