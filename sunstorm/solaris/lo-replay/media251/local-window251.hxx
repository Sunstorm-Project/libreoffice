static sal_uInt16 localKey251(unsigned long key) {
    sal_uInt16 code=0;
    if(key>='a' && key<='z') code=KEY_A+key-'a';
    else if(key>='A' && key<='Z') code=KEY_A+key-'A';
    else if(key>='0' && key<='9') code=KEY_0+key-'0';
    else if(key>=0xffbe && key<=0xffd7) code=KEY_F1+key-0xffbe;
    else switch(key) {
        case 0x1005ff70:code=KEY_PROPERTIES;break;
        case 0x1005ff72:code=KEY_COPY;break;
        case 0x1005ff73:code=KEY_OPEN;break;
        case 0x1005ff74:code=KEY_PASTE;break;
        case 0x1005ff75:code=KEY_CUT;break;
        case 0xff65:code=KEY_UNDO;break;
        case 0xff66:code=KEY_REPEAT;break;
        case 0xff68:code=KEY_FIND;break;
        case 0xff69:code=KEY_ESCAPE;break;
        case 0xff6a:code=KEY_HELP;break;
        case 0xff08:code=KEY_BACKSPACE;break;
        case 0xff09:code=KEY_TAB;break;
        case 0xff0d:case 0xff8d:code=KEY_RETURN;break;
        case 0xff1b:code=KEY_ESCAPE;break;
        case 0xff50:code=KEY_HOME;break;
        case 0xff51:code=KEY_LEFT;break;
        case 0xff52:code=KEY_UP;break;
        case 0xff53:code=KEY_RIGHT;break;
        case 0xff54:code=KEY_DOWN;break;
        case 0xff55:code=KEY_PAGEUP;break;
        case 0xff56:code=KEY_PAGEDOWN;break;
        case 0xff57:code=KEY_END;break;
        case 0xffff:code=KEY_DELETE;break;
        case 32:code=KEY_SPACE;break;
    }
    return code;
}
// Local component window. No service registration or transport is involved.
class LocalWindow251 final : public cppu::WeakImplHelper<css::awt::XWindow,css::awt::XSystemDependentWindowPeer> {
    using Listener=css::uno::Reference<css::lang::XEventListener>;
    struct Slot {int kind;Listener target;};
    std::vector<Slot> listeners;
    void updateListeners() {
        int mask=0;
        for(auto& slot:listeners) if(slot.kind) mask|=1<<slot.kind;
        if(state.listeners!=mask) {
            state.listeners=mask;
            apply(LOCALLISTEN251);
        }
    }
    void add(int kind,Listener listener) {
        SolarMutexGuard lock;
        if(!listener.is()) return;
        if(state.disposed) {listener->disposing(css::lang::EventObject(source()));return;}
        listeners.push_back({kind,listener});updateListeners();
    }
    void remove(int kind,const Listener& listener) {
        SolarMutexGuard lock;
        auto i=std::find_if(listeners.begin(),listeners.end(),[&](auto& item){return item.kind==kind && item.target==listener;});
        if(i!=listeners.end()) {listeners.erase(i);updateListeners();}
    }
    css::uno::Reference<css::uno::XInterface> source() {
        return static_cast<css::awt::XWindow*>(this);
    }
    void apply(int op) {
        if(state.disposed) throw css::lang::DisposedException();
        if(state.call) state.call(&state,op);
    }
    void event(int kind,int code,int x,int y,int a,int b,int flags) {
        SolarMutexGuard lock;
        auto held=source();
        auto current=listeners;
        for(auto& slot:current) {
            if(state.disposed) break;
            if(slot.kind!=kind) continue;
            try {
                using namespace css::awt;
                if(kind==LOCALWINDOW251) {
                    css::uno::Reference<XWindowListener> handler(slot.target,css::uno::UNO_QUERY_THROW);
                    WindowEvent e;e.Source=held;e.X=x;e.Y=y;e.Width=a;e.Height=b;
                    if(code&1) handler->windowMoved(e);
                    if(code&2) handler->windowResized(e);
                    if(code&4) handler->windowShown(e);
                    if(code&8) handler->windowHidden(e);
                } else if(kind==LOCALFOCUSEVENT251) {
                    css::uno::Reference<XFocusListener> handler(slot.target,css::uno::UNO_QUERY_THROW);
                    css::awt::FocusEvent e;e.Source=held;
                    if(code) handler->focusGained(e);else handler->focusLost(e);
                } else if(kind==LOCALPAINT251) {
                    css::awt::PaintEvent e;e.Source=held;e.Count=code;e.UpdateRect={x,y,a,b};
                    css::uno::Reference<XPaintListener>(slot.target,css::uno::UNO_QUERY_THROW)->windowPaint(e);
                } else {
                    int mods=(flags&1?1:0)|(flags&4?2:0)|(flags&8?4:0)|(flags&64?8:0);
                    if(kind==LOCALKEY251) {
                        css::awt::KeyEvent e;e.Source=held;e.Modifiers=mods;e.KeyChar=b;
                        e.KeyCode=localKey251(a);
                        css::uno::Reference<XKeyListener> handler(slot.target,css::uno::UNO_QUERY_THROW);
                        if(code) handler->keyPressed(e);else handler->keyReleased(e);
                    } else {
                        css::awt::MouseEvent e;e.Source=held;e.Modifiers=mods;e.X=x;e.Y=y;
                        e.Buttons=(flags&256?1:0)|(flags&512?4:0)|(flags&1024?2:0);
                        if(kind==LOCALMOTION251) {
                            css::uno::Reference<XMouseMotionListener> handler(slot.target,css::uno::UNO_QUERY_THROW);
                            if(e.Buttons) handler->mouseDragged(e);else handler->mouseMoved(e);
                        } else {
                            css::uno::Reference<XMouseListener> handler(slot.target,css::uno::UNO_QUERY_THROW);
                            e.Buttons|=a==1?1:a==2?4:a==3?2:0;
                            e.PopupTrigger=a==3;e.ClickCount=a?1:0;
                            if(code==1) handler->mousePressed(e);
                            if(code==2) handler->mouseReleased(e);
                            if(code==3) handler->mouseEntered(e);
                            if(code==4) handler->mouseExited(e);
                        }
                    }
                }
            } catch(const css::uno::Exception&) {SAL_WARN("vcl.motif","local window listener failed");}
        }
    }
public:
    localwindow251 state{};
    explicit LocalWindow251(bool child) {
        state.child=child;state.owner=this;state.enabled=state.visible=1;
        state.notify=[](void* arg,int kind,int code,int x,int y,int a,int b,int flags) {
            try {static_cast<LocalWindow251*>(arg)->event(kind,code,x,y,a,b,flags);}
            catch(...) {SAL_WARN("vcl.motif","window notification failed");}
        };
    }
    void SAL_CALL dispose() override {
        SolarMutexGuard lock;
        if(state.disposed) return;
        state.disposed=1;
        if(state.call) state.call(&state,LOCALDROP251);
        auto old=std::move(listeners);
        css::lang::EventObject e(source());
        for(auto& slot:old) try {slot.target->disposing(e);} catch(const css::uno::Exception&) {}
    }
    void SAL_CALL setPosSize(sal_Int32 x,sal_Int32 y,sal_Int32 w,sal_Int32 h,sal_Int16 mask) override {
        SolarMutexGuard lock;
        if(mask&1) state.x=std::clamp<int>(x,-32768,32767);
        if(mask&2) state.y=std::clamp<int>(y,-32768,32767);
        if(mask&4) state.width=std::clamp<int>(w,1,32767);
        if(mask&8) state.height=std::clamp<int>(h,1,32767);
        state.flags|=mask;apply(LOCALSIZE251);
    }
    css::awt::Rectangle SAL_CALL getPosSize() override {
        SolarMutexGuard lock;apply(LOCALREAD251);
        return {state.x,state.y,state.width,state.height};
    }
    void SAL_CALL setVisible(sal_Bool v) override {SolarMutexGuard lock;state.visible=v;apply(LOCALSHOW251);}
    void SAL_CALL setEnable(sal_Bool v) override {SolarMutexGuard lock;state.enabled=v;apply(LOCALENABLE251);}
    void SAL_CALL setFocus() override {SolarMutexGuard lock;state.focus=1;apply(LOCALFOCUS251);}
    css::uno::Any SAL_CALL getWindowHandle(const css::uno::Sequence<sal_Int8>&,sal_Int16 type) override {
        SolarMutexGuard lock;
        if(type!=css::lang::SystemDependent::SYSTEM_XWINDOW) return {};
        apply(LOCALREAD251);
        if(!state.xid) return {};
        css::awt::SystemDependentXWindow handle;
        handle.WindowHandle=state.xid;handle.DisplayPointer=reinterpret_cast<sal_IntPtr>(state.connection);
        return css::uno::Any(handle);
    }
    void SAL_CALL addEventListener(const css::uno::Reference<css::lang::XEventListener>& v) override {add(0,v);}
    void SAL_CALL removeEventListener(const css::uno::Reference<css::lang::XEventListener>& v) override {remove(0,v);}
    void SAL_CALL addWindowListener(const css::uno::Reference<css::awt::XWindowListener>& v) override {add(1,v);}
    void SAL_CALL removeWindowListener(const css::uno::Reference<css::awt::XWindowListener>& v) override {remove(1,v);}
    void SAL_CALL addFocusListener(const css::uno::Reference<css::awt::XFocusListener>& v) override {add(2,v);}
    void SAL_CALL removeFocusListener(const css::uno::Reference<css::awt::XFocusListener>& v) override {remove(2,v);}
    void SAL_CALL addKeyListener(const css::uno::Reference<css::awt::XKeyListener>& v) override {add(3,v);}
    void SAL_CALL removeKeyListener(const css::uno::Reference<css::awt::XKeyListener>& v) override {remove(3,v);}
    void SAL_CALL addMouseListener(const css::uno::Reference<css::awt::XMouseListener>& v) override {add(4,v);}
    void SAL_CALL removeMouseListener(const css::uno::Reference<css::awt::XMouseListener>& v) override {remove(4,v);}
    void SAL_CALL addMouseMotionListener(const css::uno::Reference<css::awt::XMouseMotionListener>& v) override {add(5,v);}
    void SAL_CALL removeMouseMotionListener(const css::uno::Reference<css::awt::XMouseMotionListener>& v) override {remove(5,v);}
    void SAL_CALL addPaintListener(const css::uno::Reference<css::awt::XPaintListener>& v) override {add(6,v);}
    void SAL_CALL removePaintListener(const css::uno::Reference<css::awt::XPaintListener>& v) override {remove(6,v);}
};
struct WindowSet251 {
    std::vector<rtl::Reference<LocalWindow251>> peers;
    ~WindowSet251() {for(auto& p:peers) p->dispose();}
};
