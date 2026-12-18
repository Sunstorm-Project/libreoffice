"""Inject the async form hook after VCL has established modal ownership."""
from pathlib import Path
p=Path('dialog251.cxx')
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('struct DialogImpl\n{','''#include "form251.h"
#include <vcl/stdtext.hxx>
#include <vcl/toolkit/edit.hxx>
#include <vcl/toolkit/lstbox.hxx>
#include <vcl/toolkit/fmtfield.hxx>
#include <rtl/strbuf.hxx>
#include <dlfcn.h>
#include <osl/thread.h>
#include <vcl/sysdata.hxx>
struct DialogImpl
{
    std::shared_ptr<void> activeForm251;''')
edit('    void disposeAndClear()\n    {','    void disposeAndClear()\n    {\n        activeForm251.reset();')
edit('    // FIXME: no layouting, workaround some clipping issues\n    ImplAdjustNWFSizes();','''    bool presented251=false;
    if (async && bModal && !bKitActive && !Application::IsHeadlessModeEnabled()
        && std::getenv("SST251_ASYNC_FORM") && std::getenv("SST251_MOTIF")
        && (!dynamic_cast<MessageDialog*>(this) || std::getenv("SST251_NATIVE_WELD"))) {
        auto begin251=[&]()->int {
            constexpr bool async251=true;
#include "form-common251.inc"
#include "form251.inc"
#include "message-run251.inc"
        };
        presented251=begin251()==1;
        if (std::getenv("SST251_DIALOG_TRACE"))
            fprintf(stderr,"dialog251 async %s\\n",presented251?"Motif":"VCL");
    }
    if (!presented251) ImplAdjustNWFSizes();''')
edit('    Show(true, showFlags);','    if (!presented251) Show(true, showFlags);')
edit('    // do not let this object be destroyed from underneath us\n    VclPtr<vcl::Window> xWindow = this;', '''    // The owner callback may immediately start another dialog.
    VclPtr<vcl::Window> xWindow = this;
    mpDialogImpl->activeForm251.reset();''')
edit('    materialize251(this);\n    setDeferredProperties();','    if (!async || !std::getenv("SST251_NATIVE_WELD")) materialize251(this);\n    setDeferredProperties();')
edit('    if (!presented251) ImplAdjustNWFSizes();','    if (!presented251) { materialize251(this); ImplAdjustNWFSizes(); }')
p.write_text(s)
