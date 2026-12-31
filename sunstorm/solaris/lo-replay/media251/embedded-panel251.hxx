// SPDX-License-Identifier: MPL-2.0
// The editor allocates the clipping window. Motif owns all controls inside
// it. Wait until the builder's caller has installed signals and canvas
// handlers before creating widgets. Subsequent changes share one resize task.
class PanelHost251 final : public SystemChildWindow {
    std::weak_ptr<FormModel251> form;
    Idle layoutTask{"Motif embedded panel layout"};
    Size preferred{1,1};
    Size allocated;
    static void layout251(void* data,Timer*) {
        VclPtr<PanelHost251> host(static_cast<PanelHost251*>(data));
        auto model=host->form.lock();
        if(!model || !model->inlinePanel || host->isDisposed()) return;
        if(model->panelFailed) fail251(model->file,model->dialogId,"embedded control callback");
        host->mount(*model);
    }
    static void finishPanel251(void* data,int result) {
        auto& model=*static_cast<FormModel251*>(data);
        auto keep=model.inlineOwner.lock();
        if(!keep || !model.inlinePanel) return;
        // drain_form251 preserved the current caret and scroll positions.
        model.endPanel251();
        model.panelFailed=result!=REMOUNT251;
        model.queuePanel251();
    }
    void allocate(FormModel251& model) {
        auto size=GetOutputSizePixel();
        if(!model.window.session || size==allocated || size.Width()<1 || size.Height()<1) return;
        auto& v=model.window;
        v.width=size.Width();v.height=size.Height();
        if(!v.invoke || !v.invoke(v.session,WSIZE251))
            fail251(model.file,model.dialogId,"panel size");
        allocated=size;
    }
    void mount(FormModel251& model) {
        if(!GetSystemData() || !GetParentWindowHandle())
            fail251(model.file,model.dialogId,"panel parent");
        if(model.running) {
            auto& v=model.window;
            if(!v.invoke || !v.invoke(v.session,WREMEMBER251))
                fail251(model.file,model.dialogId,"panel input state");
            model.endPanel251();
        }
        auto* root=model.find(model.dialogId);
        if(!root) fail251(model.file,model.dialogId,"panel root");
        if(!root->visible || root->detached) {
            Hide();
            return;
        }
        auto begin=FormModel251::beginForm251();
        if(!begin || !model.prepare()) fail251(model.file,model.dialogId,"panel layout");
        model.drop=begin(GetParentWindowHandle(),model.caption.getStr(),model.items.data(),
            model.fields,model.items.size(),model.def,model.cancel,FormModel251::change,
            &model,finishPanel251,model.layout.data());
        if(!model.drop) fail251(model.file,model.dialogId,"panel mount");
        model.running=true;
        Size natural(model.window.width,model.window.height);
        allocated=natural;
        allocate(model);
        if(natural!=preferred) {
            preferred=natural;
            queue_resize();
        }
        Show();
    }
public:
    PanelHost251(vcl::Window* parent,const std::shared_ptr<FormModel251>& model)
        :SystemChildWindow(parent,0),form(model) {
        set_hexpand(true);set_vexpand(true);
        layoutTask.SetPriority(TaskPriority::RESIZE);
        layoutTask.SetInvokeHandler(LINK_NONMEMBER(this,layout251));
    }
    void schedule() {if(!isDisposed() && !layoutTask.IsActive()) layoutTask.Start();}
    Size GetOptimalSize() const override {return preferred;}
    void Resize() override {
        SystemChildWindow::Resize();
        if(auto model=form.lock()) allocate(*model);
    }
    ~PanelHost251() override {disposeOnce();}
    void dispose() override {
        layoutTask.Stop();
        layoutTask.ClearInvokeHandler();
        if(auto model=form.lock()) model->endPanel251();
        form.reset();
        SystemChildWindow::dispose();
    }
};
void FormModel251::queuePanel251() {
    if(strip) static_cast<PanelHost251*>(strip.get())->schedule();
}
static void attachPanel251(const std::shared_ptr<FormModel251>& model) {
    auto panel=VclPtr<PanelHost251>::Create(model->parent.get(),model);
    model->strip=panel;
    model->inlineOwner=model;
    model->inlinePanel=true;
    model->interimHost=false;
    panel->schedule();
}
