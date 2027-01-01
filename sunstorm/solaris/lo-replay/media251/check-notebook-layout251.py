# SPDX-License-Identifier: MPL-2.0
"""Exercise the native allocation order with a size-sensitive parent."""
from pathlib import Path
import subprocess
import tempfile

root=Path(__file__).resolve().parent
native=(root/'native-form251.inc').read_text()
select=(root/'native-select251.inc').read_text()
pages=select[select.index('static void show_page251('):]
begin=native.index('if(!group_sizes251(f))')
end=native.index('    }\n    s->popup=popup;',begin)
allocate=native[begin:end]
code=r"""
#include <assert.h>
#include <stddef.h>
enum {GRID251,BOOK251,PAGE251,SPLIT251,GROUPBOX251};
typedef struct widget {int height,managed,sensitive,toggled;struct widget *tab;} *Widget;
struct item251 {int kind,enabled;};
struct layout251 {int parent,value;};
struct form251 {int count;struct item251 *items;struct layout251 *layout;Widget *widgets;};
#define XtIsManaged(w) ((w)->managed)
#define XtIsSensitive(w) ((w)->sensitive)
#define XtSetSensitive(w,v) ((w)->sensitive=(v))
#define XmToggleButtonGetState(w) ((w)->toggled)
#define XmToggleButtonSetState(w,v,n) ((w)->toggled=(v))
#define XtVaGetValues(w,k,out,end) (*(out)=(w)->tab)
#define XtManageChild(w) ((w)->managed=1)
#define XtUnmanageChild(w) ((w)->managed=0)
#define XmIsForm(w) 1
#define reject_form251(s,stage,i) 0
#define group_sizes251(f) 1
""" + pages + r"""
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
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'book'
    subprocess.run(['cc','-x','c','-std=c99','-Wall','-Werror','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Selected nested notebook pages measured before grid, flexible box and split parents')
