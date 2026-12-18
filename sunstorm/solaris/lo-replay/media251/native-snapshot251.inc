/* XGetImage cannot supply obscured pixels. Only read an exposed widget
   whose entire rectangle lies on the screen. Never read the root window. */
static void visibility251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    if(event->type==VisibilityNotify)
        b->unobscured=(event->xvisibility.state==VisibilityUnobscured);
    else if(event->type==UnmapNotify) b->unobscured=0;
}
static int snapshot251(void *data,void *context,strip251 sink) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    XWindowAttributes attr;
    XColor table[256];
    unsigned char rgb[768];
    Display *d;
    Window win,child;
    int i,x,y,n;
    if(!b || !b->w || !b->unobscured || !XtIsRealized(b->w)) return 0;
    d=XtDisplay(b->w);
    win=XtWindow(b->w);
    if(!XGetWindowAttributes(d,win,&attr) || attr.depth!=8 ||
       attr.map_state!=IsViewable || !attr.colormap ||
       !XTranslateCoordinates(d,win,attr.root,0,0,&x,&y,&child) ||
       x<0 || y<0 || x+attr.width>WidthOfScreen(attr.screen) ||
       y+attr.height>HeightOfScreen(attr.screen)) return 0;
    n=attr.visual->map_entries;
    if(n!=256) return 0;
    for(i=0;i<n;i++) table[i].pixel=i;
    XQueryColors(d,attr.colormap,table,n);
    for(i=0;i<n;i++) {
        rgb[i*3]=table[i].red>>8;
        rgb[i*3+1]=table[i].green>>8;
        rgb[i*3+2]=table[i].blue>>8;
    }
    for(y=0;y<attr.height;y+=16) {
        int rows=attr.height-y>16?16:attr.height-y;
        XImage *img=XGetImage(d,win,0,y,attr.width,rows,AllPlanes,ZPixmap);
        int ok;
        if(!img) return 0;
        ok=img->bits_per_pixel==8 && sink(context,attr.width,attr.height,y,rows,
             rgb,(unsigned char *)img->data,img->bytes_per_line);
        XDestroyImage(img);
        if(!ok) return 0;
    }
    return 1;
}
