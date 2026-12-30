/* SPDX-License-Identifier: MPL-2.0
   Exercise the real Xt resource and X font paths on a private X server. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <X11/Intrinsic.h>
#include <X11/Shell.h>
#include <Xm/Form.h>
#include <Xm/Label.h>
#include <Xm/Text.h>
#include <Xm/TextF.h>
#include <Xm/List.h>
#include <Xm/Scale.h>
#include <Xm/PushB.h>
#include "form251.h"
struct widget_binding251 { Widget w; };
static Display *display;
static unsigned loads,frees;
static XFontStruct *count_load(Display *d,const char *s) {
    ++loads;
    return XLoadQueryFont(d,s);
}
static int count_free(Display *d,XFontStruct *f) {
    ++frees;
    return XFreeFont(d,f);
}
#define XLoadQueryFont count_load
#define XFreeFont count_free
#include "native-font251.inc"

static void check_extent(struct metric_scope251 *scope,Widget w,int kind,const char *text) {
    struct widget_binding251 binding;
    XmFontList list=NULL;
    XmString value;
    Dimension x,y;
    int width,height;
    binding.w=w;
    assert(sst251_text_extent_v1(scope,w?&binding:NULL,kind,NULL,text,&width,&height));
    if(!w) w=metric_role251(scope,kind);
    XtVaGetValues(w,XmNfontList,&list,NULL);
    assert(list);
    value=XmStringCreateLtoR((char *)(*text?text:"Mg"),XmFONTLIST_DEFAULT_TAG);
    XmStringExtent(list,value,&x,&y);
    XmStringFree(value);
    assert((!*text?0:x)==width && y==height && height>0);
}

int main(int argc,char **argv) {
    XtAppContext app;
    Widget shell,panel,a,b;
    struct metric_scope251 first={0},second={0},live={0};
    struct font_binding251 *fa=NULL,*fb=NULL;
    int i,x,y;
    shell=XtVaAppInitialize(&app,"Office",NULL,0,&argc,argv,NULL,NULL);
    display=XtDisplay(shell);
    panel=XtVaCreateWidget("dialog",xmFormWidgetClass,shell,NULL);
    a=XtVaCreateWidget("label",xmLabelWidgetClass,panel,NULL);
    b=XtVaCreateWidget("other",xmLabelWidgetClass,panel,NULL);
    check_extent(&live,a,LABEL251,"0123456789");
    assert(!live.data && !metric_tree251.users);
    for(i=LABEL251;i<=TOOLHOST251;++i) {
        check_extent(&first,NULL,i,"0123456789");
        check_extent(&second,NULL,i,"");
        check_extent(&second,NULL,i,"a\nb");
    }
    assert(metric_tree251.users==2 && !XtIsRealized(metric_tree251.shell));
    first.release(first.data);
    assert(metric_tree251.users==1);
    assert(font251(a,&fa,"fixed") && font251(b,&fb,"fixed"));
    assert(fa->face==fb->face && loads==1 && !frees);
    assert(sst251_text_extent_v1(&second,NULL,LABEL251,"fixed","0123",&x,&y));
    assert(x==XTextWidth(fa->face->font,"0123",4) && y>0 && loads==1);
    check_extent(&live,b,LABEL251,"fixed text");
    assert(!font251(a,&fa,"not-a-real-X-font-251"));
    assert(fa->face==fb->face && loads==2 && !frees);
    assert(font251(a,&fa,NULL) && !fa && !frees);
    check_extent(&live,b,LABEL251,"one remaining");
    assert(font251(b,&fb,NULL) && !fb && frees==1 && !style_fonts251);
    close_metrics251();
    assert(!metric_tree251.shell && metric_tree251.users==1);
    check_extent(&second,NULL,FIELD251,"reconnected");
    second.release(second.data);
    assert(!metric_tree251.users && !metric_tree251.shell);
    XtDestroyWidget(shell);
    XtCloseDisplay(display);
    XtDestroyApplicationContext(app);
    puts("Motif live and pre-binding metrics, shared font, unavailable replacement and release passed");
    return 0;
}
