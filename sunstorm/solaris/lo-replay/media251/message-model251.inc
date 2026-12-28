    Part251* message=nullptr;
    Part251* messageArea=nullptr;
    Part251* secondary=nullptr;
    void initMessage(Part251& top,const OUString& text,const OUString& detail,int kind) {
        messageArea=&parts.emplace_back();
        messageArea->type=u"GtkBox"_ustr;
        messageArea->logicalParent=&top;
        message=&parts.emplace_back();
        message->kind=MESSAGE251;message->length=kind;
        message->logicalParent=messageArea;
        message->text=text;
        secondary=&parts.emplace_back();
        secondary->kind=MESSAGE251;secondary->length=-1;
        secondary->logicalParent=messageArea;
        secondary->text=detail;secondary->visible=!detail.isEmpty();
    }
    void addStandard(Part251& top,const Prompt251& stock) {
        for(int i=0;i<stock.count;++i) {
            auto& button=parts.emplace_back();
            button.logicalParent=&top;
            button.type=u"GtkButton"_ustr;button.kind=ACTION251;
            button.response=stock.ids[i];button.text=stock.labels[i];
            button.id=u"response-"_ustr+OUString::number(button.response);
            if(i==stock.def) defaultId=button.response;
        }
    }
    bool parseMessage(Part251& top,MotifNode251& node,bool custom) {
        const auto& p=node.props;
        if(property251(p,u"use-markup"_ustr)==u"True" || property251(p,u"secondary-use-markup"_ustr)==u"True") return false;
        auto type=property251(p,u"message-type"_ustr);
        initMessage(top,property251(p,u"text"_ustr),property251(p,u"secondary-text"_ustr),
            type==u"warning"?1:type==u"question"?2:type==u"error"?3:type==u"info"?4:0);
        auto layout=property251(p,u"buttons"_ustr);
        if(layout.isEmpty() || layout==u"none") return true;
        if(custom) return false;
        VclButtonsType mode;
        if(layout==u"yes-no") mode=VclButtonsType::YesNo;
        else if(layout==u"ok-cancel") mode=VclButtonsType::OkCancel;
        else if(layout==u"ok") mode=VclButtonsType::Ok;
        else if(layout==u"close") mode=VclButtonsType::Close;
        else if(layout==u"cancel") mode=VclButtonsType::Cancel;
        else return false;
        Prompt251 stock;
        if(!stock.standard(VclMessageType::Other,mode,message->text)) return false;
        addStandard(top,stock);
        return true;
    }
