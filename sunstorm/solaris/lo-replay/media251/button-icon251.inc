void updateIcon251(Bitmap image) {
    if(image.IsEmpty()) {
        part.ops.icon=nullptr;
        part.surface.reset();
    } else {
        if(!part.surface) part.surface=std::make_unique<Surface251>();
        part.surface->update(std::move(image));
        layout251 layout{};
        if(!part.surface->prepare(layout)) fail251(model->file,part.id,__func__);
        part.ops.icon=&part.surface->callbacks;
    }
    if(part.ops.handle && !part.operate(ICON251)) fail251(model->file,part.id,__func__);
}
void set_from_icon_name(const OUString& name) override {
    if(name.isEmpty()) {updateIcon251(Bitmap());return;}
    if(Surface251::symbol251(name)) {
        if(!part.surface) part.surface=std::make_unique<Surface251>();
        part.surface->bitmap=Bitmap();
        part.surface->name=name;
        if(!part.surface->prepare(layout251{})) fail251(model->file,part.id,__func__);
        part.ops.icon=&part.surface->callbacks;
        if(part.ops.handle && !part.operate(ICON251)) fail251(model->file,part.id,__func__);
        return;
    }
    auto image=::Image(StockImage::Yes,name).GetBitmap();
    if(image.IsEmpty()) fail251(model->file,part.id,__func__);
    updateIcon251(std::move(image));
}
void set_image(VirtualDevice* device) override {
    updateIcon251(device?device->GetBitmap(Point(),device->GetOutputSize()):Bitmap());
}
void set_image(const css::uno::Reference<css::graphic::XGraphic>& image) override {
    updateIcon251(image.is()?::Image(image).GetBitmap():Bitmap());
}
void set_custom_button(VirtualDevice* device) override {set_image(device);}
