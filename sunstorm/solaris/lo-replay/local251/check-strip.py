# SPDX-License-Identifier: MPL-2.0
"""Execute the native sheet/layer strip against an Xt request recorder."""
from pathlib import Path
import subprocess
import tempfile

source=(Path(__file__).resolve().parent.parent/'media251/native-strip251.inc').read_text()
code=r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned long Window,Pixel,Pixmap;
typedef int Widget,Boolean;
typedef void *XtPointer;
typedef struct {int type;struct {int button,x,y,state;} xbutton;} XEvent;
enum {ButtonPress=1,ButtonRelease,Button1=1,Button3=3,False=0};
enum {XmNforeground=1,XmNbottomShadowColor,XmNlabelType,XmNlabelInsensitivePixmap,XtNwidth};
static int display=1,live,shells,built,maps,moves,flushes,sensitivity,sizes;
static int reject,dimmed,pressed,released,clicks,owner;
static void *closure;
static void (*destroy)(Widget,XtPointer,XtPointer);
static void teardown(int w) {
    assert(w==1 && shells==1);
    destroy(w,closure,NULL);
    shells--;
}
static Pixmap make(const unsigned char *mask,int fg,int bg) {
    assert(fg==XmNforeground || fg==XmNbottomShadowColor);
    assert(bg==5 && mask[4]);
    if(fg==reject) return 0;
    live++;
    return ++built;
}
static void send(void *p,int type,int x,int y,int button,int state) {
    assert(p==&owner);
    if(type==1) ++pressed;
    if(type==2) ++released;
    if(type==3) ++clicks;
}
#define None 0
#define XtCalloc calloc
#define XtFree free
#define XtWindow(w) (w)
#define XtDestroyWidget teardown
#define XtAddCallback(w,type,cb,data) do{if((w)==1){destroy=(cb);closure=(data);}}while(0)
#define XtAddEventHandler(...) ((void)0)
#define XtRealizeWidget(...) ((void)0)
#define XtVaCreateManagedWidget(...) 2
#define XtVaGetValues(w,key,fg,b,bg,end) do{*(fg)=(key);*(bg)=5;}while(0)
#define XtVaSetValues(w,key,...) do{if((key)==XtNwidth) ++sizes; if((key)==XmNlabelInsensitivePixmap) ++dimmed;}while(0)
#define XtSetSensitive(w,value) (++sensitivity)
#define XCreatePixmapFromBitmapData(d,r,p,w,h,fg,bg,depth) make((const unsigned char*)(p),fg,bg)
#define XFreePixmap(d,p) (--live)
#define XUnmapWindow(...) ((void)0)
#define XReparentWindow(...) ((void)0)
#define XSync(...) ((void)0)
#define XMoveResizeWindow(...) (++moves)
#define XtMapWidget(...) (++maps)
#define XFlush(...) (++flushes)
#define embedded_shell251(...) (++shells)
#define native_register() 1
#define pass_editor_keys251(w) ((w)+2!=reject)
''' + source[source.index('typedef void (*strip_event251)'):] + r'''
#define sync(icon,x,width,on) sst251_strip_v1(&handle,77,&owner,send,icon,x,2,width,20,on)
#define detach() sst251_strip_v1(&handle,0,NULL,NULL,0,0,0,0,0,0)
int main(void) {
    void *handle=NULL;
    XEvent e={ButtonPress,{Button1,3,4,0}};
    for(reject=1;reject<=4;reject++) {
        assert(!sync(1,10,20,0));
        assert(!handle && !live && !shells);
    }
    reject=0;
    maps=moves=sizes=sensitivity=flushes=dimmed=built=0;
    for(int icon=1;icon<=7;icon++) {
        assert(sync(icon,10,20,1));
        assert(live==1 && dimmed==icon-1);
        reject=XmNbottomShadowColor;
        assert(!sync(icon,10,20,0));
        assert(handle && live==1 && shells==1);
        reject=0;
        assert(sync(icon,10,20,0));
        assert(live==2 && dimmed==icon);
        for(int n=0;n<100;n++) assert(sync(icon,10,20,0));
        assert(sync(icon,10,20,1));
        assert(sync(icon,40,20,1));
        assert(sync(icon,40,22,1));
        strip_mouse251(2,handle,&e,NULL);
        e.type=ButtonRelease;
        strip_mouse251(2,handle,&e,NULL);
        e.type=ButtonPress;
        strip_click251(2,handle,NULL);
        assert(pressed==icon && released==icon && clicks==icon);
        assert(sync(icon,40,22,0));
        assert(detach() && !handle && !live && !shells);
        assert(maps==icon && moves==3*icon && sizes==2*icon && sensitivity==4*icon);
        assert(flushes==6*icon && built==2*icon && dimmed==icon);
    }
    assert(!sync(0,10,20,1) && !sync(8,10,20,1) && !sync(1,10,0,1));
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'strip'
    subprocess.run(['cc','-std=c99','-Wall','-Werror','-fsanitize=address,undefined','-x','c','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Seven navigation icons, disabled images, sensitivity, geometry, callbacks and failed setup verified')
