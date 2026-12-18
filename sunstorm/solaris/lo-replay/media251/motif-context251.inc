sal_uInt16 PopupMenu::ImplExecute(const VclPtr<vcl::Window>& parent,const tools::Rectangle& rect,
                                  FloatWinPopupFlags,Menu* from,bool)
{
    if(!parent || parent->isDisposed() || !GetItemCount()) return 0;
    if(from || vcl::IsInPopupMenuExecute()) {
        std::fprintf(stderr,"Motif: nested standalone popup unsupported\n");
        return 0;
    }
    using Hook=int(*)(PopupMenu*,unsigned long,int,int,bool(*)(const Menu*,sal_uInt16),VclPtr<Menu>*);
    static void* module=dlopen("libvclplug_genlo.so",RTLD_LAZY);
    static Hook hook=module?reinterpret_cast<Hook>(dlsym(module,"sst251_context_v1")):nullptr;
    if(!hook || !parent->GetSystemData()) {
        std::fprintf(stderr,"Motif: context menu plugin or X11 window unavailable\n");
        return 0;
    }
    VclPtr<PopupMenu> hold(this);
    pStartedFrom=nullptr;
    nSelectedId=0;
    sSelectedIdent.clear();
    bCanceled=false;
    auto flags=GetMenuFlags();
    Activate();
    if(isDisposed()) return 0;
    SetMenuFlags(flags);
    VclPtr<Menu> selected;
    int id=0;
    if(!bCanceled && !bKilled && !parent->isDisposed() && parent->GetSystemData() && ImplGetVisibleItemCount()) {
        auto origin=parent->OutputToScreenPixel(rect.BottomLeft());
        auto& app=ImplGetSVData()->maAppData;
        app.mpActivePopupMenu=this;
        id=hook(this,parent->GetSystemData()->GetWindowHandle(parent->ImplGetFrame()),
                origin.X(),origin.Y(),[](const Menu* m,sal_uInt16 i){auto visible=&PopupMenu::ImplIsVisible;return (m->*visible)(i);},&selected);
        app.mpActivePopupMenu=nullptr;
    }
    if(!isDisposed()) Deactivate();
    if(id<0) std::fprintf(stderr,"Motif: context menu could not be posted\n");
    if(isDisposed() || parent->isDisposed()) return 0;
    if(id>0 && selected && !selected->isDisposed() && selected->IsItemEnabled(id)) {
        SetSelectedEntry(id);
        if(selected.get()==this) ImplSelect();
        else HandleMenuCommandEvent(selected,id);
    }
    ImplClosePopupToolBox(parent);
    if(!isDisposed()) ImplFlushPendingSelect();
    return isDisposed()?0:nSelectedId;
}
