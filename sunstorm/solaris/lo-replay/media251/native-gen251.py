from pathlib import Path
import runpy
import sys
m=Path.cwd()
only = len(sys.argv)==3 and sys.argv[1]=='--display'
if not only and len(sys.argv)!=1:
    raise SystemExit('usage: native-gen251.py [--display SALDISP_CXX]')
source = Path(sys.argv[2]) if only else m/'gen251/saldisp.cxx'
s=runpy.run_path(str(Path(__file__).with_name('display-colors251.py')))['transform'](source.read_text())
marker='SalX11Display::~SalX11Display()\n{'
assert s.count(marker)==1
s=s.replace(marker,'''extern "C" {
int native_pending(int,void*);
int native_dispatch(int,void*);
int native_start();
int native_keyboard(unsigned long,void*);
void native_stop();
static int uiFD=-1;
int native_register() {
    if(uiFD>=0) return 1;
    auto *lib=GetX11SalData()->GetLib();
    if(!lib) return 0;
    int fd=native_start();
    if(fd<=0 || fd>=128) { native_stop(); return 0; }
    lib->Insert(fd,nullptr,native_pending,native_pending,native_dispatch);
    uiFD=fd;
    return 1;
}
}
'''+marker+'''
    if(uiFD>=0) {
        pXLib_->Remove(uiFD);
        uiFD=-1;
        native_stop();
    }''')
# Run after XIM filtering and resolve both the frame and shell window.
marker='            pFrame->Dispatch( pEvent );'
assert s.count(marker)==2
s=s.replace(marker,"""            if(uiFD>=0 && pEvent->type==KeyPress &&
                !(pEvent->xkey.state & (ControlMask|ShiftMask|Mod4Mask)) &&
                ((pEvent->xkey.state & Mod1Mask) || XLookupKeysym(&pEvent->xkey,0)==XK_F10) &&
                (native_keyboard(pFrame->GetWindow(),&pEvent->xkey) ||
                    (pFrame->GetShellWindow()!=pFrame->GetWindow() &&
                     native_keyboard(pFrame->GetShellWindow(),&pEvent->xkey)))) return;
"""+marker,1)
marker='    *pUnmodifiedKeySym  = XKeycodeToKeysym( GetDisplay(), pEvent->keycode, 0);'
assert s.count(marker)==1
s='#include "sunkeys251.h"\n'+s.replace(marker,marker+'''
    if (nKeySym == XK_Cancel || (nKeySym >= XK_L1 && nKeySym <= XK_L10)) {
        KeySym label=XLookupKeysym(pEvent,2);
        nKeySym=sun251_key(nKeySym,label);
        *pUnmodifiedKeySym=sun251_key(*pUnmodifiedKeySym,label);
    }''')
Path('native-saldisp.cxx').write_text(s)
if only:
    sys.exit(0)
old=Path('gen251/objects.list').read_text()
a=str(m/'gen251/saldisp.o')
assert old.count(a)==1
Path('native-gen.list').write_text(old.replace(a,str(m/'native-saldisp.o'))+'\n'+str(m/'native-panel.o')+'\n'+str(m/'native-widget.o')+'\n'+str(m/'native-drop251.o')+'\n')
frame=Path('/src/vcl/unx/generic/window/salframe.cxx').read_text()
marker='void X11SalFrame::UpdateSettings( AllSettings& rSettings )'
assert frame.count(marker)==1
frame=frame.replace(marker,'''extern "C" int native_register();
extern "C" int native_palette(unsigned*);
'''+marker)
marker='    aStyleSettings.SetMenuBarTextColor( COL_BLACK );'
assert frame.count(marker)==1
frame=frame.replace(marker,marker+'''
    unsigned role[7];
    if(DefaultDepth(GetXDisplay(),m_nXScreen.getXScreen())==8 &&
       native_register() && native_palette(role)) {
        unsigned bg=role[0],fg=role[1];
        aStyleSettings.SetWindowColor(Color(bg));
        aStyleSettings.SetWindowTextColor(Color(fg));
        aStyleSettings.SetLabelTextColor(Color(fg));
        aStyleSettings.SetRadioCheckTextColor(Color(fg));
        aStyleSettings.SetLightColor(Color(role[2]));
        aStyleSettings.SetShadowColor(Color(role[3]));
        aStyleSettings.SetAccentColor(Color(role[4]));
        aStyleSettings.SetFieldColor(Color(role[5]));
        aStyleSettings.SetFieldTextColor(Color(role[6]));
        aStyleSettings.SetMenuColor(Color(bg));
        aStyleSettings.SetMenuTextColor(Color(fg));
        aStyleSettings.SetSystemColorsLoaded(true);
        aStyleSettings.SetWorkspaceColor(Color(bg));
        aStyleSettings.SetFaceColor(Color(bg));
        aStyleSettings.SetDialogColor(Color(bg));
        aStyleSettings.SetDialogTextColor(Color(fg));
        aStyleSettings.SetButtonTextColor(Color(fg));
        aStyleSettings.SetMenuBarColor(Color(bg));
        aStyleSettings.SetMenuBarTextColor(Color(fg));
    }''')
Path('native-salframe.cxx').write_text(frame)
objects=Path('native-gen.list')
old=objects.read_text()
a='/tmp/check/workdir/CxxObject/vcl/unx/generic/window/salframe.o'
assert old.count(a)==1
objects.write_text(old.replace(a,str(m/'native-salframe.o')))
system = Path('/src/vcl/unx/x11/x11sys.cxx').read_text()
marker = 'void X11SalSystem::ShowNativeMessageBox'
assert system.count(marker) == 1
system = system.replace(marker, '''extern "C" int native_register();
extern "C" int native_warning251(const char*, const char*);
''' + marker)
anchor = '    std::unique_ptr<weld::MessageDialog> xWarn'
assert system.count(anchor) == 1
first=system.index(anchor)
last=system.index('    xWarn->run();',first)+len('    xWarn->run();')
system='#include <cstdio>\n#include <osl/thread.h>\n'+system[:first]+r'''    const auto encoding = osl_getThreadTextEncoding();
    const auto title = OUStringToOString(rTitle, encoding);
    const auto body = OUStringToOString(rMessage, encoding);
    if (title.indexOf(char(0)) < 0 && body.indexOf(char(0)) < 0 &&
        OStringToOUString(title, encoding) == rTitle &&
        OStringToOUString(body, encoding) == rMessage &&
        native_register() && native_warning251(title.getStr(), body.getStr()))
        return;
    const auto warningTitle=OUStringToOString(rTitle, RTL_TEXTENCODING_UTF8);
    const auto warningBody=OUStringToOString(rMessage, RTL_TEXTENCODING_UTF8);
    std::fprintf(stderr,"Motif: cannot display native warning: %s: %s\n",
                 warningTitle.getStr(), warningBody.getStr());''' + system[last:]
Path('native-x11sys.cxx').write_text(system)
old = objects.read_text()
original = '/tmp/check/workdir/CxxObject/vcl/unx/x11/x11sys.o'
assert old.count(original) == 1
objects.write_text(old.replace(original, str(m/'native-x11sys.o')))
