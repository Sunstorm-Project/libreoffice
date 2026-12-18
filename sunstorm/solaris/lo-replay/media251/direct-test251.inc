// Test-only fixture invoked inside the running office process, before real Save Changes.
if (rUIFile.endsWith(u"/querysavedialog.ui")) {
    static bool tested=false;
    if(!tested) {
        tested=true;
        struct Case { VclButtonsType layout; VclMessageType type; const char* name; bool async; bool yes; };
        for(const auto& test : {
            Case{VclButtonsType::YesNo,VclMessageType::Question,"Default No",false,false},
            Case{VclButtonsType::OkCancel,VclMessageType::Warning,"Default Cancel",false,false},
            Case{VclButtonsType::Close,VclMessageType::Info,"Close",false,false},
            Case{VclButtonsType::Cancel,VclMessageType::Other,"Cancel",false,false},
            Case{VclButtonsType::Ok,VclMessageType::Error,"Error",false,false},
            Case{VclButtonsType::YesNo,VclMessageType::Question,"Override Yes",false,true},
            Case{VclButtonsType::Ok,VclMessageType::Info,"Async OK",true,false},
            Case{VclButtonsType::YesNo,VclMessageType::Question,"Async Escape",true,true}
        }) {
            std::shared_ptr<weld::MessageDialog> box(Application::CreateMessageDialog(
                pParent,test.type,test.layout,OUString::createFromAscii(test.name)));
            if(test.yes) box->set_default_response(RET_YES);
            box->set_secondary_text(u"Solaris dialog test"_ustr);
            int response=-1;
            if(!test.async) response=box->run();
            else {
                static int result; result=-1;
                if(!box->runAsync(box,[](int id){result=id;})) break;
                box.reset();
                while(result<0) Application::Yield();
                response=result;
            }
            std::fprintf(stderr,"direct251 %s result=%d\n",test.name,response);
        }
    }
}
