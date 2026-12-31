/* SPDX-License-Identifier: MPL-2.0 */
/* A single XmList owns traversal, scrolling and selection. Draw only
   visible indicators, with no extra Xt children or colormap entries. */
struct marker_paint251 {
    struct row_paint251 *paint;
    Window window;
    int x,y,height;
    Pixel ink;
};
static void paint_mark251(void *data,int offset,int width,int tag) {
    struct marker_paint251 *m=data;
    struct row_paint251 *p=m->paint;
    int size=width<m->height?width:m->height;
    int x,y,r;
    XRectangle clip;
    GC gc;
    if(size>13) size=13;
    if(!(size&1)) --size;
    if(size<5) return;
    x=m->x+offset+(width-size)/2;y=m->y+(m->height-size)/2;
    r=size/2;
    if(!p->gc) p->gc=XCreateGC(display,m->window,0,NULL);
    gc=p->gc;
    if(!gc) return;
    clip.x=x;clip.y=y;clip.width=clip.height=size;
    XSetClipRectangles(display,gc,0,0,&clip,1,Unsorted);
    XSetForeground(display,gc,m->ink);
    if(tag==MARK_CLOSED251 || tag==MARK_OPEN251) {
        XPoint triangle[3];
        triangle[0].x=x;triangle[0].y=y;
        triangle[1].x=x+2*r;triangle[1].y=y+(tag==MARK_CLOSED251?r:0);
        triangle[2].x=x+(tag==MARK_OPEN251?r:0);triangle[2].y=y+2*r;
        XFillPolygon(display,m->window,gc,triangle,3,Convex,CoordModeOrigin);
    } else if(tag&MARK_RADIO251) {
        XPoint diamond[5]={{x+r,y},{x+2*r,y+r},{x+r,y+2*r},{x,y+r},{x+r,y}};
        XDrawLines(display,m->window,gc,diamond,5,CoordModeOrigin);
        if(tag&MARK_ON251) XFillRectangle(display,m->window,gc,x+r-1,y+r-1,3,3);
    } else {
        XDrawRectangle(display,m->window,gc,x,y,2*r,2*r);
        if(tag&MARK_MIXED251) XDrawLine(display,m->window,gc,x+1,y+r,x+2*r-1,y+r);
        else if(tag&MARK_ON251) {
            XPoint check[3]={{x+1,y+r},{x+r-1,y+2*r-2},{x+2*r-1,y+1}};
            XDrawLines(display,m->window,gc,check,3,CoordModeOrigin);
        }
    }
}
static void paint_marks251(struct row_paint251 *p,Widget w,struct layout251 *l,
        XmFontList font,struct treehit251 *hit,int x,int y,int height,int selected) {
    struct marker_paint251 m={p,XtWindow(w),x,y,height,selected?p->bg:p->fg};
    int indent=hit->indent;
    if(hit->branch || (hit->toggle&1)) {
        int start=indent?prefix_width251(font,hit->row,indent):0;
        int side=prefix_width251(font,"   ",3);
        if(hit->branch) {
            paint_mark251(&m,start,side,hit->branch);
            if(hit->toggle&1) start+=prefix_width251(font,"    ",4);
        }
        if(hit->toggle&1) paint_mark251(&m,start,side,hit->toggle);
    }
    if(hit->toggle&2) visit_toggles251(l,font,hit->row,0,paint_mark251,&m);
}
