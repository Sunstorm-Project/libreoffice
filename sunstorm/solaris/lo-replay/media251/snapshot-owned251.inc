void draw(OutputDevice& output,const Point& pos,const Size& size) override {
    if(size.Width()<=0 || size.Height()<=0) return;
    Snapshot251 request{output,pos,size};
    if(!part.ops.snapshot || !part.ops.snapshot(part.ops.handle,&request,Snapshot251::paint))
        fail251(model->file,part.id,__func__);
}
