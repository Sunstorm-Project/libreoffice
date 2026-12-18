        auto* area = msg->get_message_area();
        auto* content = get_content_area();
        auto* buttons = get_action_area();
        auto* deferred=dynamic_cast<DeferredMessage251*>(area);
        const bool pending=deferred && deferred->pending();
        if (!area || !buttons || !content || area->GetChildCount()!=(pending?0:2)) return fallback251(__FILE__,__LINE__);
        for (unsigned i=0; i<content->GetChildCount(); ++i) {
            auto* child=content->GetChild(i);
            if (child!=buttons && child!=area->GetParent() && child->IsVisible()) return fallback251(__FILE__,__LINE__);
        }
        OUString body=msg->get_primary_text();
        if (!msg->get_secondary_text().isEmpty()) body+="\n\n"+msg->get_secondary_text();
        OString title, text, labels[3];
        if (body.isEmpty() || !encode(GetText(),title)) return fallback251(__FILE__,__LINE__);
        // In the Solaris C locale use an ASCII list marker for display only.
        // Preserve the original string and all non-list characters.
        if (!encode(body,text) && !encode(body.replaceAll(u"\n\u2022 "_ustr,u"\n* "_ustr),text))
            return fallback251(__FILE__,__LINE__);
        int ids[3], count=0, def=-1, cancel=-1;
        const char* names[3];
        for (unsigned i=0; i<buttons->GetChildCount(); ++i) {
            auto* child=buttons->GetChild(i);
            if (!child->IsVisible()) continue;
            auto* b=dynamic_cast<PushButton*>(child);
            if (!b || !b->IsEnabled() || count==3) return fallback251(__FILE__,__LINE__);
            if (b->GetClickHdl().IsSet() && !(b->GetClickHdl()==LINK(this,Dialog,ResponseHdl))) return fallback251(__FILE__,__LINE__);
            auto found=mpDialogImpl->maResponses.find(b);
            if (found==mpDialogImpl->maResponses.end()) return fallback251(__FILE__,__LINE__);
            int id=found->second;
            if (id<0 || id==RET_HELP || get_widget_for_response(id)!=b) return fallback251(__FILE__,__LINE__);
            if (b->GetText().isEmpty() || !encode(b->GetText(),labels[count])) return fallback251(__FILE__,__LINE__);
            if (id==get_default_response()) def=count;
            if (id==RET_CANCEL || id==RET_CLOSE) cancel=count;
            names[count]=labels[count].getStr();
            ids[count++]=id;
        }
        if (count==1 && ids[0]==RET_OK) cancel=0;
        if (cancel<0 && count==2 && ((ids[0]==RET_YES && ids[1]==RET_NO)
            || (ids[1]==RET_YES && ids[0]==RET_NO))) cancel=ids[0]==RET_NO?0:1;
        if (cancel<0) return fallback251(__FILE__,__LINE__);
        const auto* data=GetParent()?GetParent()->GetSystemData():nullptr;
        using Show=int (*)(unsigned long,const char*,const char*,int,int,const char**,int,int);
        static void* plugin=dlopen("libvclplug_genlo.so",RTLD_LAZY);
        static Show show=plugin?reinterpret_cast<Show>(dlsym(plugin,"sst251_prompt")):nullptr;
        if (!show) return fallback251(__FILE__,__LINE__);
        int kind=deferred?deferred->motifKind():0;
        auto* grid=area->GetParent();
        for (unsigned i=0;!deferred && i<grid->GetChildCount();++i) {
            auto* image=dynamic_cast<FixedImage*>(grid->GetChild(i));
            if (!image || !image->IsVisible()) continue;
            auto& icon=image->GetImage();
            if (icon==GetStandardWarningBoxImage()) kind=1;
            else if (icon==GetStandardQueryBoxImage()) kind=2;
            else if (icon==GetStandardErrorBoxImage()) kind=3;
            else if (icon==GetStandardInfoBoxImage()) kind=4;
        }
        if (std::getenv("SST251_DIALOG_TRACE"))
            fprintf(stderr,"dialog251 body=%s kind=%d\n",pending?"deferred":"built",kind);
        if constexpr (async251) {
            struct Pending {
                VclPtr<Dialog> owner;
                int responses[3],count;
                drop251 drop=nullptr;
                ~Pending(){ if(drop) drop(this); }
            };
            using Begin=drop251 (*)(unsigned long,const char*,const char*,int,int,const char**,int,int,void*,finish251);
            static Begin begin=reinterpret_cast<Begin>(dlsym(plugin,"sst251_begin_prompt"));
            if(!begin) return fallback251(__FILE__,__LINE__);
            auto session=std::make_shared<Pending>();
            session->owner=this;
            session->count=count;
            for(int i=0;i<count;i++) session->responses[i]=ids[i];
            finish251 done=[](void* ptr,int index) {
                auto& state=*static_cast<Pending*>(ptr);
                VclPtr<Dialog> owner=state.owner;
                if(owner->isDisposed() || owner->mpDialogImpl->activeForm251.get()!=ptr) return;
                int id=index>=0 && index<state.count?state.responses[index]:-1;
                auto* button=id>=0?owner->get_widget_for_response(id):nullptr;
                if(!button || button->isDisposed() || !button->IsEnabled() || !button->IsVisible()) {
                    owner->mpDialogImpl->activeForm251.reset();
                    materialize251(owner.get());
                    owner->ImplAdjustNWFSizes();
                    owner->Show();
                    return;
                }
                if(std::getenv("SST251_DIALOG_TRACE"))
                    fprintf(stderr,"dialog251 async prompt response=%d\n",id);
                owner->EndDialog(id);
            };
            session->drop=begin(data?data->GetWindowHandle(nullptr):0,title.getStr(),text.getStr(),
                                kind,count,names,def,cancel,session.get(),done);
            if(!session->drop) return fallback251(__FILE__,__LINE__);
            mpDialogImpl->activeForm251=session;
            return 1;
        }
        int result=show(data?data->GetWindowHandle(nullptr):0,title.getStr(),text.getStr(),
            kind,count,names,def,cancel);
        return result>=0 && result<count ? ids[result] : -1;
