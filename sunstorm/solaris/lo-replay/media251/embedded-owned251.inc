VclPtr<ScrollHost251> scrollHost;
static void scrollEvent251(void* key,int value,int reason) {
    SolarMutexGuard guard;
    auto* self=static_cast<OwnedScrollbar251*>(key);
    auto keep=self->model;
    self->part.rangeState251().value=value;
    self->part.rangeState251().reason=reason;
    self->signal_adjustment_value_changed();
}
void syncScroll251() {
    if(!model->interimHost) return;
    auto& axis=axis251(int(part.rangeState251().vertical));
    if(!axis.thickness) axis.thickness=std::max(8,int(Application::GetSettings().GetStyleSettings().GetScrollBarSize()));
    if(!scrollHost && part.visible)
        scrollHost=VclPtr<ScrollHost251>::Create(model->parent.get(),part,this,scrollEvent251,axis.thickness);
    if(scrollHost) scrollHost->update(axis.thickness);
}
