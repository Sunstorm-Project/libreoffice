body.append(P('adjustment-owned251.inc').read_text())
if k!='Scrollbar':
    for idx,axis in enumerate('hv'):
        if k=='TextView' and idx==0: continue
        for bit,(name,field) in enumerate([('value','value'),('upper','upper'),('page_size','page'),('step_increment','step'),('page_increment','jump')]):
            if bit<3:
                body.append(f'int {axis}adjustment_get_{name}() const override {{return readAxis251({idx},&adjustment251::{field});}}')
            if k!='TextView' or not bit:
                body.append(f'void {axis}adjustment_set_{name}(int v) override {{writeAxis251({idx},&adjustment251::{field},v,{1<<bit});}}')
if k=='TextView':
    body.append("""bool can_move_cursor_with_up() const override {
        int pos=get_position();
        return editState251().anchor!=pos || (pos>0 && part.text.lastIndexOf('\\n',std::min(pos,int(part.text.getLength())))>=0);
    }
    bool can_move_cursor_with_down() const override {
        int pos=get_position();
        return editState251().anchor!=pos || part.text.indexOf('\\n',std::min(pos,int(part.text.getLength())))>=0;
    }""")
else:
    axis='int(part.rangeState251().vertical)' if k=='Scrollbar' else '1'
    body.append(f'int get_scroll_thickness() const override {{return readAxis251({axis},&adjustment251::thickness);}}')
    body.append(f'void set_scroll_thickness(int v) override {{writeAxis251({axis},&adjustment251::thickness,std::clamp(v,1,32767),32);'+('writeAxis251(0,&adjustment251::thickness,std::clamp(v,1,32767),32);' if k=='ScrolledWindow' else '')+'}')
if k=='Scrollbar':
    body.append('''ScrollType get_scroll_type() const override {
        switch(part.rangeState251().reason) {
            case 1:return ScrollType::LineUp;
            case 2:return ScrollType::LineDown;
            case 3:return ScrollType::PageUp;
            case 4:return ScrollType::PageDown;
            case 5:return ScrollType::Drag;
            default:return ScrollType::DontKnow;
        }
    }
    void set_scroll_swap_arrows(bool swap) override {
        part.rangeState251().reverse=swap;
        part.dirtyState=true;
        int direction=swap;
        if(part.ops.handle && !part.operate(SCROLLDIR251,&direction)) fail251(model->file,part.id,__func__);
    }''')
if k=='ScrolledWindow':
    body.append('''void customize_scrollbars(const Color&,const Color&,const Color&) override {
        // UI colors belong to the desktop. Apply the containing CDE resources.
        for(int i=0;i<2;++i) {
            axis251(i).mask|=64;
            if(part.ops.handle && !part.operate(WRITEAXIS251,&i)) fail251(model->file,part.id,__func__);
        }
    }''')
