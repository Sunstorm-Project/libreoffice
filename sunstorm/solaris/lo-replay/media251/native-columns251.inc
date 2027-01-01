/* A packed row starts with the tree prefix, then alignment and a
   terminated string for each model column, including hidden ones. */
static int cell_width251(XmFontList font,const char *text) {
    XmString str;
    int width;
    if(!*text) return 0;
    str=XmStringCreateLtoR((char *)text,XmFONTLIST_DEFAULT_TAG);
    width=XmStringWidth(font,str);
    XmStringFree(str);
    return width;
}
/* A rebuild owns the font snapshot and a bounded prefix of measured widths.
   Only visible automatic columns need a width in both passes. */
struct row_batch251 {
    XmFontList font;
    int space;
    Dimension *widths;
    unsigned saved,read,limit;
    char *line;
    size_t capacity;
};
static int record_width251(struct row_batch251 *batch,const char *text) {
    int width=cell_width251(batch->font,text);
    if(batch->saved<batch->limit) batch->widths[batch->saved++]=width;
    return width;
}
static int read_width251(struct row_batch251 *batch,const char *text) {
    if(batch->read<batch->saved) return batch->widths[batch->read++];
    return cell_width251(batch->font,text);
}
static int measure_columns251(Widget list,struct layout251 *l,struct item251 *a,
                              struct binding251 *binding,struct row_batch251 *batch) {
    Widget header;
    WidgetList kids;
    Cardinal count;
    XmFontList font=NULL;
    const char *p=a->text;
    int i,j,show=0,total=0,automatic=0;
    if(!l || !l->ncols) return 1;
    XtVaGetValues(list,XmNfontList,&font,NULL);
    if(!font) return 0;
    batch->font=font;
    batch->space=cell_width251(font," ");
    if(batch->space<1) batch->space=1;
    header=XtNameToWidget(XtParent(XtParent(list)),"headings");
    if(!header && !XtIsRealized(list)) return 0;
    for(j=0;j<l->ncols;j++) {
        struct column251 *c=l->columns+j;
        c->measured=c->width?c->width:cell_width251(font,c->title)+16;
        if(c->visible && *c->title) show=1;
        if(c->visible && !c->width) ++automatic;
    }
    if(automatic && a->length>0) {
        unsigned stride=1u+automatic;
        batch->limit=(unsigned)a->length>4096u/stride?4096u:stride*a->length;
        batch->widths=(Dimension *)XtMalloc(batch->limit*sizeof(Dimension));
    }
    for(i=0;automatic && i<a->length;i++) {
        int prefix=record_width251(batch,p);
        p+=strlen(p)+1;
        for(j=0;j<l->ncols;j++) {
            struct column251 *c=l->columns+j;
            ++p;
            if(c->visible) {
                if(!c->width) {
                    int width=prefix+record_width251(batch,p)+8;
                    if(width>c->measured) c->measured=width;
                }
                prefix=0;
            }
            p+=strlen(p)+1;
        }
    }
    if(!header) {
        /* An initially plain list can acquire additional cells at runtime. */
        if(show) return 0;
        for(j=0;j<l->ncols;j++) if(l->columns[j].visible) {
            if(l->columns[j].measured>32767-total) return 0;
            total+=l->columns[j].measured;
        }
        if(total) XtVaSetValues(list,XmNwidth,total,NULL);
        return 1;
    }
    XtVaGetValues(header,XmNchildren,&kids,XmNnumChildren,&count,NULL);
    for(j=count;j<l->ncols;j++) {
        Widget button=XtVaCreateWidget("heading",xmPushButtonWidgetClass,header,
            XmNrecomputeSize,False,XmNuserData,j,NULL);
        XtAddCallback(button,XmNactivateCallback,form_change251,(XtPointer)binding);
    }
    XtVaGetValues(header,XmNchildren,&kids,XmNnumChildren,&count,NULL);
    for(j=0;j<(int)count;j++) {
        struct column251 *c;
        if(j>=l->ncols || !l->columns[j].visible) {XtUnmanageChild(kids[j]);continue;}
        c=l->columns+j;
        if(c->measured<1 || c->measured>32767-total) return 0;
        total+=c->measured;
        if(show) {
            label251(kids[j],c->title);
            XtVaSetValues(kids[j],XmNwidth,c->measured,NULL);
            XtManageChild(kids[j]);
        }
    }
    if(show) XtManageChild(header);else XtUnmanageChild(header);
    if(total>0) XtVaSetValues(list,XmNwidth,total,NULL);
    return 1;
}
/* Use precisely the same proportional-font space rounding when the
   user clicks a cell and when the list string is constructed. */
static int cell_pad251(struct column251 *c,int tag,int width,int target,int used,int space) {
    int align=(tag&15)?(tag&15)-1:c->align;
    int slack=c->measured-width-4;
    int pad=target-used;
    if(slack>0) pad+=align==2?slack:align==1?slack/2:0;
    return pad>0?(pad+space/2)/space:target?1:0;
}
/* Only shorten the display copy. The packed model still owns the complete
   name, sort key and selection. A trailing column may scroll freely. */
static int last_visible251(struct layout251 *l) {
    int j=l->ncols;
    while(j && !l->columns[j-1].visible) --j;
    return j-1;
}
struct fitted251 { size_t bytes; int dots,width,pad; };
static struct fitted251 fit_cell251(XmFontList font,struct column251 *c,int tag,
    const char *text,size_t len,int width,int target,int used,int space,int trailing) {
    struct fitted251 fit={len,0,width,0};
    int room,dots;
    size_t lo=0,hi=len;
    fit.pad=cell_pad251(c,tag,width,target,used,space);
    room=target+c->measured-used-fit.pad*space-space;
    if(trailing || !c->width || width<=room) return fit;
    /* Keep a native marker's reserved space even in an undersized column. */
    if(tag&MARK_CELL251) {
        lo=len<4?len:4;
        if(lo==len) return fit;
    }
    fit.bytes=lo;
    fit.width=lo?prefix_width251(font,text,lo):0;
    dots=cell_width251(font,"...");
    if(fit.width+dots>room) return fit;
    fit.dots=3;
    fit.width+=dots;
    while(lo+1<hi) {
        size_t mid=lo+(hi-lo)/2,end=mid;
        int measured;
        if(MB_CUR_MAX>1) {
            /* Advance to a complete character in the same locale as XmString. */
            end=lo;
            mblen(NULL,0);
            while(end<mid) {
                int step=mblen(text+end,len-end);
                if(step<=0) return fit;
                end+=step;
            }
            if(end>=hi) {hi=mid;continue;}
        }
        measured=prefix_width251(font,text,end)+dots;
        if(measured<=room) {
            fit.bytes=lo=end;
            fit.width=measured;
        } else hi=mid;
    }
    return fit;
}
typedef void (*cell_mark251)(void *,int,int,int);
static int visit_toggles251(struct layout251 *l,XmFontList font,const char *row,int x,
                            cell_mark251 draw,void *data) {
    int j,used=0,target=0,space=1,last=last_visible251(l);
    const char *p=row+strlen(row)+1;
    if(font) {
        used=cell_width251(font,row);
        space=cell_width251(font," ");
        if(space<1) space=1;
    }
    for(j=0;j<l->ncols;j++) {
        struct column251 *c=&l->columns[j];
        int tag=(unsigned char)*p++;
        size_t len=strlen(p);
        if(c->visible) {
            if(!font) {
                if(tag&16) return j;
            } else {
                int width=cell_width251(font,p);
                struct fitted251 fit=fit_cell251(font,c,tag,p,len,width,target,used,space,j==last);
                used+=fit.pad*space;
                if(tag&MARK_CELL251) {
                    int side=prefix_width251(font,p,3);
                    if(draw) draw(data,used,side,tag);
                    else if(x>=used && x<used+side) return j;
                }
                target+=c->measured;
                used+=fit.width;
            }
        }
        p+=len+1;
    }
    return -1;
}
static int toggle_at251(struct layout251 *l,XmFontList font,const char *row,int x) {
    return visit_toggles251(l,font,row,x,NULL,NULL);
}
static XmString column_row251(struct row_batch251 *batch,struct layout251 *l,const char **next) {
    const char *p=*next;
    int j,last,used,target=0,space=batch->space;
    size_t n=strlen(p);
    *next=p+n+1;
    if(!l || !l->ncols) return XmStringCreateLtoR((char *)p,XmFONTLIST_DEFAULT_TAG);
    last=last_visible251(l);
    used=read_width251(batch,p);
    if(n>=batch->capacity) {
        batch->capacity=n+64;
        batch->line=XtRealloc(batch->line,batch->capacity);
    }
    memcpy(batch->line,p,n+1);
    p=*next;
    for(j=0;j<l->ncols;j++) {
        struct column251 *c=l->columns+j;
        int tag=*p;
        int width;
        struct fitted251 fit;
        size_t len=strlen(++p);
        if(!c->visible) {p+=len+1;continue;}
        width=c->width?cell_width251(batch->font,p):read_width251(batch,p);
        fit=fit_cell251(batch->font,c,tag,p,len,width,target,used,space,j==last);
        if(n+fit.pad+fit.bytes+fit.dots>=batch->capacity) {
            batch->capacity=n+fit.pad+fit.bytes+fit.dots+64;
            batch->line=XtRealloc(batch->line,batch->capacity);
        }
        memset(batch->line+n,' ',fit.pad);
        n+=fit.pad;
        memcpy(batch->line+n,p,fit.bytes);
        n+=fit.bytes;
        memset(batch->line+n,'.',fit.dots);
        n+=fit.dots;
        batch->line[n]=0;
        used+=fit.pad*space+fit.width;
        target+=c->measured;
        p+=len+1;
    }
    *next=p;
    return XmStringCreateLtoR(batch->line,XmFONTLIST_DEFAULT_TAG);
}
static int fill_rows251(Widget list,struct layout251 *layout,struct item251 *item,
                        struct binding251 *binding,int replace) {
    struct row_batch251 batch={0};
    XmString rows[32];
    const char *next=item->text;
    int remaining=item->length,i,count;
    int ok=measure_columns251(list,layout,item,binding,&batch);
    if(ok && replace) XmListDeleteAllItems(list);
    while(ok && remaining>0) {
        count=remaining>32?32:remaining;
        for(i=0;i<count;i++) {
            rows[i]=column_row251(&batch,layout,&next);
            if(!rows[i]) {ok=0;break;}
        }
        if(ok) XmListAddItemsUnselected(list,rows,count,0);
        while(i) XmStringFree(rows[--i]);
        remaining-=count;
    }
    if(batch.line) XtFree(batch.line);
    if(batch.widths) XtFree((char *)batch.widths);
    return ok;
}
