/* SPDX-License-Identifier: MPL-2.0
   Exercise the real Xt resource and X font paths on a private X server. */
#include <assert.h>
#include <stdlib.h>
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

#include <Xm/RowColumn.h>
struct binding251 { int unused; };
static void form_change251(Widget w,XtPointer closure,XtPointer data) {abort();}
static int label251(Widget w,const char *s) {abort();}
static int prefix_width251(XmFontList font,const char *row,int n) {abort();}
static int insertions,items;
static void add_rows(Widget w,XmString *rows,int count,int pos) {
    assert(count>0 && count<=32 && pos==0);
    ++insertions;
    items+=count;
    XmListAddItemsUnselected(w,rows,count,pos);
}
#define XmListAddItemsUnselected add_rows
#include "native-columns251.inc"
#undef XmListAddItemsUnselected
static void check_lists(Widget parent) {
    struct layout251 layout={0};
    struct column251 columns[]={{"",0,1,0,0},{"",0,0,0,0},{"",80,1,0,0}};
    struct item251 input={0};
    int sizes[]={1,31,32,33,2049,0};
    int i,j,count;
    Widget table=XtVaCreateWidget("table",xmRowColumnWidgetClass,parent,NULL);
    Widget w;
    XmStringTable data;
    char *buffer=malloc(2049*80),*p;
    assert(buffer);
    XtVaCreateWidget("headings",xmRowColumnWidgetClass,table,NULL);
    w=XmCreateScrolledList(table,"choices",NULL,0);
    layout.ncols=3;
    layout.columns=columns;
    input.kind=LIST251;
    input.text=buffer;
    for(i=0;i<6;i++) {
        p=buffer;
        input.length=sizes[i];
        for(j=0;j<input.length;j++) {
            p+=sprintf(p,"%s",j%2?"  ":"")+1;
            *p++=0;
            p+=sprintf(p,"row%d",j)+1;
            *p++=0;
            p+=sprintf(p,"invisible")+1;
            *p++=0;
            p+=sprintf(p,"end%d",j)+1;
        }
        insertions=items=0;
        assert(fill_rows251(w,&layout,&input,NULL,i>0));
        assert(items==input.length && insertions==(input.length+31)/32);
        XtVaGetValues(w,XmNitems,&data,XmNitemCount,&count,NULL);
        assert(count==input.length);
        for(j=0;j<count;j++) {
            char *text=NULL,first[32],last[32],*tail;
            sprintf(first,"%srow%d",j%2?"  ":"",j);
            sprintf(last,"end%d",j);
            assert(XmStringGetLtoR(data[j],XmFONTLIST_DEFAULT_TAG,&text));
            assert(!strncmp(text,first,strlen(first)));
            tail=text+strlen(first);
            assert(*tail==' ');
            while(*tail==' ') ++tail;
            assert(!strcmp(tail,last));
            XtFree(text);
        }
    }
    assert(toggle_at251(&layout,NULL,"\0\020[x]\0\0\0\0\0",0)==0);
    XtDestroyWidget(table);
    free(buffer);
}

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

static void check_rows(struct metric_scope251 *scope,Widget parent) {
    int rows,highlight;
    for(rows=1;rows<=9;rows+=2) {
        for(highlight=-1;highlight<=2;++highlight) {
            struct widget_binding251 binding;
            Dimension height=0;
            Arg args[5];
            XtSetArg(args[0],XmNvisibleItemCount,rows);
            XtSetArg(args[1],XmNlistSizePolicy,XmCONSTANT);
            XtSetArg(args[2],XmNhighlightThickness,highlight);
            XtSetArg(args[3],XmNlistSpacing,3);
            XtSetArg(args[4],XmNlistMarginHeight,2);
            binding.w=XmCreateScrolledList(parent,"choices",args,highlight<0?2:5);
            XtVaGetValues(binding.w,XmNheight,&height,NULL);
            {
                int actual=sst251_list_height_v1(scope,&binding,NULL,rows);
                if(actual!=height)
                    fprintf(stderr,"rows %d highlight %d expected %d got %d\n",
                            rows,highlight,(int)height,actual);
                assert(actual==height);
            }
            if(highlight<0) assert(sst251_list_height_v1(scope,NULL,NULL,rows)==height);
            XtDestroyWidget(XtParent(binding.w));
        }
    }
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
    check_rows(&first,panel);
    check_lists(panel);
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
    {
        struct metric_scope251 next={0};
        Widget field=metric_tree251.field;
        second.release(second.data);
        assert(!metric_tree251.users && field && metric_tree251.field==field);
        check_extent(&next,NULL,FIELD251,"next dialog");
        assert(metric_tree251.users==1 && metric_tree251.field==field);
        next.release(next.data);
        close_metrics251();
    }
    assert(!metric_tree251.users && !metric_tree251.shell);
    {
        struct metric_scope251 label={0};
        check_extent(&label,NULL,LABEL251,"no text field");
        label.release(label.data);
        assert(!metric_tree251.users && !metric_tree251.shell);
    }
    XtDestroyWidget(shell);
    XtCloseDisplay(display);
    XtDestroyApplicationContext(app);
    puts("Motif list batches, row heights, live and pre-binding metrics, shared font, unavailable replacement and release passed");
    return 0;
}
