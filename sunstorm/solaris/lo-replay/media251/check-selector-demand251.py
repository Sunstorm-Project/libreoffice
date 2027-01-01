# SPDX-License-Identifier: MPL-2.0
"""Exercise Motif selector posting, branch demand, ordering and row invalidation."""
from pathlib import Path
import subprocess
import tempfile

source=Path(__file__).with_name('native-select251.inc').read_text()
ranges=source[source.index('struct choice_range251 {'):source.index('static Widget create_combo251(')]
code=r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
typedef void *XtPointer;
typedef char *XmString;
typedef unsigned Cardinal;
typedef struct widget *Widget;
typedef void (*Callback)(Widget,XtPointer,XtPointer);
struct widget {
    int count,managed,enabled;
    Widget sub,kids[24];
    Callback expand,release;
    void *range;
};
struct combo251 { const char *rows,*entry; const int *indices; int recent,maxRows; };
struct item251 { int length; const char *text; int enabled; };
struct form251 { struct item251 *items; int result,updating; };
struct binding251 { struct form251 *form; int index,comboPosted; };
static int live=1,leaves,visited,limit,deny;
static const char *expected;
static int indices[2401];
#define attached_form251(f) live
#define XtIsManaged(w) ((w)->managed)
#define XtVaGetValues(w,key,p,end) (*(p)=(w)->key)
#define XmNsubMenuId sub
#define XmNuserData sub
#define XmNnumChildren count
#define XmNdestroyCallback release
#define XmNcascadingCallback expand
#define XmCreatePulldownMenu(p,n,a,c) (deny ? NULL : calloc(1,sizeof(struct widget)))
#define XtMalloc malloc
#define XtScreen(w) (w)
#define HeightOfScreen(w) 900
#define XmIsTextField(w) 0
#define XtSetSensitive(w,e) ((w)->enabled=(e))
#define XmStringCreateLtoR(c,t) (c)
#define XmStringFree(s) ((void)(s))
#define XtVaCreateManagedWidget(n,c,p,k,sub,key,label,end) branch(p,sub,label)
#define XtAddCallback(w,k,fn,data) do {(w)->k=fn;(w)->range=data;} while(0)
static Widget branch(Widget p,Widget sub,const char *label) {
    Widget w=calloc(1,sizeof(*w));
    assert(p->count<20 && *label);
    p->kids[p->count++]=w;
    w->sub=sub;w->managed=1;
    return w;
}
static void release_menu251(Widget w,XtPointer data,XtPointer call) { free(data); }
static void clear_entries251(Widget w) {
    while(w->count) {
        Widget c=w->kids[--w->count];
        if(!c) continue;
        clear_entries251(c->sub);
        free(c->sub);
        c->release(c,c->range,NULL);
        free(c);
        w->kids[w->count]=NULL;
    }
}
static void leaf_choices251(Widget menu,Widget combo,struct item251 *a,struct binding251 *b) {
    const struct combo251 *s=(const struct combo251 *)a->text;
    assert(a->length>0 && a->length<=limit && !menu->count);
    assert(s->rows==expected && s->indices==indices+visited);
    assert(s->recent==(visited<3?3-visited:0));
    for(int j=0;j<a->length;++j) {
        expected+=strlen(expected)+1;
        ++visited;
    }
    menu->count=a->length;
    ++leaves;
}
""" + ranges + r"""
static void visit(Widget w) {
    for(int i=0;i<w->count;++i) {
        Widget child=w->kids[i];
        if(!child) continue;
        live=0;
        child->expand(child,child->range,NULL);
        assert(!child->sub->count);
        live=1;
        child->expand(child,child->range,NULL);
        assert(child->sub->count);
        int n=child->sub->count;
        child->expand(child,child->range,NULL);
        assert(child->sub->count==n);
        visit(child->sub);
    }
}
int main(void) {
    char rows[48020],*p=rows,caption[80];
    range_caption251(caption,2147483647U,"abcdefghijklmnopqrstuvwxyz","ABCDEFGHIJKLMNOPQRSTUVWXYZ");
    assert(!strcmp(caption,"2147483647. abcdefghijklmnopqrstuv ... ABCDEFGHIJKLMNOPQRSTUV"));
    for(int i=0;i<2401;++i) {
        indices[i]=i<3?20-i:i-3;
        if(i==9) {indices[i]=-1;*p++=0;}
        else p+=snprintf(p,sizeof(rows)-(p-rows),"Item %d",indices[i])+1;
    }
    struct combo251 state={rows,"typed",indices,3,0};
    struct item251 item={2401,(const char*)&state};
    struct form251 f={&item,-2,0};
    struct binding251 b={&f,0,0};
    struct widget pane={0},arrow={.sub=&pane};
    for(int n=0;n<4;n++) {
        item.length=(int[]){2401,24,25,83}[n];
        state.maxRows=n==3?7:0;
        limit=state.maxRows?state.maxRows:24;
        visited=leaves=0;expected=rows;
        combo_rows251(&arrow,&item,&b);
        assert(arrow.enabled && !pane.count && !leaves);
        editable_rows251(&pane,&b);
        if(item.length>limit) assert(pane.count && !leaves);
        visit(&pane);
        assert(visited==item.length && leaves);
        item.length=0;
        b.comboPosted=1;
        combo_rows251(&arrow,&item,&b);
        assert(!pane.count && !arrow.enabled);
        b.comboPosted=0;
    }
    item.length=30;deny=1;
    editable_rows251(&pane,&b);
    assert(f.result==-1 && !pane.count);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'choices'
    subprocess.run(['cc','-x','c','-std=c99','-Werror','-Wall','-fsanitize=address,undefined',
                    '-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Verified editable selector demand, bounded ranges, ordering, invalidation and creation errors')
