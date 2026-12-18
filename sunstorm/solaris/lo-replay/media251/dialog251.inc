// Included in Dialog::Execute so handler identity and response IDs stay private.
if (std::getenv("SST251_MOTIF") && !IsInExecute() && !mpDialogImpl->maEndCtx.isSet()
    && Application::GetDialogCancelMode() == DialogCancelMode::Off
    && !Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())
{
    auto nativeRun = [&]() -> int {
        constexpr bool async251=false;
#include "form-common251.inc"
        setDeferredProperties();
#include "form251.inc"
#include "message-run251.inc"
    };
    int answer=nativeRun();
    if (std::getenv("SST251_DIALOG_TRACE"))
        fprintf(stderr,"dialog251 %s response=%d\n",answer<0?"VCL":"Motif",answer);
    if (answer>=0) return answer;
}
