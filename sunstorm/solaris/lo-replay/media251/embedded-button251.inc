void syncStrip251(bool resize) {
    if(!part.stripIcon) return;
    if(!model->strip) {
        auto host=VclPtr<StripHost251>::Create(model->parent.get(),*model);
        model->strip=host;
        host->Show();
    }
    auto* host=static_cast<StripHost251*>(model->strip.get());
    if(resize) host->queue_resize();
    host->refresh();
}
void bindStrip251() {
    if(!part.stripIcon) return;
    part.stripEvent={this,[](void* key,int what,int x,int y,int button,int state) {
        static_cast<OwnedButton251*>(key)->stripInput251(what,x,y,button,state);
    }};
    syncStrip251(true);
}
void stripInput251(int what,int x,int y,int button,int state) {
    auto hold=model;
    if(what==3) {auto fn=part.click;if(fn) fn();return;}
    sal_uInt16 mods=(state&1?KEY_SHIFT:0)|(state&4?KEY_MOD1:0)|(state&8?KEY_MOD2:0);
    MouseEvent e(Point(x,y),1,MouseEventModifiers::NONE,button==3?MOUSE_RIGHT:MOUSE_LEFT,mods);
    if(what==1) signal_mouse_press(e);else signal_mouse_release(e);
}
