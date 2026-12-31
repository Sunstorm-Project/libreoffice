static void popup_event251(Widget shell,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct form_session251 *s=(struct form_session251 *)data;
    if(event->type==KeyPress && XLookupKeysym(&event->xkey,0)==XK_Escape) {
        *dispatch=False;
        s->f.result=-1;
    } else if(event->type==ButtonPress) {
        Dimension w,h;
        XtVaGetValues(shell,XtNwidth,&w,XtNheight,&h,NULL);
        if(event->xbutton.x<0 || event->xbutton.y<0 || event->xbutton.x>=w || event->xbutton.y>=h) {
            *dispatch=False;
            s->f.result=-1;
        }
    }
}
void sst251_resize_popup(void *model) {
    struct form_session251 *s=(struct form_session251*)find_model251(model);
    XtWidgetGeometry preferred;
    if(!s || !s->popup || s->f.model!=model) return;
    memset(&preferred,0,sizeof(preferred));
    XtQueryGeometry(s->board,NULL,&preferred);
    if((preferred.request_mode&(CWWidth|CWHeight))==(CWWidth|CWHeight))
        XtVaSetValues(s->shell,XtNwidth,preferred.width,XtNheight,preferred.height,NULL);
}
static void place_popup251(Widget shell,Window parent,int x,int y,int w,int h,int sw,int sh) {
    int xx=0,yy=0;
    Window root=DefaultRootWindow(display),child;
    unsigned int mask;
    if(!parent || !XTranslateCoordinates(display,parent,root,x,y,&xx,&yy,&child))
        XQueryPointer(display,root,&root,&child,&xx,&yy,&x,&y,&mask);
    if(xx+w>sw) xx=sw-w;
    if(yy+h>sh) yy-=h;
    XtVaSetValues(shell,XtNx,xx<0?0:xx,XtNy,yy<0?0:yy,NULL);
}
