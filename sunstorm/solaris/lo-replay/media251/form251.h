#pragma once
#include "local-window251.h"
/* VIEW251 layout.value. Only an anonymous, non-scrolling viewport
   containing a single drawing area can use the fill policy. */
enum viewpolicy251 { VIEW_AUTO251, VIEW_STATIC251, VIEW_FIXED251, VIEW_FILL_CANVAS251,
    VIEW_MANAGED251, VIEW_MANAGED_CANVAS251, VIEW_CONTENT251 };
/* For VIEW_CONTENT251 the child owns the native scrolling surface.
   The parent keeps its Weld identity and grid attachments. */
/* VIEW251 count holds two independent policies, two bits per axis. */
enum axis_policy251 { AXIS_AUTO251, AXIS_SHOW251, AXIS_HIDE251 };
enum kind251 { LABEL251, FIELD251, CHECK251, ACTION251, RADIO251, LIST251, SPIN251, TOGGLE251, METER251, MULTILINE251, RANGE251, SCROLL251, BUSY251, CALENDAR251, BOOK251, PAGE251, SPLIT251, PANE251, VIEW251, EXPAND251, COMBO251, CANVAS251, LINK251, TOOLS251, MENU251, MESSAGE251, PUSH251, GROUPBOX251, GRID251, SEPARATOR251, TOOLHOST251 };
struct command251 { const char *text; int kind,visible,enabled,active; struct canvas251 *icon; int redraw;
    struct command251 *children;
    int child_count,base;
    const char *accelerator,*shortcut;
};
struct canvas251 {
    int width,height;
    void *data,*widget;
    int (*begin)(void *,int,int,int,int,int,int);
    void (*span)(void *,int,int,int,unsigned long *);
    void (*end)(void *);
    int (*input)(void *,int,int,int,int,int);
    void (*refresh)(void *,int,int,int,int);
    int cursorShape,imFlags,spotX,spotY,spotWidth,spotHeight;
    void *keyOwner;
    void (*configure)(void *);
    int (*key)(void *,int,unsigned long,unsigned int,const char *,int);
    int symbol;
};
enum widgetop251 {APPLY251,FOCUS251,HASFOCUS251,HASCHILDFOCUS251,GRAB251,HASGRAB251,UNGRAB251,GEOMETRY251,RESIZE251,ATTENTION251,READTEXT251,SELECTTEXT251,EDITCONFIG251,WRITETEXT251,VISIBLEGEOMETRY251,ICON251,LISTREAD251,LISTSCROLL251,LISTBOX251,LISTREDRAW251,READAXIS251,WRITEAXIS251,ATTACHDROP251,COPY251,CUT251,PASTE251,POPUPSHOWN251,COMBO_WIDTH251,STYLE251,TOOLMOD251,TOOLDROP251,ANCHOR251,ROWAT251,SELMODE251,EDITCELL251,ENDCELL251,SCROLLDIR251,MASK251,ATTACHLOCAL251,ALIGNFIELD251,ACCESSCOLORS251,DRAGBIND251,DRAGRELEASE251,READSPLIT251,WRITESPLIT251,VIEWPOLICY251,BOOKSELECT251,TABLABEL251,SHELLTITLE251,SENSITIVE251,EXPANDED251,FORMRELAYOUT251,FORMVISIBLE251,TOOLTIP251,LISTEN251,CONTROLVALUE251,COMMANDUPDATE251,LASTINSERT251,LISTCURSOR251};
struct style251 { const char *pattern,*hint,*caption; int roleSet,role,overwrite,wrap,inkSet,ink; struct widgetops251 *mnemonic; };
struct combo251 {struct canvas251 **icons; const char *rows,*entry; const int *indices; int recent,maxRows; void *owner; struct canvas251 *(*render)(void *,int,int); int (*menu)(void *,int,unsigned long,int,int);};
struct adjustment251 {int value,upper,page,step,jump,thickness,mask;};
/* Synchronous LIST251 event. The tag distinguishes it from header (H)
   and row actions (1..5) without formatting a column number. */
/* A verify request is synchronous. The controller never owns Xt's bytes. */
struct insert251 {
    const char *bytes;
    int length;
    void *context;
    void (*replace)(void *,const char *,int);
};
struct controlvalue251 { const char *caption; int state; };
struct tablabel251 {const char *text;};
struct celltoggle251 {char tag; int column;};
struct celledit251 {int row,col; const char *text;};
struct edit251 {
    void *owner;
    int (*stage)(void *,int,int,const char *,int);
    int anchor,cursor,positioned,columns,limit,editable,align;
    const char *value;
};
enum background251 { DEFAULT_BG251, PANEL_BG251, SELECTED_BG251, TITLE_BG251, TOOL_BG251 };
typedef int (*strip251)(void *,int,int,int,int,const unsigned char *,const unsigned char *,int);
struct rowstyle251 {int width,height,selected,custom,rgb,bold;};
/* Keep bit zero as the original initial-focus flag. Higher bits select
   only the Weld callbacks that the controller requested for this widget. */
enum inputflag251 {
    INITIAL251=1, ENTERFOCUS251=2, EXITFOCUS251=4, PRESSKEY251=8,
    RELEASEKEY251=16, PRESSMOUSE251=32, RELEASEMOUSE251=64,
    MOVEMOUSE251=128, ALLOCATE251=256, COMMAND251=512, MNEMONIC251=1024,
    CARET251=2048, SCROLLSIGNAL251=4096
};
struct input251 {
    int row,kind,x,y,button,clicks;
    unsigned state;
    unsigned long key;
    int length;
    char text[32];
};
/* A negative row distinguishes a widget event from a range control
   whose current value happens to equal an internal event number. */
struct listkey251 {
    unsigned long time;
    int position,length;
    char bytes[32];
};
enum { LIST_SEARCH_ROW251=-8, LIST_CURSOR_ROW251=-7, COMBO_POPUP_ROW251=-6, COMMAND_ROW251=-5, HELP_ROW251=-4, REMEMBER_LIST251=-3, REMEMBER_FIELD251=-2, INPUT_ROW251=-1, INPUT_CONSUMED251=3, INPUT_IDLE251=4 };
struct widgetops251 {
    int canFocus,inputFlags,width,height,top,bottom,start,end,busy,frozen,background;
    void *handle;
    int (*op)(void *,int,int *);
    struct edit251 *edit;
    int (*snapshot)(void *,void *,strip251);
    struct canvas251 *icon;
    struct adjustment251 *axes;
    void *target;
    struct style251 *style;
    struct localwindow251 *local;
    void *dragOwner;
    int (*drag)(void*,int,int,int);
    void *artOwner;
    struct canvas251 *(*art)(void*,int,int,int,struct rowstyle251*);
    const char *(*tip)(void*,int);
};
enum windowop251 {WREAD251,WPLACE251,WSIZE251,WFOCUS251,WPRESENT251,WMODAL251,WCOLLAPSE251,WRESTORE251,WREADSIZE251,WDEFAULT251,WRESPONSE251,WREMOUNT251,WREMEMBER251};
struct window251 {
    int modal,resizable,center,track,placed,x,y,width,height,screen;
    unsigned long xid;
    void *display,*visual,*session;
    int (*invoke)(void *,int);
    struct widgetops251 *ops;
    int editIndex,buttonIndex;
};
/* layout251.count is the page count for books and split panes, and
   these input flags for LIST251. Keep the shared form wire size fixed. */
/* LIST251 uses count for input flags and column count (zero means
   automatic). Icon views use vertical for the requested cell pitch.
   A tree with hidden set disables type-to-select. FIELD251, SPIN251
   and COMBO251 use value for first-line paste, MULTILINE251 for wrap. */
enum list_input251 { LIST_HOVER251=1, LIST_SINGLE_CLICK251=2,
    LIST_ICONS251=4, LIST_NO_EXPANDERS251=8, LIST_COLUMNS_SHIFT251=4 };
enum selection_policy251 {NOSEL251=1,MULTI251,RANGE251_SEL};
struct selection251 {int mode,dirty; const unsigned char *flags; const int *visible; int count; const int *positions;};
/* One four-space slot in the current XmList font. State travels in the
   packed column tag or the upper nibble of the leading toggle flags. */
enum { MARK_CELL251=16, MARK_ON251=32, MARK_MIXED251=64, MARK_RADIO251=128,
       MARK_CLOSED251=1, MARK_OPEN251=2 };
struct treehit251 {const char *row; int indent; unsigned char branch,toggle,disabled,image;};
struct column251 {const char *title; int width,visible,align,measured;};
/* GRID251 uses value/count for column/row spacing plus one (zero
   requests the native default), and hidden for homogeneous axes.
   Pack the frame role, growth and per-axis cell alignment in one word.
   The low nibble is horizontal and the high nibble is vertical. Keep
   this separate from the alignment of the text inside a control. */
enum { CELL_FILL251, CELL_START251, CELL_CENTER251, CELL_END251, CELL_BASELINE251 };
enum { GROW_X251=1, GROW_Y251=2, GRID_BASE251=1000 };
struct layout251 {int parent, value, count, vertical, hidden, width, height; struct command251 *commands; struct widgetops251 *ops; struct window251 *window; int sizeGroup[2],cell[2],span[2]; struct treehit251 *hits; unsigned short frame; unsigned char grow,align; struct selection251 *selection; struct column251 *columns; int ncols;};
enum calendar_action251 {
    CAL_PREV251=43, CAL_NEXT251, CAL_LEFT251, CAL_RIGHT251, CAL_UP251,
    CAL_DOWN251, CAL_HOME251, CAL_END251, CAL_ACCEPT251=100
};
struct calendar251 {int year,month,day,offset,count;};
/* RANGE251 and SCROLL251 pass a borrowed range in item251.text. */
struct range251 { int lower, upper, value, step, page, size, vertical, reverse, reason; };
/* LIST251: length rows packed as NUL-terminated strings in text,
   checked is the zero-based selection or -1. */
/* Combo rows and entry text change independently. Reuse the combo's
   existing update word so no per-control storage or ABI change is needed. */
enum { COMBO_ROWS251=1, COMBO_TEXT251=2 };
struct item251 {
    int kind, enabled, checked, length;
    const char *text;
    int select_all;
};
/* SPIN251 sends text edits as value, or NULL with state -1/+1 to step
   and 0 to commit using the application formatter. */
/* Deliver page replacement through the form loop after Xt dispatch. */
/* Entry activation is a separate event from editing or choosing a row.
   Only ENTRY_DEFAULT251 permits Xt to continue with the default action. */
/* Distinguish a popup (-1) from a dialog without a cancel button.
   Closing the latter never activates its first or default command. */
enum { ACTION_CLOSE251, ACTION_CLICK251, ACTION_HELP251 };
enum { INLINE_PANEL251 = -3, NO_CANCEL_BUTTON251 = -2, DISMISS251 = -5, RESPONDED251 = -6 };
enum { REMOUNT251 = -3, ENTRY_ACTIVATE251 = -4, ENTRY_INSERT251 = -7, ENTRY_DEFAULT251 = 2 };
typedef int (*change251)(void *,int,const char *,int);

typedef void (*finish251)(void *,int);
typedef void (*drop251)(void *);
struct metric_scope251 {void *data; drop251 release;};
