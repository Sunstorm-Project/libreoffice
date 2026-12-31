#pragma once
#include "local-window251.h"
/* VIEW251 layout.value. Only an anonymous, non-scrolling viewport
   containing a single drawing area can use the fill policy. */
enum viewpolicy251 { VIEW_AUTO251, VIEW_STATIC251, VIEW_FIXED251, VIEW_FILL_CANVAS251 };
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
enum widgetop251 {APPLY251,FOCUS251,HASFOCUS251,HASCHILDFOCUS251,GRAB251,HASGRAB251,UNGRAB251,GEOMETRY251,RESIZE251,ATTENTION251,READTEXT251,SELECTTEXT251,EDITCONFIG251,WRITETEXT251,VISIBLEGEOMETRY251,ICON251,LISTREAD251,LISTSCROLL251,LISTBOX251,LISTREDRAW251,READAXIS251,WRITEAXIS251,ATTACHDROP251,COPY251,CUT251,PASTE251,POPUPSHOWN251,COMBO_WIDTH251,STYLE251,TOOLMOD251,TOOLDROP251,ANCHOR251,ROWAT251,SELMODE251,EDITCELL251,ENDCELL251,SCROLLDIR251,MASK251,ATTACHLOCAL251,ALIGNFIELD251,ACCESSCOLORS251,DRAGBIND251,DRAGRELEASE251};
struct style251 { const char *pattern,*hint,*caption; int roleSet,role,overwrite,wrap,inkSet,ink; struct widgetops251 *mnemonic; };
struct combo251 {struct canvas251 **icons; const char *rows,*entry; const int *indices; int recent,maxRows; void *owner; struct canvas251 *(*render)(void *,int,int); int (*menu)(void *,int,unsigned long,int,int);};
struct adjustment251 {int value,upper,page,step,jump,thickness,mask;};
/* Synchronous LIST251 event. The tag distinguishes it from header (H)
   and row actions (1..5) without formatting a column number. */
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
struct widgetops251 {
    int canFocus,focus,width,height,top,bottom,start,end,busy,frozen,background;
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
enum windowop251 {WREAD251,WPLACE251,WSIZE251,WFOCUS251,WPRESENT251,WMODAL251,WCOLLAPSE251,WRESTORE251,WREADSIZE251};
struct window251 {
    int modal,resizable,center,track,placed,x,y,width,height,screen;
    unsigned long xid;
    void *display,*visual,*session;
    int (*invoke)(void *,int);
    struct widgetops251 *ops;
    int editIndex,buttonIndex;
};
enum selection_policy251 {NOSEL251=1,MULTI251,RANGE251_SEL};
struct selection251 {int mode,dirty; const unsigned char *flags; const int *visible; int count; const int *positions;};
struct treehit251 {const char *row; int indent; unsigned char branch,toggle,disabled;};
struct column251 {const char *title; int width,visible,align,measured;};
struct layout251 {int parent, value, count, vertical, hidden, width, height; struct command251 *commands; struct widgetops251 *ops; struct window251 *window; int sizeGroup[2],cell[2],span[2]; struct treehit251 *hits; int frame; struct selection251 *selection; struct column251 *columns; int ncols;};
struct calendar251 {int year,month,day,offset,count;};
/* RANGE251 and SCROLL251 pass a borrowed range in item251.text. */
struct range251 { int lower, upper, value, step, page, size, vertical, reverse, reason; };
/* LIST251: length rows packed as NUL-terminated strings in text,
   checked is the zero-based selection or -1. */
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
enum { REMOUNT251 = -3, ENTRY_ACTIVATE251 = -4, ENTRY_DEFAULT251 = 2 };
typedef int (*change251)(void *,int,const char *,int);

typedef void (*finish251)(void *,int);
typedef void (*drop251)(void *);
struct metric_scope251 {void *data; drop251 release;};
