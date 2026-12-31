void set_primary_text(const OUString& v) override {
    if(model->message->text==v) return;
    model->message->text=v;
    model->layoutChanged251();
}
OUString get_primary_text() const override {return model->message->text;}
void set_secondary_text(const OUString& v) override {
    if(model->secondary->text==v) return;
    model->secondary->text=v;
    model->secondary->visible=!v.isEmpty();
    model->layoutChanged251();
}
OUString get_secondary_text() const override {return model->secondary->text;}
std::unique_ptr<Container> weld_message_area() override {
    return std::make_unique<OwnedContainer251>(model,*model->messageArea);
}
std::unique_ptr<Container> weld_content_area() override {
    return std::make_unique<OwnedContainer251>(model,part);
}
