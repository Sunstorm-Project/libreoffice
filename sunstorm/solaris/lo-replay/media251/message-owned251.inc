void set_primary_text(const OUString& v) override {
    if(model->running) fail251(model->file,part.id,__func__);
    model->message->text=v;
}
OUString get_primary_text() const override {return model->message->text;}
void set_secondary_text(const OUString& v) override {
    if(model->running) fail251(model->file,part.id,__func__);
    model->secondary->text=v;
    model->secondary->visible=!v.isEmpty();
}
OUString get_secondary_text() const override {return model->secondary->text;}
std::unique_ptr<Container> weld_message_area() override {
    return std::make_unique<OwnedContainer251>(model,*model->messageArea);
}
std::unique_ptr<Container> weld_content_area() override {
    return std::make_unique<OwnedContainer251>(model,part);
}
