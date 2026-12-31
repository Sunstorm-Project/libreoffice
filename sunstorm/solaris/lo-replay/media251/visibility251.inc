void set_visibility(bool visible) override {
    if(bool(part.mask)==!visible) return;
    auto& e=editState251();
    applyEdit251(READTEXT251);
    part.mask251(!visible);
    if(!FormModel251::displayText251(part,part.text,part.bytes)) fail251(model->file,part.id,__func__);
    part.dirtyText=false;
    e.value=part.bytes.getStr();
    applyEdit251(MASK251);
    e.value=nullptr;
    applyEdit251(SELECTTEXT251);
}
