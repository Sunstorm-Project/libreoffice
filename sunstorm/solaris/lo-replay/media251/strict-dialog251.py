"""The graphical port uses Weld for dialogs. Reject legacy calls before any modal state is entered."""
from pathlib import Path
src=Path('/src/vcl/source/window/dialog.cxx').read_text()
key='bool Dialog::ImplStartExecute(bool async)\n{'
assert src.count(key)==1
src=src.replace(key,'''#include "strict251.hxx"
'''+key+'''
    if (!Application::IsHeadlessModeEnabled() && !comphelper::LibreOfficeKit::isActive())
        weld::fail251(GetHelpId(),get_id(),"legacy Dialog::ImplStartExecute");''')
Path('strict-dialog251.cxx').write_text(src)
