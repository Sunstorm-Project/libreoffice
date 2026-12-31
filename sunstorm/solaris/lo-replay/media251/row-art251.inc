Hierarchy251& itemTree251() {
    if(!part.tree) {
        part.tree=std::make_unique<Hierarchy251>();
        part.tree->expanders=!(part.layout.count&LIST_NO_EXPANDERS251);
        part.tree->nodes.resize(keys.size());
        part.invalidateOptions251();
    }
    return *part.tree;
}
Hierarchy251::Decoration& decoration251(int i) {
    if(i<0 || i>=int(keys.size())) fail251(model->file,part.id,"item index");
    auto& tree=itemTree251();
    auto& node=tree.nodes[i];
    if(!node.decor) node.decor=std::make_shared<Hierarchy251::Decoration>();
    tree.decorated=true;part.invalidateOptions251();
    return *node.decor;
}
void rowImage251(int i,int col,const OUString& name,Bitmap image) {
    auto& d=decoration251(i);
    if(col<=0) col=0;
    else {
        if(!part.columns) part.columns=std::make_unique<Columns251>();
        part.columns->at(col);
    }
    auto it=std::find_if(d.images.begin(),d.images.end(),[col](auto& x){return x.column==col;});
    if(it!=d.images.end()) d.images.erase(it);
    if(!name.isEmpty() || !image.IsEmpty()) d.images.push_back({col,name,std::move(image)});
}
