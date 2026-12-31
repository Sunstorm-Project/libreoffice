void attach251cell(weld::Widget& widget,int axis,int value,bool span) {
    if(value<(span?1:0)) fail251(model->file,part.id,__func__);
    auto& l=child251(widget).layout;
    auto& dest=(span?l.span:l.cell)[axis];
    if(dest==value) return;
    dest=value;
    model->layoutChanged251();
}
void set_child_column_span(weld::Widget& w,int n) override {attach251cell(w,0,n,true);}
void set_child_top_attach(weld::Widget& w,int n) override {attach251cell(w,1,n,false);}
void set_child_left_attach(weld::Widget& w,int n) override {attach251cell(w,0,n,false);}
int get_child_left_attach(weld::Widget& w) const override {return child251(w).layout.cell[0];}
int get_child_top_attach(weld::Widget& w) const override {return child251(w).layout.cell[1];}
