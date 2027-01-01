"""Compile the actual Motif change handler with a fake widget surface on the host."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parent
src=(root/'native-form251.inc').read_text()
# The skip in sync_rows251 depends on mounted caption setters updating
# the actual widget before clearing the change bit.
model=(root/'owned251.hxx').read_text()
publish=model[model.index('    void publish251('):model.index('    void activate(Part251&')]
assert publish.index('p.operate(CONTROLVALUE251')<publish.index('if(caption) p.dirtyText=false;')
assert 'publish251(p,true);' in publish
ops=(root/'native-widgetops251.inc').read_text()
bound=ops[ops.index('static int bound_row251('):ops.index('static void skip_expose251(')]
control=ops[ops.index('case CONTROLVALUE251:'):ops.index('case LISTEN251:')]
assert 'a->text=value->caption;' in control and 'label251(target,a->text)' in control
assert 'return form_caption251(b->form,i);' in control
assert 'range_resources251(w,a);' in control
assert 'XmScaleSetValue(w,a->checked);' in control and 'busy_state251(w,a->checked);' in control
setters=(root/'owned251.py').read_text()
for token in ('part.percent=v;', 'part.active=true;', 'part.active=false;',
              'part.rangeState251().{field}=v;', 'part.rangeState251().page=b;'):
    assert token+'part.dirtyState=true;model->publish251(part);' in setters
assert 'XmScaleSetValue(scale,next);' in (root/'native-scale251.inc').read_text()
tiles=(root/'native-icon-grid251.inc').read_text()
navigation=tiles[tiles.index('static int enabled_row251'):tiles.index('static void tile_scroll251')]
selection=(root/'native-tree251.inc').read_text()
selection=selection[selection.index('static void sync_selection251'):]
scale=(root/'native-scale251.inc').read_text()
scale=scale[:scale.index('static void scale_input251')]
popup=(root/'native-combo-extra251.inc').read_text()
popup=popup[:popup.index('static void combo_pick251')]
editing=(root/'native-edit251.inc').read_text()
editing=editing[editing.index('static int edit_op251'):]
calendar=(root/'native-calendar251.inc').read_text()
calendar=calendar[calendar.index('struct calendar_ui251 {'):calendar.index('static void calendar_key251(')]
layout=(root/'native-layout251.inc').read_text()
expand=layout[layout.index('static int expand_row251'):layout.index('static int sensitive_row251')]
managed=(root/'native-managed-view251.inc').read_text()
viewStruct=managed[managed.index('struct managed_view251 {'):managed.index('static void sync_change251')]
viewScroll=managed[managed.index('static void view_scrolled251'):managed.index('static void view_wheel251')]
def section(a,b):
    return src[src.index(a):src.index(b)]
test=r'''
#include "form251.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>
typedef struct widget { int enabled,checked,pos,managed; } *Widget;
typedef void *XtPointer;
#define False 0
#define tile_sync251(...) abort()
#define restore_cursor251(...) (abort(),0)
typedef int Boolean;
typedef unsigned long KeySym;
typedef unsigned long Time,EventMask,XtIntervalId;
typedef int XmTextPosition;
typedef unsigned short Dimension;
typedef struct {
    int type;
    struct {unsigned state; KeySym sym; Time time; KeySym other;} xkey;
    struct {unsigned button,state;int x,y;Time time;} xbutton;
    struct {int mode,detail;} xfocus;
    struct {unsigned state;int x,y;} xmotion;
    struct {int width,height;} xconfigure;
} XEvent;
enum {KeyPress=2, ButtonRelease=5, Button1=1, ShiftMask=1, ControlMask=4, Mod1Mask=8, XK_Return=13, XK_KP_Enter=14};
#define XLookupKeysym(key,index) ((key)->sym)
typedef struct { int item_position,reason,selected_item_count; int *selected_item_positions; XEvent *event; } XmListCallbackStruct;
typedef struct { int reason,value; } XmScrollBarCallbackStruct;
typedef struct { int click_count; } XmPushButtonCallbackStruct;
typedef void *XmString;
struct widget_binding251 {
    int watchingRows,rowPlusOne,lastInsert;
    Widget w;
    struct managed_view251 *view,*observer;
    EventMask inputMask;
    XtIntervalId caretTimer;
    int inputFlags,lastWidth,lastHeight;
    XmTextPosition lastCaret;
    Time pressTime;
    int pressButton,pressX,pressY,pressCount;
    struct form251 *form;
    struct widgetops251 *state;
    char *insertBuffer;
};
enum {XmBROWSE_SELECT,XmMULTIPLE_SELECT,XmEXTENDED_SELECT,
      XmCR_DECREMENT,XmCR_INCREMENT,XmCR_PAGE_DECREMENT,XmCR_PAGE_INCREMENT,
      XmCR_DRAG,XmCR_VALUE_CHANGED,XmCR_DEFAULT_ACTION,XmCR_EXTENDED_SELECT,XmARROW_UP};
#define XmNvalue 1
#define XmNselectionPolicy 2
#define XmNuserData 3
#define XmNarrowDirection 4
#define XmNsubMenuId 5
#define XtVaGetValues(w,k,v,end) do {if((k)==XmNselectionPolicy) *(unsigned char*)(v)=XmBROWSE_SELECT; else if((k)==XmNvalue || (k)==XmNuserData) *(int*)(v)=(w)->pos; else abort();}while(0)
#define XtVaSetValues(...) abort()
#define XmListDeselectPos(...) abort()
#define XtParent(w) (w)
static struct widget expander;
#define XtNameToWidget(w,name) (!strcmp(name,"expand")?&expander:(abort(),(Widget)0))
#define XtIsManaged(w) ((w)->managed)
#define XtManageChild(w) do {assert(!(w)->managed);(w)->managed=1;} while(0)
#define XtUnmanageChild(w) do {assert((w)->managed);(w)->managed=0;} while(0)
static int fieldReads,fieldWrites;
#define XmTextFieldSetString(w,s) do {++fieldWrites;(w)->pos=strlen(s);}while(0)
#define XmTextFieldSetInsertionPosition(w,n) ((w)->pos=(n))
#define XmTextFieldGetLastPosition(w) ((w)->pos)
#define XmTextGetString(...) (abort(),NULL)
#define XmIsTextField(...) (abort(),0)
static int meterWrites,busyWrites;
#define XmScaleSetValue(...) (++meterWrites)
#define XmListDeleteAllItems(...) abort()
#define XmListAddItemUnselected(...) abort()
#define XmStringFree(...) abort()
#define fill_rows251(...) (abort(),0)
#define column_row251(...) (abort(),NULL)
#define watch_rows251(...) abort()
#define queue_rows251(...) abort()
#define busy_state251(...) (++busyWrites)
static int mixedChecks,captionChecks,labelWrites,toggleWrites,wrapped;
#define mixed_state251(handle,value) (++mixedChecks)
#define show_page251(...) abort()
#define refresh_pane251(...) (abort(),0)
#define combo_rows251(...) abort()
#define update_calendar251(...) abort()
#define wrap_label251(...) (++wrapped)
#define button_icon251(...) (abort(),0)
static int ranges;
#define range_resources251(w,a) (++ranges)
#define XmListPosSelected(w,i) ((w)->pos==(i))
#define XmListDeselectAllItems(w) ((w)->pos=0)
#define XmListSelectPos(w,i,notify) do {assert(!(notify)); (w)->pos=(i);}while(0)
#define XmListSetPos(w,i) assert((w)->pos==(i))
#define XmTextFieldGetString(w) (++fieldReads,(char*)NULL)
#define XtFree(s) free(s)
#define XmToggleButtonGetState(w) ((w)->checked)
#define XmToggleButtonSetState(w,v,notify) do { assert(!(notify)); ++toggleWrites; (w)->checked=(v); } while(0)
#define XtSetSensitive(w,v) ((w)->enabled=(v))
#define label251(w,s) (++labelWrites,0)
#define form_caption251(f,i) (++captionChecks,1)
''' + section('struct form251 {','static int label251') + navigation + scale + expand + selection + section('static struct form251 *live_form251;', 'void sst251_indicator_v1') + 'static void sync_rows251(struct form251 *,int,int);\n' + section('static void sync_change251(struct form251 *,int,int);', 'static void spin_commit251') + r'''
typedef unsigned long Window;
#define True 1
#define XtIsRealized(w) ((w)!=NULL)
#define XtMapWidget(w) ((w)->managed=1)
#define XtUnmapWidget(w) ((w)->managed=0)
static Widget grabs[8];
static int ngrab;
static void XtAddGrab(Widget w,int exclusive,int spring) {
    assert(ngrab<8 && exclusive && !spring);
    for(int i=0;i<ngrab;i++) assert(grabs[i]!=w);
    grabs[ngrab++]=w;
}
static void XtRemoveGrab(Widget w) {
    while(ngrab) if(grabs[--ngrab]==w) return;
    abort();
}
static struct {Widget shell;} prompt,*pending_prompt251;
''' + section('struct form_session251 {','static struct form_session251 *top_session251') + section('static void restore_grabs251(struct form251 *,struct form251 *);','#include "native-collapse251.inc"') + section('static void restore_grabs251(struct form251 *f,','static void unlink_form251') + r'''
static void modal_order(void) {
    struct widget shells[4]={0};
    struct form_session251 sessions[5]={0};
    for(int i=0;i<3;i++) {
        struct form_session251 *s=sessions+i;
        s->shell=shells+i;
        link_session251(s);
        modal_grab251(s,1);
    }
    prompt.shell=shells+3;
    pending_prompt251=&prompt;
    XtAddGrab(prompt.shell,True,False);
    sessions[3].embedded=sessions[4].embedded=1;
    link_session251(sessions+3);link_session251(sessions+4);
    assert(live_form251==&sessions[2].f && sessions[0].f.older==&sessions[3].f);
    assert(sessions[3].f.older==&sessions[4].f && !sessions[4].f.older && ngrab==4);
    assert(map_session251(shells+1,0));
    assert(ngrab==3 && grabs[0]==shells && grabs[1]==shells+2 && grabs[2]==shells+3);
    assert(map_session251(shells+1,1));
    assert(ngrab==4 && shells[1].managed);
    for(int i=0;i<4;i++) assert(grabs[i]==shells+i);
    XtRemoveGrab(prompt.shell);
    pending_prompt251=NULL;
    sessions[2].popup=1;
    assert(map_session251(shells+2,0) && sessions[2].f.result==DISMISS251);
    assert(ngrab==3);
    XtRemoveGrab(shells);
    live_form251=NULL;
}
typedef struct {char *ptr;int length;} proposed;
typedef struct {int doit,startPos,endPos; XEvent *event; proposed *text;} XmTextVerifyCallbackStruct;
#define XtMalloc(n) malloc(n)
#include "native-mask251.inc"
static int filtered;
static int insertion(void *data,int index,const char *value,int operation) {
    const struct insert251 *in=(const struct insert251*)value;
    assert(index==0 && operation==ENTRY_INSERT251);
    ++filtered;
    if(in->bytes[0]=='!') return 0;
    if(in->bytes[0]=='x') in->replace(in->context,"first",5);
    else if(in->length>1) in->replace(in->context,"Z",1);
    return 1;
}
static int masked(void *context,int start,int end,const char *text,int n) {
    assert(!start && !end);
    if(n) assert(n==1 && *text=='Z');
    return n;
}
static void verify_insertion(void) {
    struct widget field={0};
    struct item251 item={.kind=FIELD251};
    struct layout251 layout={.count=1};
    struct form251 form={.items=&item,.count=1,.result=-2,.layout=&layout,.change=insertion};
    struct edit251 edit={.stage=masked};
    struct widgetops251 state={0};
    struct widget_binding251 b={.rowPlusOne=1,.form=&form,.state=&state};
    char bytes[]="abc";
    proposed text={bytes,3};
    XmTextVerifyCallbackStruct call={1,0,0,NULL,&text};
    live_form251=&form;
    form.updating=1;
    mask_input251(&field,&b,&call);
    assert(!filtered && call.doit && text.length==3);
    form.updating=0;
    mask_input251(&field,&b,&call);
    assert(filtered==1 && call.doit && text.length==1 && *text.ptr=='Z');
    *bytes='!';
    mask_input251(&field,&b,&call);
    assert(!call.doit && filtered==2);
    call.doit=1;*bytes='x';item.kind=SPIN251;
    mask_input251(&field,&b,&call);
    assert(call.doit && text.length==5 && !memcmp(text.ptr,"first",5));
    free(b.insertBuffer);b.insertBuffer=NULL;
    text.ptr=bytes;*bytes='a';text.length=3;item.kind=FIELD251;
    state.edit=&edit;
    mask_input251(&field,&b,&call);
    assert(call.doit && b.lastInsert && filtered==4 && text.length==1 && *bytes=='*');
    text.length=0;
    mask_input251(&field,&b,&call);
    assert(call.doit && !b.lastInsert && filtered==4);
    item.kind=COMBO251;state.edit=NULL;*bytes='a';text.length=3;
    mask_input251(&field,&b,&call);
    assert(call.doit && filtered==5 && text.length==1 && *bytes=='Z' && b.lastInsert);
    field.pos=4;
    mask_input251(&field,&b,&call);
    assert(call.doit && filtered==6 && !b.lastInsert);
    *bytes='!';
    mask_input251(&field,&b,&call);
    assert(!call.doit && filtered==7);
    call.doit=1;layout.value=1;
    memcpy(bytes,"a\r\n",3);text.length=3;
    mask_input251(&field,&b,&call);
    assert(call.doit && filtered==8 && text.length==1 && *bytes=='a');
    memcpy(bytes,"\nb",2);text.length=2;
    mask_input251(&field,&b,&call);
    assert(!call.doit && filtered==8);
    live_form251=NULL;
}
/* Exercise the real Xt input path and the boundary between handlers that
   consume events and those that allow native widget translations. */
enum {KeyRelease=3,ButtonPress=4,MotionNotify=6,FocusIn=9,FocusOut=10,MapNotify=19,
    ConfigureNotify=22,NotifyGrab=1,NotifyUngrab=2,NotifyInferior=2,Button3=3,
    XK_Menu=0xff67,XK_F10=0xffc7,XK_Multi_key=0xff20,
    KeyPressMask=1,KeyReleaseMask=2,ButtonPressMask=4,ButtonReleaseMask=8,
    PointerMotionMask=16,StructureNotifyMask=32,FocusChangeMask=64};
#define XLookupString(key,text,len,out,compose) (*(out)=(key)->sym,0)
#define XtGetMultiClickTime(display) 400
#define XmIsText(w) 1
#define XmTextGetInsertionPosition(w) ((w)->pos)
#define XmTextFieldGetInsertionPosition(w) ((w)->pos)
#define XtAppAddTimeOut(ctx,delay,cb,data) 13
#define XtRemoveTimeOut(t) assert((t)==13)
#define XtAddCallback(...) ((void)0)
#define XtRemoveCallback(...) ((void)0)
#define XtInsertEventHandler(...) ((void)0)
#define XtRemoveEventHandler(...) ((void)0)
#define XmNwidth 7
#define XmNheight 8
#undef XtVaGetValues
#define XtVaGetValues(...) abort()
#include "sunkeys251.h"
#define NoSymbol 0
#include "native-input251.inc"
static int inputCount,inputResult;
static struct input251 lastInput;
static int take_input(void *model,int row,const char *data,int active) {
    assert(row==INPUT_ROW251 && !active);
    lastInput=*(const struct input251*)data;
    ++inputCount;
    if(inputResult<0) live_form251=NULL;
    return inputResult;
}
static void verify_input(void) {
    struct widget w={0};
    struct widgetops251 ops={.inputFlags=ENTERFOCUS251|ALLOCATE251|COMMAND251|
        PRESSMOUSE251|CARET251},root={.inputFlags=PRESSKEY251};
    struct layout251 layout={.parent=-1,.ops=&ops};
    struct item251 item={.kind=FIELD251};
    struct form251 form={.layout=&layout,.items=&item,.count=1,.rootOps=&root,
        .change=take_input,.result=-2,.widgets=(Widget[]){&w}};
    struct widget_binding251 b={.form=&form,.w=&w,.state=&ops,.rowPlusOne=1};
    Boolean dispatch=1;
    XEvent e={.type=FocusIn};
    ops.handle=&b;
    live_form251=&form;
    listen_form251(&form);
    assert((b.inputFlags&PRESSKEY251) && !(b.inputMask&PointerMotionMask));
    inputResult=INPUT_IDLE251;
    e.xfocus.mode=NotifyGrab;
    weld_input251(&w,&b,&e,&dispatch);
    assert(!inputCount);
    e.xfocus.mode=0;
    weld_input251(&w,&b,&e,&dispatch);
    assert(dispatch && inputCount==1 && lastInput.kind==ENTERFOCUS251 && lastInput.row==0);
    e.type=ConfigureNotify;e.xconfigure.width=120;e.xconfigure.height=60;
    weld_input251(&w,&b,&e,&dispatch);
    weld_input251(&w,&b,&e,&dispatch);
    assert(inputCount==2 && lastInput.kind==ALLOCATE251 && lastInput.x==120 && lastInput.y==60);
    e.type=KeyPress;e.xkey.sym=XK_Multi_key;
    weld_input251(&w,&b,&e,&dispatch);
    assert(inputCount==2 && dispatch);
    inputResult=INPUT_CONSUMED251;
    e.xkey.sym=XK_F10;e.xkey.state=ShiftMask;
    weld_input251(&w,&b,&e,&dispatch);
    assert(!dispatch && lastInput.kind==COMMAND251 && !lastInput.button);
    e.type=ButtonPress;e.xbutton.button=Button3;e.xbutton.x=24;e.xbutton.y=16;
    dispatch=1;weld_input251(&w,&b,&e,&dispatch);
    assert(!dispatch && lastInput.kind==COMMAND251 && lastInput.button==3 && lastInput.x==24);
    e.xbutton.button=1;e.xbutton.time=100;
    dispatch=1;weld_input251(&w,&b,&e,&dispatch);
    assert(!dispatch && lastInput.clicks==1);
    e.xbutton.time=200;
    dispatch=1;weld_input251(&w,&b,&e,&dispatch);
    assert(!dispatch && lastInput.clicks==2);
    w.pos=9;caret_proposed251(&w,&b,NULL);
    XtIntervalId id=b.caretTimer;
    assert(id==13);
    caret_changed251(&b,&id);
    assert(!b.caretTimer && lastInput.kind==CARET251);
    inputResult=-1;e.type=KeyPress;e.xkey.sym=XK_Return;e.xkey.state=0;
    dispatch=1;weld_input251(&w,&b,&e,&dispatch);
    assert(!live_form251 && !dispatch && lastInput.kind==PRESSKEY251);
    listen_widget251(&b,0);
    assert(!b.inputMask);
}
/* The real native clipboard router, with the two Motif APIs recorded
   independently. Deliberately keep application text out of this interface. */
enum {Mod4Mask=64,XK_Insert=0xff63,XK_Delete=0xffff,XK_c='c',XK_C='C',
      XK_x='x',XK_X='X',XK_v='v',XK_V='V'};
#undef XmIsText
#undef XmIsTextField
#undef XLookupKeysym
#define XLookupKeysym(key,index) ((index)==2?(key)->other:(key)->sym)
#define XmIsText(w) ((w)->managed==2)
#define XmIsTextField(w) ((w)->managed==1)
#define XtIsSensitive(w) ((w)->enabled)
#define XmTextGetEditable(w) ((w)->checked)
#define XmTextFieldGetEditable(w) ((w)->checked)
static int transfers,transferKind;
static Time transferTime;
static void transfer(int code,Time t) {++transfers;transferKind=code;transferTime=t;}
#define XmTextCopy(w,t) transfer(10,t)
#define XmTextCut(w,t) transfer(11,t)
#define XmTextPaste(w) transfer(12,0)
#define XmTextFieldCopy(w,t) transfer(20,t)
#define XmTextFieldCut(w,t) transfer(21,t)
#define XmTextFieldPaste(w) transfer(22,0)
#include "native-clipboard251.inc"
static void verify_clipboard(void) {
    struct widget w={.managed=1,.checked=1,.enabled=1};
    struct edit251 edit={0};
    struct widgetops251 state={.edit=&edit};
    struct form251 form={.result=-2};
    struct widget_binding251 b={.state=&state,.w=&w,.form=&form};
    XEvent e={.type=KeyPress,.xkey={0,0xffcd,129,0x1005ff72}};
    Boolean dispatch=1;
    live_form251=&form;
    clipboard_input251(&w,&b,&e,&dispatch);
    assert(!dispatch && transfers==1 && transferKind==20 && transferTime==129);
    clipboard_input251(&w,&b,&e,&dispatch);
    assert(transfers==1);
    e.xkey.other=0;dispatch=1;
    clipboard_input251(&w,&b,&e,&dispatch);
    assert(dispatch && transfers==1);
    assert(clipboard_key251(0xffcf,0x1005ff74,0)==PASTE251);
    assert(clipboard_key251(0xffd1,0x1005ff75,0)==CUT251);
    assert(!clipboard_key251(0xffcc,0x1005ff71,0));
    assert(!clipboard_key251(XK_Multi_key,0,0));
    assert(!clipboard_key251(XK_c,0,ControlMask|Mod1Mask));
    assert(clipboard_key251(XK_Insert,0,ControlMask)==COPY251);
    assert(clipboard_key251(XK_Insert,0,ShiftMask)==PASTE251);
    assert(clipboard_key251(XK_Delete,0,ShiftMask)==CUT251);
    assert(text_clipboard251(&b,CUT251,130) && transferKind==21 && transferTime==130);
    edit.stage=masked;
    assert(text_clipboard251(&b,COPY251,131) && text_clipboard251(&b,CUT251,131));
    assert(transfers==2);
    assert(text_clipboard251(&b,PASTE251,0) && transfers==3 && transferKind==22);
    edit.stage=NULL;w.managed=2;w.checked=0;
    assert(text_clipboard251(&b,CUT251,132) && text_clipboard251(&b,PASTE251,0));
    assert(transfers==3 && text_clipboard251(&b,COPY251,133) && transferKind==10);
    w.checked=1;e.xkey.sym=XK_x;e.xkey.state=ControlMask;
    clipboard_input251(&w,&b,&e,&dispatch);
    assert(!dispatch && transferKind==11 && transfers==5);
    assert(text_clipboard251(&b,PASTE251,0) && transfers==6 && transferKind==12);
    live_form251=NULL;
    dispatch=1;clipboard_input251(&w,&b,&e,&dispatch);
    assert(dispatch && transfers==6);
}
#define XmTextSetString(w,s) XmTextFieldSetString(w,s)
#define XmTextGetSelectionPosition(w,a,c) (0)
#define XmTextFieldGetSelectionPosition(w,a,c) (0)
#define XmTextClearSelection(...) ((void)0)
#define XmTextFieldClearSelection(...) ((void)0)
#define XmTextSetSelection(...) ((void)0)
#define XmTextFieldSetSelection(...) ((void)0)
#define XmTextSetInsertionPosition(w,n) ((w)->pos=(n))
''' + editing + r'''
typedef struct {int reason;} XmAnyCallbackStruct;
enum {XmCR_MAP=101,XmCR_UNMAP};
''' + popup + r'''
static int popupCalls;
static int popup_event(void *model,int index,const char *value,int active) {
    struct binding251 *b=(struct binding251*)model;
    assert(index==COMBO_POPUP_ROW251 && !value && !active);
    assert(b->comboPosted==!(popupCalls%2));
    if(++popupCalls==3) {live_form251=NULL;return -1;}
    return INPUT_IDLE251;
}
static void verify_popup_events(void) {
    struct binding251 binding={0};
    struct form251 f={.result=-2,.model=&binding,.change=popup_event};
    XmAnyCallbackStruct event={XmCR_MAP};
    binding.form=&f;live_form251=&f;
    combo_popup251(NULL,&binding,&event);
    combo_popup251(NULL,&binding,&event);
    assert(popupCalls==1 && binding.comboPosted);
    event.reason=XmCR_UNMAP;
    combo_popup251(NULL,&binding,&event);
    assert(popupCalls==2 && !binding.comboPosted);
    event.reason=XmCR_MAP;
    combo_popup251(NULL,&binding,&event);
    assert(popupCalls==3 && !live_form251);
    event.reason=XmCR_UNMAP;
    combo_popup251(NULL,&binding,&event);
    assert(popupCalls==3);
}
static int bound_op(void *data,int op,int *args) { abort(); }
static void verify_direct_changes(void) {
    struct widget widgets[9]={0};
    Widget ptrs[9];
    struct item251 items[9]={0};
    struct layout251 layout[9]={0};
    struct widgetops251 state[9]={0};
    int kinds[]={LABEL251,CHECK251,RADIO251,TOGGLE251,ACTION251,LINK251,PUSH251,MENU251,GROUPBOX251};
    struct form251 f={.count=9,.items=items,.widgets=ptrs,.layout=layout,.result=-2};
    struct style251 style={.wrap=1};
    struct canvas251 icon={0};
    for(int i=0;i<9;++i) {
        ptrs[i]=&widgets[i];
        items[i]=(struct item251){.kind=kinds[i],.text="~Widget",.enabled=1};
        state[i].handle=ptrs[i];state[i].op=bound_op;
        layout[i].ops=&state[i];
    }
    layout[8].frame=1;
    labelWrites=captionChecks=toggleWrites=mixedChecks=wrapped=0;
    for(int i=0;i<100;++i) sync_change251(&f,0,1);
    assert(labelWrites==0 && toggleWrites==0 && captionChecks==800 && mixedChecks==100);
    items[1].checked=1;items[2].checked=1;items[3].checked=1;
    items[0].enabled=0;
    sync_change251(&f,0,1);
    assert(toggleWrites==3 && !widgets[0].enabled && captionChecks==808);
    items[1].checked=2;
    sync_change251(&f,0,1);
    assert(toggleWrites==4 && !widgets[1].checked && mixedChecks==102);
    state[0].style=&style;state[6].icon=&icon;state[4].handle=NULL;
    state[5].op=NULL;layout[7].ops=NULL;
    sync_change251(&f,0,1);
    assert(labelWrites==4 && wrapped==1 && toggleWrites==4);
    style.wrap=0;
    sync_change251(&f,0,1);
    assert(labelWrites==9 && wrapped==1 && f.result==-2);
    f.count=4;
    items[0].kind=RANGE251;items[1].kind=SCROLL251;
    items[2].kind=METER251;items[3].kind=BUSY251;
    for(int i=0;i<100;++i) sync_change251(&f,0,1);
    assert(!ranges && !meterWrites && !busyWrites);
    f.layout=NULL;
    sync_change251(&f,0,1);
    assert(ranges==2 && meterWrites==1 && busyWrites==1);
    ranges=meterWrites=busyWrites=0;
}
static void verify_text_changes(void) {
    struct widget widgets[4]={{.managed=1},{.managed=1},{.managed=2},{.managed=1}};
    Widget ptrs[]={widgets,widgets+1,widgets+2,widgets+3};
    struct combo251 combo={.entry="match"};
    struct item251 items[4]={{.kind=FIELD251},{.kind=SPIN251},{.kind=MULTILINE251},
        {.kind=COMBO251,.enabled=1,.text=(const char*)&combo}};
    struct layout251 layout[4]={0};
    struct form251 form={.count=4,.items=items,.widgets=ptrs,.layout=layout,.result=-2};
    struct edit251 edit={.value="1.25"};
    struct widgetops251 state={.edit=&edit};
    struct widget_binding251 b={.form=&form,.rowPlusOne=2,.state=&state,.w=widgets+1};
    int reads=fieldReads,writes=fieldWrites;
    sync_change251(&form,0,1);
    assert(fieldReads==reads && fieldWrites==writes);
    form.updating=1;
    assert(edit_op251(&b,WRITETEXT251) && form.updating);
    assert(items[1].text==edit.value && fieldWrites==writes+1);
    form.updating=0;
    items[3].select_all=COMBO_TEXT251;
    sync_change251(&form,0,1);
    assert(!items[3].select_all && widgets[3].pos==5 && !form.updating);
    sync_change251(&form,0,1);
    assert(fieldReads==reads && fieldWrites==writes+2);
    b.rowPlusOne=4;b.w=widgets+3;
    items[3].select_all=COMBO_ROWS251|COMBO_TEXT251;
    assert(edit_op251(&b,WRITETEXT251));
    assert(items[3].select_all==COMBO_ROWS251 && items[3].text==(const char*)&combo);
}
struct collapsed251 {Dimension width,height;};
static int geometryReads,denyGeometry;
static int invoke_window251(struct form_session251 *s,int operation) {
    assert(operation==WREAD251);
    ++geometryReads;
    if(denyGeometry) return 0;
    s->window->placed=1;
    s->window->width=1114;
    s->window->height=550;
    return 1;
}
''' + section('static int retire_geometry251(', 'static void retire_form251(') + r'''
static void verify_geometry(struct form_session251 *session) {
    /* A measured Font page must not override the next page's request. */
    struct window251 window={.width=1114,.height=550};
    struct collapsed251 collapsed={710,627};
    session->window=&window;
    assert(retire_geometry251(session));
    assert(!geometryReads && !window.width && !window.height && !window.placed);
    session->requestedHeight=700;
    window.width=1114;window.height=550;
    assert(retire_geometry251(session));
    assert(!geometryReads && !window.width && window.height==700);
    session->requestedWidth=560;session->requestedHeight=0;
    window.x=100;window.y=70;window.placed=1;
    assert(retire_geometry251(session));
    assert(!geometryReads && window.width==560 && !window.height &&
           window.placed && window.x==100 && window.y==70);
    window.resizable=1;
    assert(retire_geometry251(session));
    assert(geometryReads==1 && window.width==1114 && window.height==550);
    session->remount=window.resizable=0;
    session->collapsed=&collapsed;
    assert(retire_geometry251(session));
    assert(geometryReads==2 && window.width==710 && window.height==627);
    session->collapsed=NULL;
    denyGeometry=1;
    assert(!retire_geometry251(session));
    session->embedded=1;
    assert(retire_geometry251(session) && geometryReads==3);
    session->window=NULL;session->embedded=denyGeometry=0;
}
static Widget currentFocus;
#define XmGetFocusWidget(shell) currentFocus
static Widget optionOwner,entryOwner,choiceArrow,optionButton;
#undef XtParent
#define XtParent(w) ((w)==optionButton?optionOwner:NULL)
#define XmOptionButtonGadget(w) ((w)==optionOwner?optionButton:NULL)
#undef XtVaGetValues
#define XtVaGetValues(w,k,v,end) do {assert((w)==entryOwner && (k)==XmNuserData);*(v)=choiceArrow;} while(0)
''' + viewStruct + viewScroll + section('static Widget choice_button251(', '#include "native-widgetops251.inc"') + section('static int remember_form251(struct form251 *f) {','static void drain_form251') + r'''
static int topRow,scrollEvents;
static int remember_op(void *ptr,int op,int *args) {
    struct widget_binding251 *b=ptr;
    if(op==LISTREAD251) {args[0]=12;args[1]=6;return 1;}
    if(op==READTEXT251) {
        b->state->edit->anchor=4;
        b->state->edit->cursor=9;
        return 1;
    }
    if(op==READAXIS251) {
        b->state->axes[*args].value=17+*args;
        return 1;
    }
    return 0;
}
static int remember_change(void *data,int index,const char *value,int active) {
    if(index==REMEMBER_LIST251) {
        assert(active==0);
        topRow=*(const int*)value;
        return 1;
    }
    if(index==REMEMBER_FIELD251) {assert(active==1 && !value);return 1;}
    assert(index==2 && active==20 && value && *value=='V');
    ++scrollEvents;
    return REMOUNT251;
}
static void verify_remount(void) {
    struct widget widgets[4]={0};
    Widget ptrs[]={widgets,widgets+1,widgets+2,widgets+3};
    struct layout251 layout[4]={0};
    struct widget_binding251 binds[4]={0};
    struct item251 items[4]={{.kind=LIST251,.length=25},{.kind=FIELD251,.enabled=1},
        {.kind=VIEW251},{.kind=VIEW251}};
    struct edit251 edit={0};
    struct adjustment251 managedAxes[2]={0},observedAxes[2]={0};
    struct widgetops251 root={0},ops[4]={0};
    struct form_session251 session={0};
    struct form251 *f=&session.f;
    struct binding251 owner={f,2};
    struct managed_view251 view={.binding=&owner,.bar={widgets,widgets+1}};
    struct managed_view251 observer={.bar={NULL,widgets+3}};
    *f=(struct form251){.rootOps=&root,.layout=layout,.count=4,.items=items,.widgets=ptrs,
        .change=remember_change,.result=-2};
    for(int i=0;i<4;i++) {
        layout[i].ops=ops+i;
        ops[i].handle=binds+i;
        ops[i].op=remember_op;
        binds[i].state=ops+i;
    }
    ops[0].inputFlags=INITIAL251|PRESSKEY251;
    ops[1].edit=&edit;ops[1].canFocus=1;
    ops[2].axes=managedAxes;binds[2].view=&view;
    ops[3].axes=observedAxes;binds[3].observer=&observer;
    widgets[1].managed=1; /* XmTextField in this fixture */
    currentFocus=widgets+1;
    assert(remember_form251(f));
    verify_geometry(&session);
    assert(topRow==12 && edit.positioned && edit.cursor==9 && edit.anchor==4);
    assert(ops[0].inputFlags==PRESSKEY251 && ops[1].inputFlags==INITIAL251);
    assert(managedAxes[0].mask==31 && managedAxes[1].value==18);
    assert(!observedAxes[0].mask && observedAxes[1].mask==1);
    session.embedded=1;f->rootOps=NULL;
    topRow=0;edit.positioned=edit.cursor=edit.anchor=0;
    managedAxes[0].mask=observedAxes[1].mask=0;
    assert(remember_form251(f));
    assert(topRow==12 && edit.positioned && edit.cursor==9 && edit.anchor==4);
    assert(managedAxes[0].mask==31 && observedAxes[1].mask==1);
    /* XmGetFocusWidget can return either of the two private gadgets.
       Verify an unrelated sibling and an insensitive row cannot steal
       the previously selected target during a remount. */
    {
        struct widget arrow={0},button={0},sibling={0};
        entryOwner=widgets+1;choiceArrow=&arrow;
        optionOwner=widgets+3;optionButton=&button;
        items[1].kind=items[3].kind=COMBO251;
        ops[3].canFocus=items[3].enabled=1;
        currentFocus=optionButton;
        assert(remember_form251(f));
        assert(!(ops[1].inputFlags&INITIAL251) && (ops[3].inputFlags&INITIAL251));
        currentFocus=&sibling;
        assert(remember_form251(f) && (ops[3].inputFlags&INITIAL251));
        currentFocus=choiceArrow;
        items[1].enabled=0;
        assert(remember_form251(f) && (ops[3].inputFlags&INITIAL251));
        items[1].enabled=1;
        edit.positioned=edit.cursor=edit.anchor=0;
        assert(remember_form251(f));
        assert(!(ops[3].inputFlags&INITIAL251) && (ops[1].inputFlags&INITIAL251));
        assert(edit.positioned && edit.cursor==9 && edit.anchor==4);
        items[1].kind=FIELD251;items[3].kind=VIEW251;
        currentFocus=entryOwner;
        entryOwner=choiceArrow=optionOwner=optionButton=NULL;
    }
    session.embedded=0;f->rootOps=&root;
    live_form251=f;
    XmScrollBarCallbackStruct event={.value=19};
    view_scrolled251(widgets+1,&view,&event);
    assert(!scrollEvents && view.last[1]==19);
    ops[2].inputFlags|=SCROLLSIGNAL251;
    view_scrolled251(widgets+1,&view,&event);
    assert(!scrollEvents);
    event.value=20;
    view_scrolled251(widgets+1,&view,&event);
    assert(scrollEvents==1 && f->result==REMOUNT251);
    live_form251=NULL;
    currentFocus=NULL;
}
#undef XtParent
#define XtParent(w) (w)
#undef XtVaGetValues
#define XtVaGetValues(...) abort()
static int clicks,activation;
static int activate(void *data,int i,const char *value,int state) {
    assert(i==35 && !value && state==ENTRY_ACTIVATE251);
    ++clicks;
    return activation;
}
static int change(void *data,int i,const char *value,int state) {
    struct item251 *a=data;
    assert(!value && i==35);
    ++clicks;
    a[0].checked=0;
    a[35].checked=1;
    a[36].enabled=0;
    return 1;
}
static int row;
static int browse(void *data,int i,const char *value,int state) {
    struct item251 *a=data;
    assert(i==35 && !value && state==row);
    a[i].checked=row;
    a[36].checked=-1;
    return 1;
}
static int toggle_column(void *data,int i,const char *value,int state) {
    assert(i==35 && state==4 && value && *value=='T');
    assert(((const struct celltoggle251 *)value)->column==32766);
    return 1;
}
static int scroll(void *data,int i,const char *value,int state) {
    assert(i==35 && state==17 && value && !strcmp(value,"4"));
    return 1;
}
static int remount(void *data,int i,const char *value,int state) {
    assert(i==35 && !value && state==2);
    return REMOUNT251;
}
static int dispose(void *data,int i,const char *value,int state) {
    free(live_form251);
    live_form251=NULL;
    return -1;
}
#include <stdio.h>
#undef update_calendar251
#undef XtVaGetValues
#undef XtVaSetValues
#undef label251
static int captions251,shadows251;
static struct calendar_ui251 *calendarFixture;
#define XtVaGetValues(w,key,out,end) (*(out)=calendarFixture)
#define XtVaSetValues(w,key,value,end) do {++shadows251;(w)->checked=(value);}while(0)
#define label251(w,text) do {assert((w) && *(text));++captions251;}while(0)
enum {XK_Left=1000,XK_Right,XK_Up,XK_Down,XK_Home,XK_End,XK_Prior,XK_Next};
''' + calendar + section('static int spin_step251(', 'static void spin_key251(') + r'''
static void calendar_cases251(void) {
    struct widget buttons[45]={0};
    struct calendar_ui251 ui={0};
    struct calendar251 cal={2024,2,28,3,29};
    struct item251 item={.kind=CALENDAR251,.text=(const char*)&cal};
    calendarFixture=&ui;
    ui.nav[0]=buttons;ui.nav[1]=buttons+1;ui.month=buttons+2;
    for(int i=0;i<42;i++) ui.days[i]=buttons+3+i;
    update_calendar251(NULL,&item);
    assert(captions251==43 && shadows251==1 && ui.days[30]->checked);
    assert(!ui.days[2]->enabled && ui.days[3]->enabled && ui.days[31]->enabled && !ui.days[32]->enabled);
    update_calendar251(NULL,&item);
    assert(captions251==43 && shadows251==1);
    cal.day=29;
    update_calendar251(NULL,&item);
    assert(captions251==43 && shadows251==3 && !ui.days[30]->checked && ui.days[31]->checked);
    cal=(struct calendar251){1,1,1,0,31};
    update_calendar251(NULL,&item);
    assert(!ui.nav[0]->enabled && ui.nav[1]->enabled && ui.days[0]->checked);
    cal=(struct calendar251){9999,12,31,2,31};
    update_calendar251(NULL,&item);
    assert(ui.nav[0]->enabled && !ui.nav[1]->enabled && ui.days[32]->checked);
    assert(calendar_action251(XK_Return,32)==CAL_ACCEPT251+32);
    assert(calendar_action251(XK_KP_Enter,2)==CAL_ACCEPT251+2);
    assert(calendar_action251(XK_Left,1)==CAL_LEFT251 && calendar_action251(XK_Next,1)==CAL_NEXT251);
    assert(!calendar_action251(0,1));
    calendarFixture=NULL;
}
''' + bound + r'''
static void verify_bound_rows(void) {
    struct widget widgets[257]={0};
    Widget refs[257];
    struct form251 form={.count=257,.widgets=refs};
    struct widget_binding251 binding={.form=&form};
    int i;
    for(i=0;i<257;i++) {
        refs[i]=widgets+i;
        binding.rowPlusOne=i+1;
        binding.w=refs[i];
        assert(bound_row251(&binding)==i);
    }
    refs[0]=binding.w;
    assert(bound_row251(&binding)==256);
    refs[256]=NULL;
    assert(bound_row251(&binding)==-1);
    binding.rowPlusOne=0;
    assert(bound_row251(&binding)==-1);
    binding.rowPlusOne=258;
    assert(bound_row251(&binding)==-1);
    binding.rowPlusOne=1;
    binding.form=NULL;
    assert(bound_row251(&binding)==-1);
}
int main(void) {
    verify_bound_rows();
    calendar_cases251();
    assert(spin_step251(XK_Up)==1 && spin_step251(XK_Down)==-1);
    assert(spin_step251(XK_Prior)==2 && spin_step251(XK_Next)==-2);
    assert(!spin_step251(XK_Return));
    {
        struct treehit251 hits[6]={{0}};
        hits[0].disabled=hits[2].disabled=hits[5].disabled=1;
        assert(enabled_row251(hits,6,1,2,1)==3);
        assert(enabled_row251(hits,6,3,2,-1)==1);
        assert(enabled_row251(hits,6,3,0,1)==1);
        assert(enabled_row251(hits,6,1,5,-1)==4);
        assert(enabled_row251(hits,6,1,10,1)==4);
        assert(enabled_row251(hits,6,4,-3,-1)==1);
        assert(enabled_row251(hits,6,4,5,1)==4);
        assert(enabled_row251(hits,0,-1,0,1)==-1);
    }
    struct range251 angle={.lower=0,.upper=359,.step=15};
    assert(scale_step251(&angle,0,1)==15);
    assert(scale_step251(&angle,345,1)==359);
    assert(scale_step251(&angle,359,-1)==344);
    assert(scale_step251(&angle,7,-1)==0);
    angle.reverse=1;
    assert(scale_step251(&angle,7,1)==0);
    assert(scale_step251(&angle,349,-1)==359);
    modal_order();
    verify_insertion();
    verify_input();
    verify_clipboard();
    verify_direct_changes();
    verify_text_changes();
    verify_popup_events();
    verify_remount();
    struct widget work={0};
    for(int i=0;i<6;i++) {
        int open=(i/2)%2;
        assert(expand_row251(&work,open));
        assert(expander.checked==open && work.managed==open);
    }
    struct item251 items[37]={0};
    struct widget widgets[37]={0};
    Widget ptrs[37];
    for(int i=0;i<37;i++) {
        ptrs[i]=widgets+i;
        items[i].enabled=1;
        items[i].kind=RADIO251;
    }
    items[1].checked=1; /* separate group */
    widgets[0].checked=widgets[35].checked=1;
    struct form251 *f=calloc(1,sizeof(*f));
    *f=(struct form251){.items=items,.count=37,.result=-2,.widgets=ptrs,.change=change,.model=items};
    struct binding251 b={f,35};
    for(int async=0;async<2;async++) {
        live_form251=async?f:NULL;
        for(int again=0;again<2;again++) {
            widgets[35].checked=!again;
            form_change251(ptrs[35],&b,NULL);
            assert(!widgets[0].checked && widgets[1].checked && widgets[35].checked);
            assert(widgets[35].enabled && !widgets[36].enabled && f->result==-2);
        }
    }
    assert(clicks==4);
    f->change=activate;
    for(int async=0;async<2;async++) {
        live_form251=async?f:NULL;
        for(int pass=0;pass<2;pass++) {
            Boolean dispatch=1;
            XEvent e={KeyPress,{ControlMask,pass?XK_KP_Enter:XK_Return}};
            int before=clicks;
            entry_key251(ptrs[35],&b,&e,&dispatch);
            assert(dispatch && clicks==before);
            e.xkey.state=0;
            activation=pass?ENTRY_DEFAULT251:1;
            entry_key251(ptrs[35],&b,&e,&dispatch);
            assert(dispatch==pass && clicks==before+1 && f->result==-2);
        }
    }
    items[35].kind=items[36].kind=LIST251;
    items[35].length=items[36].length=12;
    f->change=browse;
    for(row=0;row<12;row++) {
        XmListCallbackStruct e={row+1};
        widgets[36].pos=2;
        form_change251(ptrs[35],&b,&e);
        assert(widgets[35].pos==row+1 && !widgets[36].pos && f->result==-2);
    }
    f->change=toggle_column;
    XmListCallbackStruct lastColumn={5,-32772};
    form_change251(ptrs[35],&b,&lastColumn);
    f->change=browse;
    for(int bad=0;bad<=13;bad+=13) {
        XmListCallbackStruct e={bad};
        form_change251(ptrs[35],&b,&e);
        assert(f->result==-1);
        f->result=-2;
    }
    items[35].kind=RADIO251;
    f->change=scroll;
    items[35].kind=SCROLL251;
    widgets[35].pos=17;
    XmScrollBarCallbackStruct ev={XmCR_PAGE_INCREMENT};
    f->updating=1;
    form_change251(ptrs[35],&b,&ev);
    assert(!ranges);
    f->updating=0;
    form_change251(ptrs[35],&b,&ev);
    assert(ranges==1 && f->result==-2);
    items[35].kind=BOOK251;
    widgets[35].pos=3;
    f->change=remount;
    for(int async=0;async<2;async++) {
        live_form251=async?f:NULL;
        form_change251(ptrs[35],&b,NULL);
        assert(f->result==REMOUNT251);
        f->result=-2;
    }
    {
        struct form251 nested={.older=f,.model=&nested,.result=-2};
        live_form251=&nested;
        assert(attached_form251(f) && find_model251(items)==f);
        assert(find_model251(&nested)==&nested);
        form_change251(ptrs[35],&b,NULL);
        assert(f->result==REMOUNT251 && nested.result==-2);
        f->result=-2;
        live_form251=f;
        assert(!attached_form251(&nested));
    }
    items[35].kind=RADIO251;
    f->change=dispose;
    form_change251(ptrs[35],&b,NULL);
    assert(!live_form251);
    live_form251=b.form=calloc(1,sizeof(*f));
    b.form->change=dispose;
    b.form->result=-2;
    Boolean dispatch=1;
    XEvent enter={KeyPress,{0,XK_Return}};
    entry_key251(ptrs[35],&b,&enter,&dispatch);
    assert(!dispatch && !live_form251);
}
'''
with TemporaryDirectory() as tmp:
    grid=Path(tmp)/'grid'
    run(['cc','-std=c99','-fsanitize=address,undefined','-I',str(root),
         str(root/'test-grid251.c'),'-o',str(grid)],check=True)
    run([grid],check=True)
    exe=Path(tmp)/'check'
    run(['cc','-std=c99','-fsanitize=address,undefined','-I',str(root),'-x','c','-','-o',str(exe)],input=test,text=True,check=True)
    run([exe],check=True)
