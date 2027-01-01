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
/* The extra layout row holds the requested parent-relative point.
   Keep that point across size requests, including one-axis changes. */
static int place_popup251(struct form_session251 *s,int w,int h,int sw,int sh) {
    int xx,yy;
    Window child;
    const struct layout251 *anchor=&s->f.layout[s->f.count];
    if(!s->parent || w<=0 || h<=0 || w>sw || h>sh ||
       !XTranslateCoordinates(display,s->parent,DefaultRootWindow(display),
                              anchor->width,anchor->height,&xx,&yy,&child))
        return 0;
    if(xx+w>sw) xx=sw-w;
    if(yy+h>sh) yy-=h;
    if(yy+h>sh) yy=sh-h;
    XtVaSetValues(s->shell,XtNx,xx<0?0:xx,XtNy,yy<0?0:yy,XtNwidth,w,XtNheight,h,NULL);
    return 1;
}
void sst251_resize_popup(void *model) {
    struct form_session251 *s=(struct form_session251*)find_model251(model);
    XtWidgetGeometry preferred;
    Dimension width,height;
    if(!s || !s->popup || s->f.model!=model) {
        fprintf(stderr,"weld251 resize without a live popover\n");
        return;
    }
    memset(&preferred,0,sizeof(preferred));
    XtQueryGeometry(s->board,NULL,&preferred);
    if(!(preferred.request_mode&(CWWidth|CWHeight))) return;
    XtVaGetValues(s->shell,XtNwidth,&width,XtNheight,&height,NULL);
    if(preferred.request_mode&CWWidth) width=preferred.width;
    if(preferred.request_mode&CWHeight) height=preferred.height;
    if(!place_popup251(s,width,height,WidthOfScreen(XtScreen(s->shell)),
                       HeightOfScreen(XtScreen(s->shell))))
        fprintf(stderr,"weld251 cannot resize popover at its native anchor\n");
}
