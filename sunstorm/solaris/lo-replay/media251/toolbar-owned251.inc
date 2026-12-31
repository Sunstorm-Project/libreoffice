vcl::ImageType get_icon_size() const override {return commands().size;}
void set_icon_size(vcl::ImageType size) override {
    if(commands().size==size) return;
    commands().size=size;
    for(auto& e:commands().entries) if(e.art) e.redraw=true;
    model->commandsChanged251(part);
}
void set_item_accessible_name(int i,const OUString& name) override {
    if(auto* e=commands().at(i)) { e->accessible=name; model->commandsChanged251(part); }
}
void set_item_accessible_name(const OUString& id,const OUString& name) override {
    if(auto* e=commands().find(id)) { e->accessible=name; model->commandsChanged251(part); }
}
void set_item_icon_name(const OUString& id,const OUString& name) override {
    if(auto* e=commands().find(id)) { e->setArt(name,{}); model->commandsChanged251(part); }
}
void set_item_image(const OUString& id,VirtualDevice* device) override {
    if(auto* e=commands().find(id)) { e->setArt({},device?device->GetBitmap(Point(),device->GetOutputSize()):Bitmap()); model->commandsChanged251(part); }
}
void set_item_image(const OUString& id,const css::uno::Reference<css::graphic::XGraphic>& image) override {
    if(auto* e=commands().find(id)) { e->setArt({},image.is()?::Image(image).GetBitmap():Bitmap()); model->commandsChanged251(part); }
}
void set_item_image(int i,const css::uno::Reference<css::graphic::XGraphic>& image) override {
    set_item_image(get_item_ident(i),image);
}
void set_item_image_mirrored(const OUString& id,bool mirror) override {
    if(auto* e=commands().find(id);e && e->mirror!=mirror) {
        e->mirror=mirror;e->redraw=true;model->commandsChanged251(part);
    }
}
sal_uInt16 get_modifier_state() const override {
    int mask=0;
    if(!part.operate(TOOLMOD251,&mask)) return 0;
    return (mask&1?KEY_SHIFT:0)|(mask&4?KEY_MOD1:0)|(mask&8?KEY_MOD2:0)|(mask&64?KEY_MOD3:0);
}
int get_drop_index(const Point& p) const override {
    int xy[2]={int(p.X()),int(p.Y())};
    return part.operate(TOOLDROP251,xy)?xy[0]:-1;
}
