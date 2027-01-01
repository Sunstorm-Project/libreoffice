# SPDX-License-Identifier: MPL-2.0
"""Exercise the native allocation order with a size-sensitive parent."""
from pathlib import Path
import subprocess
import tempfile

root=Path(__file__).resolve().parent
native=(root/'native-form251.inc').read_text()
select=(root/'native-select251.inc').read_text()
prefix=select[select.index('        for(j=0;j<(int)count;j++)'):select.index('        /* Re-read after removal')]
pages=select[select.index('static void show_page251('):]
keyboard=select[select.index('static int book_step251('):select.index('static void show_page251(')]
begin=native.index('if(!group_sizes251(f))')
end=native.index('    }\n    s->popup=popup;',begin)
allocate=native[begin:end]
code=r"""
#include <assert.h>
#include <stddef.h>
enum {GRID251,BOOK251,PAGE251,SPLIT251,GROUPBOX251};
typedef struct widget {int height,managed,sensitive,toggled;struct widget *tab;} *Widget;
struct item251 {int kind,enabled;};
struct layout251 {int parent,value,count,hidden;};
struct binding251 {struct form251 *form;int index;};
struct form251 {int count;struct item251 *items;struct layout251 *layout;Widget *widgets;int updating,result;struct binding251 *bindings;};
#define XtIsManaged(w) ((w)->managed)
static int ancestor=1;
#define XtIsSensitive(w) (ancestor && (w)->sensitive)
#define XtSetSensitive(w,v) ((w)->sensitive=(v))
#define XmToggleButtonGetState(w) ((w)->toggled)
#define XmToggleButtonSetState(w,v,n) ((w)->toggled=(v))
#define XtVaGetValues(w,k,out,end) (*(out)=(w)->tab)
static Widget siblings;
#define XtManageChild(w) do { \
    assert((w)!=siblings || !siblings[1].managed); \
    (w)->managed=1; \
} while(0)
#define XtUnmanageChild(w) ((w)->managed=0)
#define XmIsForm(w) 1
#define reject_form251(s,stage,i) 0
#define group_sizes251(f) 1
enum {False,True};
typedef struct choice {int managed,retired,kind;} *Choice;
#define XmIsSeparatorGadget(w) ((w)->kind==1)
#define XmIsPushButton(w) ((w)->kind==2)
#define XmIsPushButtonGadget(w) ((w)->kind==0)
#define XtDestroyWidget(w) do { assert(!(w)->retired);(w)->retired=1; } while(0)
#define Widget Choice
static int reuse_prefix(Choice *children,int count,int len,int custom,int *indices) {
    int reuse=0,j;
    struct {int length;} item={len},*a=&item;
    struct {int *indices;} model={indices},*state=&model;
""" + prefix + r"""
    return reuse;
}
#undef Widget
""" + pages + r"""
typedef int KeySym;
typedef int Boolean;
typedef void *XtPointer;
enum {ShiftMask=1,ControlMask=4,Mod1Mask=8,Mod4Mask=64,
      XK_Left=100,XK_Right,XK_Tab,XK_Prior,XK_Next,KeyPress};
typedef struct {int type;struct {unsigned state;KeySym key;} xkey;} XEvent;
#define XLookupKeysym(x,i) ((x)->key)
static int attached=1,mode,changes;
static Widget focus;
#define XmProcessTraversal(w,d) (focus=(w))
#define attached_form251(f) attached
static void form_change251(Widget target,XtPointer data,XtPointer unused) {
    struct binding251 *b=data;
    struct form251 *f=b->form;
    ++changes;
    if(mode==1) return;
    if(mode==2) {attached=0;return;}
    if(mode==3) {f->result=10;return;}
    for(int i=0;i<f->count;++i) if(f->widgets[i]->tab==target) {
        assert(f->layout[i].parent==b->index);
        f->layout[b->index].value=f->layout[i].value;
        return;
    }
    assert(0);
}
""" + keyboard + r"""
static void check_keys(void) {
    struct item251 items[]={{BOOK251,1},{PAGE251,1},{PAGE251,0},{BOOK251,1},
                            {PAGE251,1},{PAGE251,1},{PAGE251,1}};
    struct layout251 layout[]={{-1,0,3},{0,0},{0,1},{1,0,2},{3,0},{3,1},{0,2}};
    struct widget rows[7]={0},tabs[7]={0};
    Widget w[7];
    struct binding251 binds[7]={0};
    struct form251 form={7,items,layout,w,0,-2,binds};
    for(int i=0;i<7;++i) {
        binds[i].form=&form;binds[i].index=i;
        w[i]=rows+i;
        if(items[i].kind==PAGE251) {
            rows[i].tab=tabs+i;
            tabs[i].sensitive=tabs[i].managed=1;
        }
    }
    XEvent e={KeyPress,{0,XK_Right}};
    Boolean dispatch=True;
    tab_key251(tabs+1,binds,&e,&dispatch);
    assert(!dispatch && focus==tabs+6 && changes==1 && layout[0].value==2);
    assert(book_step251(&form,0,1,1) && focus==tabs+1);
    assert(book_step251(&form,0,-1,1) && focus==tabs+6);
    assert(book_step251(&form,3,1,0) && layout[3].value==1 && focus==tabs+6);
    assert(!book_direction251(XK_Left,0,0));
    assert(book_direction251(XK_Left,0,1)==-1);
    assert(book_direction251(XK_Tab,ControlMask,0)==1);
    assert(book_direction251(XK_Tab,ControlMask|ShiftMask,0)==-1);
    assert(book_direction251(XK_Prior,ControlMask,0)==-1);
    assert(book_direction251(XK_Next,ControlMask,0)==1);
    assert(!book_direction251(XK_Tab,Mod1Mask,1));
    assert(!book_direction251(XK_Next,ControlMask|Mod4Mask,0));
    tabs[1].managed=0;
    assert(!book_step251(&form,0,1,1));
    tabs[1].managed=1;
    layout[0].hidden=1;
    assert(!book_step251(&form,0,1,1));
    layout[0].hidden=0;
    for(mode=1;mode<=3;++mode) {
        focus=NULL;
        assert(book_step251(&form,0,1,1));
        assert(!focus && layout[0].value==2);
        attached=1;
    }
    assert(changes==7);
}

/* XmRowColumn includes only managed descendants. The enclosing form
   stores the child's requested size when it installs its attachments. */
static int height(struct form251 *f,int i) {
    int h=f->widgets[i]->height;
    if(f->items[i].kind==BOOK251 || f->items[i].kind==PAGE251) {
        for(int j=i+1;j<f->count;++j)
            if(f->layout[j].parent==i && f->widgets[j]->managed) h+=height(f,j);
    }
    return h;
}
static int arrange_grid251(struct form251 *f,int i) {
    f->widgets[i]->height=i==6?270:height(f,i+1);
    return 1;
}
#define arrange_split251 arrange_grid251
static int allocate(struct form251 *f) {
    int fields=f->count,i;
    struct item251 *items=f->items;
""" + allocate + r"""
    return 1;
}
int main(void) {
    check_keys();
    struct choice choices[4]={{1,0,0},{1,0,0},{1,0,1},{1,0,0}};
    Choice children[]={choices,choices+1,choices+2,choices+3};
    int indices[]={0,1,-1,2};
    assert(reuse_prefix(children,3,1,0,indices)==1);
    assert(choices[1].retired && choices[2].retired);
    /* A controller rebuilds again before Xt has removed the old widgets. */
    assert(reuse_prefix(children,4,4,0,indices)==1);
    assert(choices[0].managed && choices[3].retired);
    struct item251 items[]={{GRID251,1},{BOOK251,1},{PAGE251,0},{PAGE251,1},
                            {BOOK251,1},{PAGE251,1},{GRID251,1}};
    struct layout251 layout[]={{-1,0},{0,1},{1,0},{1,1},{3,0},{4,0},{5,0}};
    struct widget rows[7]={0},tabs[3]={0};
    Widget w[7];
    for(int i=0;i<7;i++) {
        w[i]=rows+i;
        rows[i].managed=items[i].kind!=PAGE251;
    }
    rows[1].height=60;rows[4].height=30;
    rows[2].height=900;rows[2].tab=tabs;rows[2].managed=1;
    rows[3].tab=tabs+1;rows[5].tab=tabs+2;
    siblings=rows+2;
    struct form251 form={7,items,layout,w};
    for(int parent=0;parent<3;parent++) {
        items[0].kind=(int[]){GRID251,GROUPBOX251,SPLIT251}[parent];
        rows[2].managed=1;rows[3].managed=rows[5].managed=0;
        rows[6].height=0;
        assert(allocate(&form));
        assert(rows[0].height==360);
        assert(!rows[2].managed && rows[3].managed && rows[5].managed);
        assert(!tabs[0].toggled && tabs[1].toggled && tabs[2].toggled);
        assert(!tabs[0].sensitive && tabs[1].sensitive);
        ancestor=0;
        items[3].enabled=0;
        show_page251(&form,1);
        ancestor=1;
        assert(!XtIsSensitive(tabs+1));
        items[3].enabled=1;
        layout[1].value=0;
        show_page251(&form,1);
        assert(rows[2].managed && !rows[3].managed);
        layout[1].value=1;
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'book'
    subprocess.run(['cc','-x','c','-std=c99','-Wall','-Werror','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Selected nested notebook pages measured before grid, flexible box and split parents')
