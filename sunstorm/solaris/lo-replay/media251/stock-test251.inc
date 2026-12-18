// Private integration fixture. Only included by the test build.
if (rUIFile.endsWith(u"/querysavedialog.ui") && std::getenv("SST251_STOCK_TEST")) {
    static bool tested=false;
    if(!tested) {
        tested=true;
        struct Case { OUString file,id; int expected; };
        for(const auto& test : {
              Case{u"modules/swriter/ui/querycontinueenddialog.ui"_ustr,u"QueryContinueEndDialog"_ustr,RET_NO},
              Case{u"cui/ui/querysavelistdialog.ui"_ustr,u"AskSaveList"_ustr,RET_CANCEL},
              Case{u"vcl/ui/errornoprinterdialog.ui"_ustr,u"ErrorNoPrinterDialog"_ustr,RET_OK}}) {
            auto b=weld::tryNative251(pParentWidget,rUIRoot,test.file);
            if(!b) {
                std::fprintf(stderr,"stock251 rejected %s\n",OUStringToOString(test.id,RTL_TEXTENCODING_UTF8).getStr());
                continue;
            }
            auto prompt=b->weld_message_dialog(test.id);
            const int res=prompt->run();
            std::fprintf(stderr,"stock251 %s result=%d expected=%d\n",
                OUStringToOString(test.id,RTL_TEXTENCODING_UTF8).getStr(),res,test.expected);
        }
    }
}
