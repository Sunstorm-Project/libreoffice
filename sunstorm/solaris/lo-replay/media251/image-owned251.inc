void refreshImage251() {
    part.dirtyState=true;
    if(!part.ops.handle) return; // prepared when the native label is mounted
    if(!part.prepareImage251() || !part.operate(ICON251))
        fail251(model->file,part.id,__func__);
}
void set_from_icon_name(const OUString& name) override {
    auto& s=*part.surface;
    s.bitmap=Bitmap();s.name=name;s.callbacks.symbol=0;
    refreshImage251();
}
void set_image(VirtualDevice* source) override {
    part.surface->update(source?source->GetBitmap(Point(),source->GetOutputSize()):Bitmap());
    refreshImage251();
}
void set_image(const css::uno::Reference<css::graphic::XGraphic>& image) override {
    part.surface->update(image.is()?::Image(image).GetBitmap():Bitmap());
    refreshImage251();
}
void draw(OutputDevice& output,const Point& pos,const Size& pixels) override {
    if(pixels.Width()<=0 || pixels.Height()<=0) return;
    auto& surface=*part.surface;
    if(!surface.name.isEmpty() && surface.bitmap.IsEmpty() && !surface.prepare(part.layout))
        fail251(model->file,part.id,__func__);
    if(surface.callbacks.symbol) {
#include "symbol-masks251.inc"
        auto side=std::min(pixels.Width(),pixels.Height());
        const auto& mask=marks[surface.callbacks.symbol-1];
        auto origin=output.LogicToPixel(pos);
        origin.AdjustX((pixels.Width()-side)/2);
        origin.AdjustY((pixels.Height()-side)/2);
        for(int y=0;y<12;++y) for(int x=0;x<12;++x) {
            if(!(mask[y] & (1u<<x))) continue;
            for(auto j=y*side/12;j<(y+1)*side/12;++j)
                for(auto i=x*side/12;i<(x+1)*side/12;++i)
                    output.DrawPixel(output.PixelToLogic(origin+Point(i,j)),output.GetTextColor());
        }
        return;
    }
    if(!surface.bitmap.IsEmpty())
        output.DrawBitmap(pos,output.PixelToLogic(pixels),surface.bitmap);
}
