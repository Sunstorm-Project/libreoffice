void set_uri(const OUString& uri) override {{part.uri=uri;part.dirtyState=true;}}
OUString get_uri() const override {return part.uri;}
void changed251(Part251& p) override {
    if(&p!=&part || signal_activate_link() || p.uri.isEmpty()) return;
    try {
        auto shell=css::system::SystemShellExecute::create(comphelper::getProcessComponentContext());
        shell->execute(p.uri,OUString(),css::system::SystemShellExecuteFlags::URIS_ONLY);
    } catch(const css::uno::Exception& e) {
        std::shared_ptr<MessageDialog> error(Application::CreateMessageDialog(
            nullptr,VclMessageType::Error,VclButtonsType::Ok,e.Message));
        error->set_title(p.text);
        error->runAsync(error,[](sal_Int32){});
    }
}

