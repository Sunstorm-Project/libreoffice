rtl::Reference<TransferDataContainer> dragData251;
sal_uInt8 dragActions251=0;
void enable_drag_source(rtl::Reference<TransferDataContainer>& data,sal_uInt8 actions) override {
    dragData251=data;dragActions251=actions;
    part.ops.dragOwner=actions && data.is()?this:nullptr;
    part.ops.drag=[](void* p,int x,int y,int button)->int {
        try {return static_cast<@CLASS@*>(p)->beginDrag251(x,y,button);}
        catch(...) {std::fprintf(stderr,"Motif drag start failed\n");return 0;}
    };
    if(part.ops.handle && !part.operate(DRAGBIND251)) fail251(model->file,part.id,__func__);
}
int beginDrag251(int x,int y,int button) {
    auto token=life251();
    auto keep=model;
    @ALLOW@
    if(token.expired() || !dragData251.is() || !dragActions251) return 0;
    using Source=css::datatransfer::dnd::XDragSource;
    using Create=Source* (*)();
    auto* lib=FormModel251::plugin();
    auto create=lib?reinterpret_cast<Create>(dlsym(lib,"sst251_drag_source_v1")):nullptr;
    if(!create) fail251(model->file,part.id,__func__);
    auto target=get_drop_target();
    css::uno::Reference<Source> source(create(),SAL_NO_ACQUIRE);
    if(!source.is()) return 0;
    auto payload=dragData251;
    sal_Int8 actions=dragActions251;
    rtl::Reference<DragListener251> listener=new DragListener251(payload.get(),@TREE@,token);
    if(!listener->claim()) return 0;
    css::datatransfer::dnd::DragGestureEvent gesture;
    gesture.DragOriginX=x;gesture.DragOriginY=y;
    gesture.DragAction=(actions&1)?1:(actions&2)?2:4;
    gesture.DragSource=source;
    css::awt::MouseEvent mouse;
    mouse.X=x;mouse.Y=y;mouse.Buttons=button==2?4:1;
    gesture.Event<<=mouse;
    if(!part.operate(DRAGRELEASE251)) return 0;
    SolarMutexReleaser release;
    source->startDrag(gesture,actions,0,0,payload.get(),listener.get());
    return 1;
}
