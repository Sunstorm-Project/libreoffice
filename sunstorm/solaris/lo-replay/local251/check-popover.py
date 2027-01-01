# SPDX-License-Identifier: MPL-2.0
"""Exercise live Motif placement and Weld close paths with simulated Xt calls."""
from pathlib import Path
import subprocess
import tempfile

media=Path(__file__).resolve().parent.parent/'media251'
native=(media/'native-popover251.inc').read_text()
anchor=(media/'owned251.hxx').read_text()
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    src=root/'popup.cxx'
    src.write_text(r"""
#include <cassert>
#include <cstdio>
#include <cstring>
#include <functional>
#include <memory>
#include <stdexcept>
using Window=unsigned long;
using Dimension=unsigned short;
struct layout251 {int width,height;};
struct form251 {int count; layout251* layout; void* model;};
struct form_session251 {form251 f; int popup,shell,board; Window parent;};
struct XtWidgetGeometry {int request_mode,width,height;};
static XtWidgetGeometry requested;
static int display,x,y,w,h,calls;
static form_session251 session;
form251* find_model251(void*) {return &session.f;}
enum {CWWidth=1,CWHeight=2,XtNx,XtNy,XtNwidth,XtNheight};
int XtScreen(int) {return 0;}
int WidthOfScreen(int) {return 1152;}
int HeightOfScreen(int) {return 900;}
Window DefaultRootWindow(int) {return 1;}
int XTranslateCoordinates(int,Window parent,Window,int a,int b,int* xx,int* yy,Window*) {
    *xx=a+100; *yy=b+50; return parent==42;
}
void XtQueryGeometry(int,void*,XtWidgetGeometry* v) {*v=requested;}
void XtVaGetValues(int,int,Dimension* a,int,Dimension* b,void*) {*a=w;*b=h;}
void XtVaSetValues(int,int,int a,int,int b,int,int c,int,int d,void*) {
    x=a;y=b;w=c;h=d;++calls;
}
""" + native[native.index('static int place_popup251'):] + r"""
namespace tools {struct Rectangle {
    int Top() const {return 10;} int Bottom() const {return 20;}
    int Left() const {return 30;} int Right() const {return 40;}
};}
enum class Placement {Under,End};
struct Widget {virtual ~Widget()=default;};
namespace weld {using Widget=::Widget;}
using OUString=int;
using sal_Int32=int;
enum {ANCHOR251,RET_CANCEL};
[[noreturn]] void fail251(int,int,const char* s) {throw std::runtime_error(s);}
struct Part {
    int id=0,window=0;
    bool operate(int,int* args) {args[0]=window;return window!=0;}
};
struct Peer251:Widget {Part part; Part* part251() {return &part;}};
struct FormModel251 {
    int file=0,anchorX=0,anchorY=0;
    unsigned long popupWindow=0;
    bool running=false,pageHost=false;
    unsigned long handle() {return 25;}
    static void* resize_popupHook251() {return nullptr;}
    std::function<void(int)> cb;
    bool begin(std::shared_ptr<FormModel251>,std::function<void(int)> f) {
        cb=f;running=true;return true;
    }
    void complete(int id) {running=false;popupWindow=0;auto fn=std::move(cb);fn(id);}
""" + anchor[anchor.index('    unsigned long popupAnchor251'):anchor.index('    unsigned long handle(){')] + r"""
};
struct Base {
    virtual void popup_at_rect(Widget*,const tools::Rectangle&,Placement)=0;
    virtual void popdown()=0;
    virtual void resize_to_request()=0;
    virtual void openPopup251(unsigned long,int,int,std::function<void()>)=0;
    virtual void closePopup251()=0;
    virtual ~Base()=default;
};
int signals;
struct Pop:Base {
    std::shared_ptr<FormModel251> model=std::make_shared<FormModel251>();
    Part part;
    std::shared_ptr<int> life=std::make_shared<int>();
    std::weak_ptr<int> life251() {return life;}
    void signal_closed() {++signals;}
#include "popover-owned251.inc"
};
int main() {
    layout251 layout[]={{0,0},{920,810}};
    session={{1,layout,&session},1,1,2,42};
    assert(place_popup251(&session,100,35,1152,900) && x==1020 && y==860);
    requested={CWWidth,210,0};
    sst251_resize_popup(&session);
    assert(x==942 && y==860 && w==210 && h==35);
    requested={CWHeight,0,80};
    sst251_resize_popup(&session);
    assert(x==942 && y==780 && w==210 && h==80);
    session.parent=0;
    assert(!place_popup251(&session,100,35,1152,900));
    session.parent=55;
    assert(!place_popup251(&session,100,35,1152,900) && calls==3);
    auto p=std::make_unique<Pop>();
    auto m=p->model;
    Peer251 target;
    try {p->popup_at_rect(&target,{},Placement::Under);assert(false);}
    catch(const std::runtime_error&) {}
    assert(!m->running);
    target.part.window=42;
    p->popup_at_rect(&target,{},Placement::Under);
    assert(m->popupWindow==42 && m->anchorX==30 && m->anchorY==20);
    p->popdown();assert(signals==1);
    p->popup_at_rect(nullptr,{},Placement::End);
    assert(m->popupWindow==25 && m->anchorX==40 && m->anchorY==10);
    p.reset();m->complete(0);assert(signals==1);
    p=std::make_unique<Pop>();m=p->model;
    p->openPopup251(42,10,20,[&]{p.reset();});
    m->complete(0);assert(signals==1);
}
""")
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                    '-I',media,src,'-o',root/'popup'],check=True)
    subprocess.run([root/'popup'],check=True)
print('Motif popup anchors, single-axis sizing, edge placement and late close verified')
