/* Exercise the real layout algorithms with deterministic Xt measurements.
   This does not exercise Motif geometry negotiation or rendering. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include "form251.h"
typedef unsigned short Dimension;
typedef struct box {struct box *parent;int props[7];} *Widget;
typedef struct {int request_mode; Dimension width,height;} XtWidgetGeometry;
enum {XmNwidth=1,XmNheight,XmNleftAttachment,XmNtopAttachment,XmNleftOffset,XmNtopOffset};
enum {CWWidth=1,CWHeight=2,XmATTACH_FORM=3};
#define XtParent(w) ((w)->parent)
#define XtQueryGeometry(w,q,p) ((void)0)
#define ARGC251(a,b,c,d,e,n,...) n
#define XtVaGetValues(w,...) read_props((w),ARGC251(__VA_ARGS__,2,0,1,0,0),__VA_ARGS__)
#define XtVaSetValues(w,...) write_props(w,__VA_ARGS__)
#include <stdarg.h>
static void read_props(Widget w,int count,int key,...) {
    va_list args;
    va_start(args,key);
    for(;;) {
        *va_arg(args,Dimension*)=w->props[key];
        if(!--count) break;
        key=va_arg(args,int);
    }
    va_end(args);
}
static void write_props(Widget w,int key,int value,...) {
    va_list args;
    w->props[key]=value;
    if(key==XmNwidth || key==XmNheight) return;
    va_start(args,value);
    for(int n=0;n<2;n++) {
        key=va_arg(args,int);
        w->props[key]=va_arg(args,int);
    }
    va_end(args);
}
struct form251 {int count;Widget *widgets;struct layout251 *layout;};
#include "native-grid251.inc"
#include "native-sizes251.inc"
#define CHECK(x) do {if(!(x)) {fprintf(stderr,"line %d failed: %s\n",__LINE__,#x);return 1;}} while(0)
int main(void) {
    struct box boxes[82]={0};
    Widget widgets[82];
    struct layout251 layout[82]={0};
    struct form251 f={82,widgets,layout};
    for(int i=0;i<f.count;i++) {
        widgets[i]=boxes+i;
        boxes[i].parent=i?boxes:NULL;
        boxes[i].props[XmNwidth]=6;
        boxes[i].props[XmNheight]=8;
        layout[i].span[0]=layout[i].span[1]=1;
        layout[i].cell[0]=i-1;
    }
    layout[80].cell[0]=INT_MAX-1;
    layout[81].cell[0]=0;
    layout[81].span[0]=INT_MAX;
    layout[81].cell[1]=10000000;
    boxes[81].props[XmNwidth]=900;
    CHECK(arrange_grid251(&f,0));
    CHECK(boxes[0].props[XmNwidth]==904 && boxes[0].props[XmNheight]==24);
    CHECK(boxes[80].props[XmNleftOffset]==790 && boxes[81].props[XmNtopOffset]==12);
    layout[80].span[0]=2;
    CHECK(!arrange_grid251(&f,0));
    layout[80].span[0]=1;
    boxes[80].props[XmNwidth]=32767;
    CHECK(!arrange_grid251(&f,0));
    boxes[1].props[XmNwidth]=28;
    layout[1].sizeGroup[0]=layout[2].sizeGroup[0]=82;
    group_sizes251(&f);
    CHECK(boxes[2].props[XmNwidth]==28);
    puts("Sparse grids, spanning cells, overflow guards and late size groups passed");
    return 0;
}
