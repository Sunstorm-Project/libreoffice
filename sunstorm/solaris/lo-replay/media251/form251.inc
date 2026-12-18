// Only forward complete forms whose controls can be represented.
if (!msg) {
    auto* actions=get_action_area();
    auto* root=get_content_area();
    if (!actions || !root || GetType()==WindowType::MODELESSDIALOG) return fallback251(__FILE__,__LINE__);
    struct Form {
        std::vector<item251> items;
        std::vector<VclPtr<vcl::Window>> windows;
        std::vector<OString> labels;
        // MetricSpinButton emits typographic feet/inch suffixes. Use the
        // C-locale equivalent only in the numeric control's display copy.
        static OUString numericDisplay(const OUString& text) {
            if (text.endsWith(u"\u2033")) return text.replace(0x2033,34);
            if (text.endsWith(u"\u2032")) return text.replace(0x2032,39);
            return text;
        }
        bool spin=false;
        int count=0;
        std::vector<int> ids;
        void append(vcl::Window* w) {
            items.emplace_back();
            windows.emplace_back(w);
            labels.emplace_back();
            ids.push_back(0);
            ++count;
        }
        // Retain one compact text block per list, without per-row widgets.
        bool list(int i, bool initial) {
            auto* box=static_cast<ListBox*>(windows[i].get());
            auto& a=items[i];
            if (box->IsReadOnly() || box->IsMultiSelectionEnabled()
                || box->GetSeparatorPos()!=LISTBOX_ENTRY_NOTFOUND) return false;
            int n=box->GetEntryCount();
            if (!n || (!initial && n!=a.length)) return false;
            int pos=box->GetSelectedEntryPos();
            a.checked=pos==LISTBOX_ENTRY_NOTFOUND ? -1 : pos;
            if (a.checked < -1 || a.checked>=n) return false;
            OStringBuffer rows;
            const char* previous=labels[i].getStr();
            auto enc=osl_getThreadTextEncoding();
            for (int row=0;row<n;++row) {
                if (!!box->GetEntryImage(row)) return false;
                auto label=box->GetEntry(row);
                if (!initial) {
                    OString entry(previous);
                    if (OStringToOUString(entry,enc)!=label) return false;
                    previous+=entry.getLength()+1;
                    continue;
                }
                auto entry=OUStringToOString(label,enc);
                if (entry.indexOf(char(0))>=0 || OStringToOUString(entry,enc)!=label)
                    return false;
                rows.append(entry).append(char(0));
            }
            if (initial) labels[i]=rows.makeStringAndClear();
            a.length=n;
            return true;
        }
        Dialog* owner=nullptr;
        drop251 drop=nullptr;
        ~Form() { if (drop) drop(this); }
    };
    auto storage=std::make_shared<Form>();
    Form& f=*storage;
    f.owner=this;
    auto& ids=f.ids;
    int cancel=-1, def=-1;
    auto collect=[&](auto&& self, vcl::Window* box)->bool {
        for (unsigned j=0;j<box->GetChildCount();++j) {
            // Framed entries sit behind a VCL border window.
            auto* w=box->GetChild(j)->GetWindow(GetWindowType::Client);
            if (!w) return false;
            if (!w->IsVisible() || w==actions) continue;
            if (dynamic_cast<VclBox*>(w) || dynamic_cast<VclGrid*>(w) || dynamic_cast<VclFrame*>(w)) {
                if (!self(self,w)) return false;
                continue;
            }
            int i=f.count;
            f.append(w);
            OUString visible=w->GetText();
            if(typeid(*w)==typeid(FormattedField)) visible=Form::numericDisplay(visible);
            if (std::getenv("SST251_DIALOG_TRACE"))
                fprintf(stderr,"dialog251 control=%s unitAlias=%d\n",typeid(*w).name(),int(visible!=w->GetText()));
            if (!encode(visible,f.labels[i])) return false;
            auto& a=f.items[i];
            if (typeid(*w)==typeid(FixedText)) a.kind=LABEL251;
            else if (typeid(*w)==typeid(Edit) || typeid(*w)==typeid(FormattedField)) {
                auto* e=static_cast<Edit*>(w);
                if (e->IsReadOnly() || e->GetEchoChar()) return false;
                if (typeid(*w)==typeid(FormattedField)) {
                    if (!std::getenv("SST251_SPIN") || !(w->GetStyle() & WB_SPIN) ||
                        !static_cast<FormattedField*>(w)->GetFormatter().TreatingAsNumber()) return false;
                    a.kind=SPIN251;
                    f.spin=true;
                } else a.kind=FIELD251;
                a.length=e->GetMaxTextLen();
                a.select_all=e->GetSelection().Len()==e->GetText().getLength();
            } else if (typeid(*w)==typeid(CheckBox)) {
                auto* c=static_cast<CheckBox*>(w);
                if (c->IsTriStateEnabled()) return false;
                a.kind=CHECK251;
                a.checked=c->IsChecked();
            } else if (typeid(*w)==typeid(ListBox)) {
                a.kind=LIST251;
                if (!f.list(i,true)) return false;
            } else if (typeid(*w)==typeid(RadioButton)) {
                a.kind=RADIO251;
                a.checked=static_cast<RadioButton*>(w)->IsChecked();
            } else return false;
            a.enabled=w->IsEnabled();
            a.text=f.labels[i].getStr();
        }
        return true;
    };
    OString caption;
    if (!collect(collect,root) || !f.count || !encode(GetText(),caption)) return fallback251(__FILE__,__LINE__);
    int fields=f.count;
    for (unsigned j=0;j<actions->GetChildCount();++j) {
        auto* w=actions->GetChild(j);
        if (!w->IsVisible()) continue;
        auto* b=dynamic_cast<PushButton*>(w);
        if (!b || b->GetText().isEmpty()) return fallback251(__FILE__,__LINE__);
        auto found=mpDialogImpl->maResponses.find(b);
        if (found==mpDialogImpl->maResponses.end()) return fallback251(__FILE__,__LINE__);
        if (!async251 && b->GetClickHdl().IsSet() && !(b->GetClickHdl()==LINK(this,Dialog,ResponseHdl))) return fallback251(__FILE__,__LINE__);
        int id=found->second,i=f.count;
        if (id!=RET_OK && id!=RET_CANCEL && id!=RET_CLOSE && id!=RET_HELP) return fallback251(__FILE__,__LINE__);
        f.append(w);
        if (!encode(w->GetText(),f.labels[i])) return fallback251(__FILE__,__LINE__);
        f.items[i]={ACTION251,w->IsEnabled(),0,0,f.labels[i].getStr(),0};
        if (id==RET_CANCEL || id==RET_CLOSE) cancel=i;
        if (id==get_default_response()) def=i;
        ids[i]=id;

    }
    // Publish string pointers only after the last vector growth.
    for (int j=0;j<f.count;++j) f.items[j].text=f.labels[j].getStr();
    if (cancel<0 || !f.items[cancel].enabled) return fallback251(__FILE__,__LINE__);
    change251 sync=[](void* data,int i,const char* value,int state)->int {
        auto& model=*static_cast<Form*>(data);
        VclPtr<Dialog> owner=model.owner;
        if (owner->isDisposed()) return 0;
        // A validation handler can close the form synchronously.
        auto hold=owner->mpDialogImpl->activeForm251;
        auto* w=model.windows[i].get();
        if (w->isDisposed()) return 0;
        if (model.items[i].kind==SPIN251 && !value) {
            auto* spin=static_cast<FormattedField*>(w);
            if (state>0) spin->Up();
            else if (state<0) spin->Down();
            else spin->GetFormatter().Commit();
            if (std::getenv("SST251_DIALOG_TRACE"))
                fprintf(stderr,"dialog251 spin field=%d step=%d\n",i,state);
        } else if (value) {
            auto* edit=static_cast<Edit*>(w);
            auto s=OStringToOUString(OString(value),osl_getThreadTextEncoding());
            if (model.items[i].kind==SPIN251) {
                auto& formatter=static_cast<FormattedField*>(w)->GetFormatter();
                formatter.SetLastSelection(edit->GetSelection());
            }
            edit->SetText(s);
            if (edit->isDisposed() || owner->isDisposed()) return -1;
            if (edit->isDisposed()) return 0;
            edit->Modify();
            if (edit->isDisposed() || (model.items[i].kind!=SPIN251 && edit->GetText()!=s)) return 0;
        } else if (model.items[i].kind==LIST251) {
            if (!model.list(i,false) || state<0 || state>=model.items[i].length) return 0;
            auto* box=static_cast<ListBox*>(w);
            if (state!=model.items[i].checked) {
                box->SelectEntryPos(state);
                if (owner->isDisposed() || (hold && owner->mpDialogImpl->activeForm251!=hold)) return -1;
                if (box->isDisposed() || box->GetSelectedEntryPos()!=state) return 0;
                if (std::getenv("SST251_DIALOG_TRACE"))
                    fprintf(stderr,"dialog251 list row=%d count=%d\n",state,model.items[i].length);
                box->Select();
            }
        } else if (model.items[i].kind==RADIO251) {
            // VCL owns group membership, including siblings in other containers.
            auto* r=static_cast<RadioButton*>(w);
            r->Check(true);
            if (r->isDisposed() || owner->isDisposed()) return -1;
            r->Click();
        } else {
            auto* c=static_cast<CheckBox*>(w);
            c->Check(state);
            if (c->isDisposed()) return 0;
            c->Click();
        }
        if (owner->isDisposed() || (hold && owner->mpDialogImpl->activeForm251!=hold)) return -1;
        for (int j=0;j<model.count;++j) {
            auto* child=model.windows[j].get();
            if (child->isDisposed() || !child->IsVisible()) return 0;
            auto& a=model.items[j];
            a.enabled=child->IsEnabled();
            if (a.kind==LIST251) {
                if (!model.list(j,false)) return 0;
                continue;
            }
            if (a.kind==RADIO251) a.checked=static_cast<RadioButton*>(child)->IsChecked();
            if (a.kind==CHECK251) a.checked=static_cast<CheckBox*>(child)->IsChecked();
            if (j!=i && a.kind==FIELD251 && child->GetText()!=OStringToOUString(model.labels[j],osl_getThreadTextEncoding())) return 0;
            auto visible=a.kind==SPIN251?Form::numericDisplay(child->GetText()):child->GetText();
            model.labels[j]=OUStringToOString(visible,osl_getThreadTextEncoding());
            if (a.kind==SPIN251 && (model.labels[j].indexOf(char(0))>=0 ||
                OStringToOUString(model.labels[j],osl_getThreadTextEncoding())!=visible)) return 0;
            a.text=model.labels[j].getStr();
        }
        return 1;
    };
    using Run=int (*)(unsigned long,const char*,item251*,int,int,int,int,change251,void*);
    static void* plugin=dlopen("libvclplug_genlo.so",RTLD_LAZY);
    if (f.spin && (!plugin || !dlsym(plugin,"sst251_spin_v1"))) return fallback251(__FILE__,__LINE__);
    if (f.spin && std::getenv("SST251_DIALOG_TRACE"))
        fprintf(stderr,"dialog251 spin form fields=%d\n",fields);
    static Run run=plugin?reinterpret_cast<Run>(dlsym(plugin,"sst251_form_v2")):nullptr;
    const auto* parent=GetParent()?GetParent()->GetSystemData():nullptr;
    if constexpr (async251) {
        using Begin=drop251 (*)(unsigned long,const char*,item251*,int,int,int,int,change251,void*,finish251);
        static Begin begin=plugin?reinterpret_cast<Begin>(dlsym(plugin,"sst251_begin_form_v2")):nullptr;
        if (!begin) return fallback251(__FILE__,__LINE__);
        finish251 done=[](void* ptr,int index) {
            auto& model=*static_cast<Form*>(ptr);
            VclPtr<Dialog> owner=model.owner;
            if (owner->isDisposed() || owner->mpDialogImpl->activeForm251.get()!=ptr) return;
            auto hold=owner->mpDialogImpl->activeForm251;
            int id=index>=0 && index<model.count ? model.ids[index] : -1;
            if (std::getenv("SST251_DIALOG_TRACE"))
                fprintf(stderr,"dialog251 async response=%d\n",id);
            if (id>=0 && id!=RET_HELP) {
                auto* button=dynamic_cast<PushButton*>(model.windows[index].get());
                if (!button || button->isDisposed() || !button->IsEnabled()) id=-1;
                else if (button->GetClickHdl().IsSet()
                         && !(button->GetClickHdl()==LINK(owner.get(),Dialog,ResponseHdl))) {
                    // Release the Xt grab before validation can start a nested dialog.
                    // Keep the model alive until the application handler returns.
                    if (model.drop) {
                        model.drop(ptr);
                        model.drop=nullptr;
                    }
                    if (std::getenv("SST251_DIALOG_TRACE"))
                        fprintf(stderr,"dialog251 dispatch custom=%d\n",id);
                    button->Click();
                    if (owner->isDisposed() || owner->mpDialogImpl->activeForm251!=hold) return;
                    // The handler kept the dialog open, possibly with a new control tree.
                    id=-1;
                }
            }
            if (id<0 || id==RET_HELP) {
                owner->mpDialogImpl->activeForm251.reset();
                hold.reset();
                owner->ImplAdjustNWFSizes();
                owner->Show();
                if (id==RET_HELP && !owner->isDisposed()) {
                    auto* help=dynamic_cast<PushButton*>(owner->get_widget_for_response(RET_HELP));
                    if (help) help->Click();
                }
            } else {
                hold.reset();
                owner->EndDialog(id);
            }
        };
        f.drop=begin(parent?parent->GetWindowHandle(nullptr):0,caption.getStr(),f.items.data(),
            fields,f.count,def,cancel,sync,&f,done);
        if (!f.drop) return fallback251(__FILE__,__LINE__);
        mpDialogImpl->activeForm251=storage;
        return 1;
    }
    if (!run) return fallback251(__FILE__,__LINE__);
    int result=run(parent?parent->GetWindowHandle(nullptr):0,caption.getStr(),f.items.data(),
        fields,f.count,def,cancel,sync,&f);
    if (result<fields || result>=f.count) return fallback251(__FILE__,__LINE__);
    if (ids[result]==RET_HELP) {
        static_cast<PushButton*>(f.windows[result].get())->Click();
        return fallback251(__FILE__,__LINE__);
    }
    return ids[result];
}
