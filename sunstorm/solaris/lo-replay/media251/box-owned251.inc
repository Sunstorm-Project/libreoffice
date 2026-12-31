void reorder_child(weld::Widget* widget,int position) override {
    if(!widget) fail251(model->file,part.id,__func__);
    auto* item=&child251(*widget);
    auto list=model->children251(part);
    auto original=list;
    list.erase(std::remove(list.begin(),list.end(),item),list.end());
    if(position<0 || size_t(position)>list.size()) position=list.size();
    list.insert(list.begin()+position,item);
    if(list==original) return;
    for(auto* row:list) row->order=model->nextOrder++;
    model->layoutChanged251();
}
void sort_native_button_order() override {
    auto list=model->children251(part);
    auto original=list;
    auto rank=[](const Part251* p) {
        switch(p->response) {
            case RET_OK: case RET_YES:return 0;
            case RET_CANCEL: case RET_CLOSE: case RET_NO:return 2;
            case RET_HELP:return 3;
            default:return 1;
        }
    };
    std::stable_sort(list.begin(),list.end(),[&](auto* a,auto* b){return rank(a)<rank(b);});
    if(list==original) return;
    for(auto* row:list) row->order=model->nextOrder++;
    model->layoutChanged251();
}
