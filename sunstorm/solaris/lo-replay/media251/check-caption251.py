# SPDX-License-Identifier: MPL-2.0
"""Exercise actual caption lifecycle with a counted, depth-eight Xt surface."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

source=Path(__file__).with_name('native-label251.inc').read_text()
caption=source[source.index('struct dim_caption251 {'):source.index('static int form_caption251')]
driver=r'''
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
typedef unsigned long Pixmap,Pixel;
typedef unsigned short Dimension;
typedef unsigned char Boolean;
typedef unsigned Cardinal;
typedef char *XmString;
typedef struct W *XmFontList;
typedef int GC;
typedef struct {int key;unsigned long value;} Arg;
enum {XmSTRING,XmPIXMAP,XmUNSPECIFIED_PIXMAP,XmNlabelType,XmNlabelPixmap,
      XmNlabelInsensitivePixmap,XmNselectPixmap,XmNselectInsensitivePixmap,
      XmNrecomputeSize,XmNlabelString,XmNfontList,XmNdepth,XmNbackground,
      XmNforeground,XmNtopShadowColor,XmNbottomShadowColor};
struct W {int enabled,toggle; const char *text;unsigned long value[20];};
typedef struct W *Widget;
struct widget_binding251 {Widget w,caption;Pixmap icon;struct dim_caption251 *dim;};
static unsigned allocations,releases,draws,updates;
static int live[100];
#define False 0
#define XtSetArg(a,k,v) do{(a).key=k;(a).value=(v);}while(0)
#define XmIsToggleButton(w) ((w)->toggle)
#define XtCalloc calloc
#define XtFree free
#define XmStringFree free
#define XmStringCompare(a,b) (!strcmp(a,b))
#define XtIsSensitive(w) ((w)->enabled)
#define XmStringExtent(f,t,x,y) do{*(x)=strlen(t)*8;*(y)=16;}while(0)
#define XCreateGC(...) 1
#define XFreeGC(...) ((void)0)
#define XCreatePixmap(d,r,w,h,depth) create(w,h,depth)
#define XFreePixmap(d,p) destroy(p)
#define draw_insensitive251(p,g,w,h,b,f,l,s,font,t,tw,a,aw) \
    do {assert(live[p] && g && (w)==strlen(t)*8+1 && (h)==17 && (b)==9 && (l)==10 && (s)==11);draws++;}while(0)
static Pixmap create(int width,int height,int depth){
    assert(width>1 && height==17 && depth==8);
    unsigned id=++allocations+10;live[id]=1;return id;
}
static void destroy(Pixmap id){assert(live[id]);live[id]=0;releases++;}
static void XtSetValues(Widget w,Arg *args,int n){
    assert(n==(w->toggle?6:4));
    for(int i=0;i<n;i++) w->value[args[i].key]=args[i].value;
    updates++;
}
static void XtVaGetValues(Widget w,int key,...){
    va_list ap;va_start(ap,key);
    while(key){
        switch(key){
        case XmNlabelString: *va_arg(ap,char**)=strdup(w->text);break;
        case XmNdepth: *va_arg(ap,int*)=8;break;
        case XmNlabelType:case XmNrecomputeSize:*va_arg(ap,unsigned char*)=w->value[key];break;
        case XmNfontList:*va_arg(ap,XmFontList*)=w;break;
        default:*va_arg(ap,Pixel*)=w->value[key];
        }
        key=va_arg(ap,int);
    }
    va_end(ap);
}
'''
# Model Xt's terminating resource name as an integer sentinel in the mock.
caption=caption.replace(',NULL);',',0);')
main=r'''
int main(void){
    for(int mode=0;mode<3;mode++){
        struct W w={1,mode==1,"Position"},option={0,0,"Below"};
        struct widget_binding251 b={&w,mode==2?&option:&w,0,NULL};
        Widget target=b.caption;
        w.value[XmNbackground]=9;w.value[XmNtopShadowColor]=10;w.value[XmNbottomShadowColor]=11;
        target->value[XmNrecomputeSize]=1;
        assert(refresh_caption251(&b,0) && !b.dim);
        w.enabled=0;
        assert(refresh_caption251(&b,0) && b.dim && !w.enabled);
        unsigned count=updates;
        for(int i=0;i<50;i++) assert(refresh_caption251(&b,0) && count==updates);
        assert(target->value[XmNlabelInsensitivePixmap]==b.dim->pix);
        if(mode==2) {
            unsigned prior=allocations;
            target->value[XmNlabelType]=XmSTRING;
            assert(refresh_caption251(&b,0) && target->value[XmNlabelType]==XmPIXMAP);
            target->value[XmNlabelInsensitivePixmap]=XmUNSPECIFIED_PIXMAP;
            assert(refresh_caption251(&b,0) && target->value[XmNlabelInsensitivePixmap]==b.dim->pix);
            assert(allocations==prior && updates==count+2);
            count=updates;
        }
        if(mode==1) assert(target->value[XmNselectInsensitivePixmap]==b.dim->pix);
        target->text="Changed";
        assert(refresh_caption251(&b,0) && updates==count+1);
        assert(refresh_caption251(&b,1) && updates==count+2);
        w.enabled=1;
        assert(refresh_caption251(&b,0) && !b.dim && target->value[XmNlabelType]==XmSTRING);
        assert(target->value[XmNrecomputeSize] && allocations==releases);
        w.enabled=0;
        b.icon=777;
        assert(refresh_caption251(&b,0) && !b.dim);
        b.icon=0;
        target->text="";
        assert(refresh_caption251(&b,0) && !b.dim);
        target->text="Last";
        assert(refresh_caption251(&b,0) && b.dim);
        count=updates;
        release_caption251(&b,0);
        assert(allocations==releases && updates==count);
    }
    assert(draws==12 && draws==allocations);
}
'''
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'caption'
    subprocess.run(['cc','-std=gnu99','-fsanitize=address,undefined','-x','c','-','-o',str(exe)],
                   input=driver+caption+main,text=True,check=True)
    subprocess.run([exe],check=True)
print('Label, toggle, option caption refresh, reactivation and disposal passed')
