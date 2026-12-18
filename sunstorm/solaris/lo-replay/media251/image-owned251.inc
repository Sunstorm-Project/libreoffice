void set_from_icon_name(const OUString& name) override {
    part.dirtyState=true;
    if(model->running) part.surface->update(::Image(StockImage::Yes,name).GetBitmap());
    else {part.surface->bitmap=Bitmap();part.surface->name=name;}
}
void set_image(VirtualDevice* source) override {
    part.dirtyState=true;
    part.surface->update(source?source->GetBitmap(Point(),source->GetOutputSize()):Bitmap());
}
void set_image(const css::uno::Reference<css::graphic::XGraphic>& image) override {
    part.dirtyState=true;
    part.surface->update(image.is()?::Image(image).GetBitmap():Bitmap());
}
void draw(OutputDevice& output,const Point& pos,const Size& pixels) override {
    if(pixels.Width()<=0 || pixels.Height()<=0) return;
    auto& surface=*part.surface;
    if(!surface.name.isEmpty() && surface.bitmap.IsEmpty() && !surface.prepare(part.layout))
        fail251(model->file,part.id,__func__);
    if(!surface.bitmap.IsEmpty())
        output.DrawBitmap(pos,output.PixelToLogic(pixels),surface.bitmap);
}
