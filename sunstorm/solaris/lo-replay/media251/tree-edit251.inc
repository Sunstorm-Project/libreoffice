std::vector<bool> editColumns251;
unsigned long editingToken251=0;
int editingColumn251=-1;
bool editingEnabled251=false;
void connect_editing(const Link<const TreeIter&,bool>& started,
                     const Link<const IterColText&,bool>& done) override {
    editingEnabled251=started.IsSet() && done.IsSet();
    TreeView::connect_editing(started,done);
}
void set_column_editables(const std::vector<bool>& enabled) override {
    editColumns251=enabled;
    if(!enabled.empty()) column251ref(int(enabled.size())-1);
}
void beginEdit251(const TreeIter& it,int requested) {
    if(!editingEnabled251 || editingToken251) return;
    int row=pos251(it);
    if(row<0 || (part.tree && part.tree->nodes[row].disabled)) return;
    int col=-1;
    int n=part.columns?std::max(1,int(part.columns->specs.size())):1;
    for(int i=0;i<n;++i) {
        if(requested>=0 && requested!=i) continue;
        if(!editColumns251.empty() && (i>=int(editColumns251.size()) || !editColumns251[i])) continue;
        if(part.columns && !part.columns->at(i).visible) continue;
        col=i;break;
    }
    if(col<0) return;
    RowIter stable(*this);
    assign251(stable,row);
    auto token=life251();
    if(!signal_editing_started(stable) || token.expired()) return;
    row=pos251(stable);
    if(row<0) return;
    OString bytes;
    if(!FormModel251::encode(cellText251(row,col),bytes)) fail251(model->file,part.id,__func__);
    int pos=part.tree?part.tree->screen(row):row;
    if(pos<0) return;
    celledit251 request{pos,col,bytes.getStr()};
    if(!part.operate(EDITCELL251,reinterpret_cast<int*>(&request))) fail251(model->file,part.id,__func__);
    editingToken251=stable.token;editingColumn251=col;
}
void start_editing(const TreeIter& it) override {beginEdit251(it,-1);}
void end_editing() override {
    if(editingToken251 && !part.operate(ENDCELL251)) editingToken251=0;
}
void editEvent251(const celledit251& event) override {
    int action=event.row;
    const char* text=event.text;
    if(action>=0) {
        RowIter it(*this);
        int row=action;
        if(part.tree) {
            if(size_t(row)>=part.tree->visible.size()) return;
            row=part.tree->visible[row];
        }
        if(assign251(it,row)) beginEdit251(it,event.col);
        return;
    }
    RowIter stable(*this);
    stable.token=editingToken251;
    editingToken251=0;
    int col=editingColumn251;
    editingColumn251=-1;
    if(action==-2 || !stable.token || pos251(stable)<0) return;
    auto value=OStringToOUString(OString(text),osl_getThreadTextEncoding());
    auto token=life251();
    if(signal_editing_done(IterColText(stable,col,value)) && !token.expired() && pos251(stable)>=0)
        set_text(stable,value,col);
}
