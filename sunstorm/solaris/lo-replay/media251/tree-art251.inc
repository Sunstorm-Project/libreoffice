void set_image(const TreeIter& it,VirtualDevice& dev,int col) override {
    rowImage251(checkRow251(it),col,{},dev.GetBitmap(Point(),dev.GetOutputSize()));
}
void set_image(const TreeIter& it,const OUString& name,int col) override {
    rowImage251(checkRow251(it),col,name,{});
}
void set_image(const TreeIter& it,const css::uno::Reference<css::graphic::XGraphic>& graphic,int col) override {
    rowImage251(checkRow251(it),col,{},graphic.is()?::Image(graphic).GetBitmap():Bitmap());
}
void set_text_emphasis(const TreeIter& it,bool on,int col) override {
    auto& d=decoration251(checkRow251(it));
    if(col<0) {d.bold=on;d.overrides.clear();return;}
    if(on==d.bold) d.overrides.erase(col);else d.overrides[col]=on;
}
bool get_text_emphasis(const TreeIter& it,int col) const override {
    int i=checkRow251(it);
    if(!part.tree || !part.tree->nodes[i].decor) return false;
    return part.tree->nodes[i].decor->emphasis(col);
}
void set_font_color(const TreeIter& it,const Color& color) override {
    auto& d=decoration251(checkRow251(it));
    d.rgb=color==COL_AUTO || color.IsTransparent()?-1:
        (int(color.GetRed())<<16)|(int(color.GetGreen())<<8)|int(color.GetBlue());
}
void set_column_custom_renderer(int col,bool on) override {
    auto& spec=column251ref(col);
    spec.render={};
    if(!on) return;
    if(!m_aRenderHdl.IsSet() || !m_aGetSizeHdl.IsSet()) fail251(model->file,part.id,__func__);
    hierarchy251().decorated=true;
    auto token=life251();
    spec.render=[this,token](const OUString& id,int width,int height,bool selected)->Bitmap {
        if(token.expired()) return {};
        ScopedVclPtrInstance<VirtualDevice> device;
        auto preferred=signal_custom_get_size(*device,id);
        if(token.expired()) return {};
        Size size(std::clamp<tools::Long>(preferred.Width(),1,width),
                  std::clamp<tools::Long>(preferred.Height(),1,height));
        if(!device->SetOutputSizePixel(size)) return {};
        signal_custom_render(*device,tools::Rectangle(Point(),size),selected,id);
        return device->GetBitmap(Point(),size);
    };
}
