/* Exercise the real layout algorithms with deterministic Xt measurements.
   This does not exercise Motif geometry negotiation or rendering. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include "form251.h"
typedef unsigned short Dimension;
typedef struct box {struct box *parent;int props[16];} *Widget;
typedef struct {int request_mode; Dimension width,height;} XtWidgetGeometry;
enum {XmNwidth=1,XmNheight,XmNleftAttachment,XmNtopAttachment,XmNleftOffset,XmNtopOffset,
      XmNrightAttachment,XmNbottomAttachment,XmNrightOffset,XmNbottomOffset,
      XmNleftPosition,XmNtopPosition,XmNrightPosition,XmNbottomPosition};
enum {CWWidth=1,CWHeight=2,XmATTACH_FORM=3,XmATTACH_POSITION=4};
#define XmIsLabel(w) ((w)->props[15]>0)
#define XtFree(p) free(p)
static int XmWidgetGetBaselines(Widget w,Dimension **lines,int *count) {
    *lines=malloc(sizeof(Dimension));
    **lines=w->props[15];
    *count=1;
    return 1;
}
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
    for(int n=0;n<(value==XmATTACH_POSITION?5:2);n++) {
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
    /* A 12-pixel column gap belongs between tracks. Only the second
       column absorbs the extra width allocated by the parent. */
    f.count=3;
    layout[0].value=13;
    layout[0].count=1;
    layout[2].grow=GROW_X251;
    boxes[1].props[XmNwidth]=10;
    boxes[2].props[XmNwidth]=20;
    CHECK(arrange_grid251(&f,0));
    CHECK(boxes[0].props[XmNwidth]==42 && boxes[0].props[XmNheight]==8);
    CHECK(boxes[1].props[XmNrightPosition]==0 && boxes[1].props[XmNrightOffset]==-10);
    CHECK(boxes[2].props[XmNleftPosition]==0 && boxes[2].props[XmNleftOffset]==22);
    CHECK(boxes[2].props[XmNrightPosition]==GRID_BASE251 && !boxes[2].props[XmNrightOffset]);
    layout[0].hidden=GROW_X251;
    CHECK(arrange_grid251(&f,0));
    CHECK(boxes[0].props[XmNwidth]==52);
    CHECK(boxes[1].props[XmNrightPosition]==GRID_BASE251/2);
    CHECK(boxes[2].props[XmNleftPosition]==GRID_BASE251/2);
    CHECK(boxes[1].props[XmNrightOffset]+boxes[2].props[XmNleftOffset]==12);
    layout[0].value=1;
    CHECK(arrange_grid251(&f,0) && boxes[0].props[XmNwidth]==40);
    boxes[1].props[15]=6;
    boxes[2].props[15]=3;
    layout[1].align=CELL_END251|(CELL_BASELINE251<<4);
    layout[2].align=CELL_BASELINE251<<4;
    CHECK(arrange_grid251(&f,0));
    CHECK(boxes[0].props[XmNheight]==11);
    CHECK(boxes[1].props[XmNtopOffset]==0 && boxes[2].props[XmNtopOffset]==3);
    CHECK(boxes[1].props[XmNleftPosition]==GRID_BASE251/2);
    CHECK(boxes[1].props[XmNleftOffset]==-10);
    layout[1].align=CELL_CENTER251;
    CHECK(arrange_grid251(&f,0));
    CHECK(boxes[1].props[XmNleftPosition]==GRID_BASE251/4);
    CHECK(boxes[1].props[XmNleftOffset]==-5);
    layout[0].value=32768;
    CHECK(!arrange_grid251(&f,0));
    {
        struct item251 items[4]={{.kind=GROUPBOX251},{.kind=GROUPBOX251},
                                {.kind=FIELD251},{.kind=PUSH251}};
        struct layout251 rows[4]={{.parent=-1,.vertical=1,.count=7},
                                  {.parent=0,.count=13},{.parent=1,.grow=GROW_X251},{.parent=1}};
        CHECK(pack_boxes251(rows,items,4));
        CHECK(rows[0].value==1 && rows[0].count==7 && rows[0].grow==GROW_X251);
        CHECK(rows[1].value==13 && rows[1].count==1 && rows[1].span[1]==1);
        CHECK(rows[2].cell[0]==0 && rows[3].cell[0]==1);
        CHECK(rows[3].span[0]==1 && rows[3].span[1]==1);
        rows[2].parent=3;
        CHECK(!pack_boxes251(rows,items,4));
    }
    /* Character / Font has a language entry beside a fixed Features
       button, under a wider label. Check both axes and an odd remainder. */
    for(int axis=0;axis<2;axis++) {
        int size=axis?XmNheight:XmNwidth;
        int low=axis?XmNtopOffset:XmNleftOffset;
        int high=axis?XmNbottomOffset:XmNrightOffset;
        int pos=axis?XmNtopPosition:XmNleftPosition;
        memset(layout,0,sizeof(layout));
        f.count=5;
        layout[0].value=layout[0].count=1;
        for(int i=1;i<=4;i++) {
            memset(boxes[i].props,0,sizeof(boxes[i].props));
            boxes[i].props[XmNwidth]=boxes[i].props[XmNheight]=10;
            layout[i].span[0]=layout[i].span[1]=1;
            layout[i].cell[axis]=i-1;
        }
        layout[4].cell[axis]=0;
        layout[4].cell[1-axis]=1;
        layout[4].span[axis]=3;
        boxes[4].props[size]=101;
        layout[2].grow=1<<axis;
        CHECK(arrange_grid251(&f,0));
        CHECK(boxes[0].props[size]==101 && boxes[2].props[low]==10);
        CHECK(boxes[2].props[high]==10 && boxes[3].props[low]==-10);
        CHECK(boxes[3].props[pos]==GRID_BASE251);
        layout[1].grow=1<<axis;
        CHECK(arrange_grid251(&f,0));
        CHECK(boxes[2].props[pos]==GRID_BASE251/2);
        CHECK(boxes[2].props[low]+grid_pixel251(GRID_BASE251/2,101)==45);
        CHECK(boxes[2].props[high]==10 && boxes[3].props[low]==-10);
        /* A later spanning child declares expansion before allocation. */
        layout[1].grow=layout[2].grow=0;
        layout[4].grow=1<<axis;
        CHECK(arrange_grid251(&f,0));
        CHECK(boxes[3].props[low]+grid_pixel251(boxes[3].props[pos],101)==67);
    }
    puts("Sparse, spanning, homogeneous and expanding grids, size groups and bounds passed");
    return 0;
}
