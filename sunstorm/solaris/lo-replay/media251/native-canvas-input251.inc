#include "sunkeys251.h"
static void configure_canvas251(void *widget) {
    Widget w=(Widget)widget;
    struct canvas_binding251 *b=NULL;
    struct canvas251 *c;
    XPoint spot;
    XtVaGetValues(w,XmNuserData,&b,NULL);
    if(!b || !(c=b->surface) || !XtIsRealized(w)) return;
    if(c->cursorShape!=b->cursorShape) {
        Cursor cursor=None;
        if(c->cursorShape==-2) {
            char bit=0;
            XColor black={0};
            Pixmap mask=XCreateBitmapFromData(display,XtWindow(w),&bit,1,1);
            if(mask) {
                cursor=XCreatePixmapCursor(display,mask,mask,&black,&black,0,0);
                XFreePixmap(display,mask);
            }
        } else if(c->cursorShape>0) cursor=XCreateFontCursor(display,c->cursorShape);
        if(cursor) {
            XDefineCursor(display,XtWindow(w),cursor);
            XFreeCursor(display,cursor);
            b->cursorShape=c->cursorShape;
        }
    }
    if(!c->imFlags) {
        if(b->im) {XmImUnsetFocus(w);XmImUnregister(w);b->im=0;}
        return;
    }
    if(!b->im) {XmImRegister(w,0);b->im=1;}
    spot.x=c->spotX;
    spot.y=c->spotY+c->spotHeight;
    if(b->focused) XmImVaSetFocusValues(w,XmNspotLocation,&spot,NULL);
    else XmImVaSetValues(w,XmNspotLocation,&spot,NULL);
}
static void canvas_key251(Widget w,struct canvas_binding251 *b,XEvent *e,Boolean *dispatch) {
    struct canvas251 *c=b->surface;
    char local[64],*buf=local;
    int n=0,status=0;
    KeySym sym=NoSymbol;
    if(!c || !c->key) return;
    if(e->type==FocusIn || e->type==FocusOut) {
        b->focused=e->type==FocusIn;
        if(!b->focused && b->im) XmImUnsetFocus(w);
        else configure_canvas251(w);
        return;
    }
    if(e->type==MapNotify) {configure_canvas251(w);return;}
    if(e->type!=KeyPress && e->type!=KeyRelease) return;
    if(b->im && e->type==KeyPress) {
        n=XmImMbLookupString(w,&e->xkey,buf,sizeof(local),&sym,&status);
        if(status==XBufferOverflow && n>0) {
            buf=XtMalloc(n);
            n=XmImMbLookupString(w,&e->xkey,buf,n,&sym,&status);
        }
        if(status==XBufferOverflow || status==XLookupNone) {
            if(buf!=local) XtFree(buf);
            *dispatch=False;
            return;
        }
    } else n=XLookupString(&e->xkey,buf,sizeof(local),&sym,NULL);
    if(sym>=0xffc8 && sym<=0xffd1)
        sym=sun251_key(sym,XLookupKeysym(&e->xkey,2));
    if(sym==0x1005ff71 || sym==XK_Multi_key) {
        if(buf!=local) XtFree(buf);
        return;
    }
    if(c->key(c->keyOwner,e->type==KeyPress,sym,e->xkey.state,buf,n>0?n:0)) *dispatch=False;
    if(buf!=local) XtFree(buf);
}
