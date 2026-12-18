Style251& style251state() const {
    if(!part.style) {
        part.style=std::make_unique<Style251>();
        part.ops.style=&part.style->native;
    }
    return *part.style;
}
void applyStyle251() {
    if(part.ops.handle && !part.operate(STYLE251)) fail251(model->file,part.id,__func__);
}
void requestFont251(const vcl::Font& font,bool mono) {
    auto& s=style251state();
    auto family=font.GetFamilyName().getToken(0,';');
    auto base=metrics251().GetFont();
    s.mono=mono;
    s.font=std::make_unique<vcl::Font>(font);
    if(!mono && font==base) {
        s.pattern.clear();s.native.pattern=nullptr;
    } else {
        bool fixed=mono || font.GetPitch()==PITCH_FIXED;
        bool desktop=!fixed && (family.isEmpty() || family==base.GetFamilyName());
        if(fixed) family=u"fixed"_ustr;
        if(!desktop && (family.indexOf('-')>=0 || family.indexOf('*')>=0 || family.indexOf('?')>=0 ||
           family.getLength()>100)) fail251(model->file,part.id,__func__);
        OUString pattern=(desktop?u"@"_ustr:u"-*-"_ustr+family)+(font.GetWeight()>=WEIGHT_BOLD?u"-bold-"_ustr:u"-medium-"_ustr)
            +(font.GetItalic()==ITALIC_NONE?u"r"_ustr:u"o"_ustr)+u"-normal-*-*-"_ustr
            +OUString::number(std::clamp<int>(font.GetFontSize().Height(),1,200)*10)
            +u"-*-*-*-*-iso8859-1"_ustr;
        if(!FormModel251::encode(pattern,s.pattern)) fail251(model->file,part.id,__func__);
        s.native.pattern=s.pattern.getStr();
    }
    applyStyle251();
}
void set_font(const vcl::Font& font) override {requestFont251(font,style251state().mono);}
