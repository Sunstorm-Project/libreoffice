# SPDX-License-Identifier: MPL-2.0
"""Exercise native scrollbar lifetime and state changes with a failing Xt peer."""
from pathlib import Path
import subprocess
import tempfile

media=Path(__file__).resolve().parent.parent/'media251'
source=(media/'native-scroll251.inc').read_text()
binding=source[source.index('struct NativeScroll {'):source.index('/* X starts normal')]
implementation=source[source.index('static void scroll_changed('):source.index('#include "native-strip')]
code=r"""
#include "scroll251.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
typedef int Widget;
typedef void *XtPointer;
typedef struct {int reason,value;} XmScrollBarCallbackStruct;
enum {False,XmCR_DECREMENT,XmCR_INCREMENT,XmCR_PAGE_DECREMENT,XmCR_PAGE_INCREMENT};
static int display=1,ready=1,reject,created,live,updates,sizes,moves,flushes,maps;
static int native_register(void){return ready;}
static int pass_editor_keys251(Widget w){return w!=reject;}
static int embedded_shell251(const char *name,int w,int h,int resize){
    live++;
    return ++created;
}
#define XtCalloc calloc
#define XtFree free
#define XtVaCreateManagedWidget(n,c,s,...) ((s)+100)
#define XtAddCallback(...) ((void)0)
#define XtRemoveAllCallbacks(...) ((void)0)
#define XtRealizeWidget(...) ((void)0)
#define XUnmapWindow(...) ((void)0)
#define XReparentWindow(...) ((void)0)
#define XSync(...) ((void)0)
#define XtDestroyWidget(w) (--live)
#define XtVaSetValues(w,...) ((w)>100?++updates:++sizes)
#define XMoveResizeWindow(...) (++moves)
#define XtMapWidget(...) (++maps)
#define XFlush(...) (++flushes)
""" + binding + implementation + r"""
static int a,b,c,notified;
static void change(void *key,int value) {assert(key==&a && value==37);++notified;}
static void notify(void *key,int value,int reason){
    assert(key==&b && value==40 && reason==3);
    ++notified;
    sst251_scroll(key,NULL);
}
int main(void){
    struct Scroll251 s={1,2,16,300,0,1,0,100,10,25,1,10,7,change};
    XmScrollBarCallbackStruct event={XmCR_INCREMENT,37};
    struct NativeScroll *first,*third;
    assert(sst251_scroll(&a,&s));
    first=scrolls;
    reject=102;
    assert(!sst251_scroll(&b,&s));
    if(scrolls!=first || live!=1 || first->next){
        fprintf(stderr,"failed second scrollbar displaced its live sibling\n");
        return 1;
    }
    reject=0;
    assert(sst251_embedded_scroll_v1(&b,&s,0,notify));
    assert(sst251_scroll(&c,&s));
    third=first->next->next;
    assert(third && third->key==&c);
    s.parent=9;
    reject=5;
    assert(!sst251_embedded_scroll_v1(&b,&s,0,notify));
    assert(scrolls==first && first->next==third && !third->next && live==2);
    reject=0;
    assert(sst251_embedded_scroll_v1(&b,&s,0,notify));
    event.reason=XmCR_PAGE_DECREMENT;event.value=40;
    scroll_changed(0,third->next,&event);
    assert(notified==1 && !third->next && live==2);
    event.value=37;
    scroll_changed(0,first,&event);
    assert(notified==2 && first->state.value==37);
    s.parent=7;s.value=37;
    updates=sizes=moves=maps=flushes=0;
    assert(sst251_scroll(&a,&s));
    assert(!updates && !moves && !flushes);
    ++s.x;
    assert(sst251_scroll(&a,&s));
    assert(!updates && !sizes && moves==1 && !maps && flushes==1);
    ++s.h;
    assert(sst251_scroll(&a,&s));
    assert(!updates && sizes==1 && moves==2 && !maps && flushes==2);
    ++s.value;
    assert(sst251_scroll(&a,&s));
    assert(updates==1 && sizes==1 && moves==2 && !maps && flushes==3);
    assert(sst251_embedded_scroll_v1(&a,&s,1,NULL));
    assert(updates==2 && moves==2 && flushes==4);
    sst251_scroll(&a,NULL);
    sst251_scroll(&c,NULL);
    assert(!live && !scrolls);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    probe=Path(tmp)/'scroll'
    subprocess.run(['cc','-std=gnu89','-Werror','-fsanitize=address,undefined',
                    '-I'+str(media),'-x','c','-','-o',probe],input=code,text=True,check=True)
    subprocess.run([probe],check=True)
print('Verified sibling preservation, callback disposal and scrollbar update counts')
