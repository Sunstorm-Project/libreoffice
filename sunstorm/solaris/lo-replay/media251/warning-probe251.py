"""Generate test-only menu startup callback exercising the real X11 error path."""
from pathlib import Path
source = Path('native-panel.cxx').read_text()
marker = '    int height=native_place(shell,parent,x,y,width,menu,tools);'
assert source.count(marker)==1
Path('warning-probe251.cxx').write_text('#include <unx/x11/x11sys.hxx>\n'+source.replace(marker, marker+'''
    static bool tested = false;
    if (!tested) {
        tested = true;
        X11SalSystem().ShowNativeMessageBox(u"LibreOffice - Motif test"_ustr,
            u"Test message from LibreOffice.\\nPress Return to continue."_ustr);
        X11SalSystem().ShowNativeMessageBox(u"LibreOffice - Motif test"_ustr,
            u"Second test message. Close this window to continue."_ustr);
    }'''))
