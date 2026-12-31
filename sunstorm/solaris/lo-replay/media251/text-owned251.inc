edit251& editState251() const {
    if(!part.edit) {
        part.edit=std::make_unique<edit251>();
        part.ops.edit=part.edit.get();
        part.edit->columns=part.kind==SPIN251?16:36;
        part.edit->limit=part.length;
        part.edit->editable=!(part.kind==MULTILINE251 && part.active);
    }
    return *part.edit;
}
void applyEdit251(int op) const {
    if(part.ops.handle && !part.operate(op)) fail251(model->file,part.id,__func__);
}
// TextWidget's default clipboard path reads get_text(), which holds
// the original value even when the Motif field contains only masks.
void copy_clipboard() override {if(!part.mask) applyEdit251(COPY251);}
void cut_clipboard() override {if(!part.mask && get_editable()) applyEdit251(CUT251);}
void paste_clipboard() override {if(get_editable()) applyEdit251(PASTE251);}
void set_alignment(TxtAlign align) override {
    editState251().align=int(align);
    applyEdit251(ALIGNFIELD251);
}
void do_select_region(int a,int b) override {
    auto& e=editState251();
    int n=part.text.getLength();
    e.anchor=a<0?n:std::min(n,a); e.cursor=b<0?n:std::min(n,b);
    e.positioned=1;
    part.select=false;
    applyEdit251(SELECTTEXT251);
}
void do_set_position(int pos) override {do_select_region(pos,pos);}
int get_position() const override {
    auto& e=editState251();applyEdit251(READTEXT251);return e.cursor;
}
bool get_selection_bounds(int& start,int& end) override {
    auto& e=editState251();applyEdit251(READTEXT251);
    start=std::min(e.anchor,e.cursor);end=std::max(e.anchor,e.cursor);
    return start!=end;
}
void do_replace_selection(const OUString& value) override {
    int start,end;
    get_selection_bounds(start,end);
    int n=part.text.getLength();
    start=std::clamp(start,0,n);end=std::clamp(end,start,n);
    int count=value.getLength();
    if(part.length>0) count=std::min(count,std::max(0,part.length-(n-end+start)));
    do_set_text(part.text.replaceAt(start,end-start,value.copy(0,count)));
    do_set_position(start+count);
}
void set_editable(bool v) override {
    editState251().editable=v;
    if(part.kind==MULTILINE251) part.active=!v;
    applyEdit251(EDITCONFIG251);
}
bool get_editable() const override {return editState251().editable;}
void set_max_length(int v) override {
    editState251().limit=part.length=std::max(0,v);
    applyEdit251(EDITCONFIG251);
}
void writeText251(const OUString& value) {
    auto& e=editState251();
    // Keep the display bytes alive for the native form, including when
    // a formatter runs outside the current Xt change notification.
    if(!FormModel251::displayText251(part,value,part.bytes))
        fail251(model->file,part.id,"do_set_text encoding");
    part.text=value;part.dirtyText=false;
    e.value=part.bytes.getStr();
    if(part.ops.handle && !part.operate(WRITETEXT251)) {
        e.value=nullptr;fail251(model->file,part.id,"do_set_text native write");
    }
    e.value=nullptr;
}
void do_set_text(const OUString& v) override {
    writeText251(part.length>0 && v.getLength()>part.length?v.copy(0,part.length):v);
    do_set_position(0);
}
