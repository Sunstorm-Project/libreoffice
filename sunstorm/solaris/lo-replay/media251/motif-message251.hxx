#include <vcl/stdtext.hxx>
#include <vcl/weld/MessageDialog.hxx>
#include "form251.h"
#include <vcl/weld/Paned.hxx>
#include <vcl/sysdata.hxx>
#include <vcl/svapp.hxx>
#include <comphelper/lok.hxx>
#include <dlfcn.h>
#include <osl/thread.h>
#include <vcl/weld/EntryTreeView.hxx>
#include <vcl/weld/SizeGroup.hxx>
#include <vcl/weld/FormattedSpinButton.hxx>
#include <vcl/weld/Calendar.hxx>
#include <vcl/weld/Spinner.hxx>
#include <vcl/weld/LevelBar.hxx>
#include <vcl/weld/Scrollbar.hxx>
#include <vcl/weld/ProgressBar.hxx>
#include <vcl/weld/Scale.hxx>
namespace weld {
namespace {
struct Prompt251 {
    OUString title,labels[3];
    int ids[3],count=0,def=-1,kind=0;
    bool standard(VclMessageType type,VclButtonsType layout,const OUString&) {
        title=GetStandardMessageDialogText(type);
        kind=type==VclMessageType::Warning?1:type==VclMessageType::Question?2:
             type==VclMessageType::Error?3:type==VclMessageType::Info?4:0;
        auto add=[this](int response,StandardButtonType label) {
            ids[count]=response;
            labels[count++]=GetStandardText(label);
        };
        // Match MessageDialog::create_message_area including conservative defaults.
        switch(layout) {
            case VclButtonsType::NONE: return true;
            case VclButtonsType::Ok: add(RET_OK,StandardButtonType::OK); break;
            case VclButtonsType::Cancel: add(RET_CANCEL,StandardButtonType::Cancel); break;
            case VclButtonsType::Close: add(RET_CLOSE,StandardButtonType::Close); break;
            case VclButtonsType::YesNo:
                add(RET_YES,StandardButtonType::Yes);
                add(RET_NO,StandardButtonType::No);
                break;
            case VclButtonsType::OkCancel:
                add(RET_OK,StandardButtonType::OK);
                add(RET_CANCEL,StandardButtonType::Cancel);
                break;
            default: return false;
        }
        def=count-1;
        return true;
    }
};
}
}
