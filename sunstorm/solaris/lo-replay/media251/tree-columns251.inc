Columns251& columns251() const {
    if(!part.columns) part.columns=std::make_unique<Columns251>();
    return *part.columns;
}
Column251& column251ref(int col) {
    part.invalidateOptions251();
    return columns251().at(col);
}
OUString cellText251(int row,int col) const {
    if(col<=0) return part.options[row].m_sItem;
    if(!part.tree) return {};
    const auto& cells=part.tree->nodes[row].cells;
    return cells && col<int(cells->size())?(*cells)[col].text:OUString();
}
Hierarchy251::Cell& cell251(int row,int col) {
    column251ref(col);
    auto& cells=hierarchy251().nodes[row].cells;
    if(!cells) cells=std::make_shared<std::vector<Hierarchy251::Cell>>();
    if(col>=int(cells->size())) cells->resize(col+1);
    return (*cells)[col];
}
void set_column_title(int col,const OUString& title) override {column251ref(col).title=title;}
OUString get_column_title(int col) const override {return columns251().at(col).title;}
void set_column_visible(int col,bool visible) override {column251ref(col).visible=visible;}
bool get_column_visible(int col) const override {return columns251().at(col).visible;}
void set_sort_indicator(TriState state,int col) override {column251ref(col).indicator=state;}
TriState get_sort_indicator(int col) const override {return columns251().at(col).indicator;}
void set_centered_column(int col) override {column251ref(col).align=int(TxtAlign::Center);}
void set_text_align(const TreeIter& it,TxtAlign align,int col) override {
    cell251(checkRow251(it),std::max(0,col)).align=int(align);
}
void set_column_fixed_widths(const std::vector<int>& widths) override {
    for(size_t i=0;i<widths.size();++i) column251ref(i).width=std::max(0,widths[i]);
}
int get_column_width(int col) const override {
    if(part.columns) {
        auto& spec=part.columns->at(col);
        if(!spec.visible) return 0;
        if(spec.width>0) return spec.width;
        if(col<int(part.columns->wire.size()) && part.columns->wire[col].measured>0)
            return part.columns->wire[col].measured;
    } else if(col==0) {
        int args[6]={};
        if(part.operate(GEOMETRY251,args)) return args[2];
        if(part.layout.width>0) return part.layout.width;
    }
    int width=part.columns?get_pixel_size(part.columns->at(col).title).Width()+16:0;
    for(int i=0;i<int(keys.size());++i)
        width=std::max(width,int(get_pixel_size(cellText251(i,col)).Width())+8);
    return width;
}
void columns_autosize() override {
    auto& cols=columns251();
    cols.at(0);
    for(auto& col:cols.specs) col.width=0;
    for(auto& c:cols.wire) c.measured=0;
    part.invalidateOptions251();
}
