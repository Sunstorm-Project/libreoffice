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
static int measure_columns251(Widget list,struct layout251 *l,struct item251 *a,struct binding251 *binding) {
    Widget header;
    WidgetList kids;
    Cardinal count;
    XmFontList font=NULL;
    const char *p=a->text;
    int i,j,show=0,total=0;
    if(!l || !l->ncols) return 1;
    XtVaGetValues(list,XmNfontList,&font,NULL);
    if(!font) return 0;
    header=XtNameToWidget(XtParent(XtParent(list)),"headings");
    if(!header && !XtIsRealized(list)) return 0;
    for(j=0;j<l->ncols;j++) {
        struct column251 *c=l->columns+j;
        c->measured=c->width?c->width:cell_width251(font,c->title)+16;
        if(c->visible && *c->title) show=1;
    }
    for(i=0;i<a->length;i++) {
        int prefix=cell_width251(font,p);
        p+=strlen(p)+1;
        for(j=0;j<l->ncols;j++) {
            struct column251 *c=l->columns+j;
            ++p;
            if(c->visible) {
                if(!c->width) {
                    int width=prefix+cell_width251(font,p)+8;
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
static XmString column_row251(Widget list,struct layout251 *l,const char **next) {
    const char *p=*next;
    int j,used,target=0,space;
    XmFontList font=NULL;
    XmString result;
    char *out;
    size_t n=strlen(p);
    *next=p+n+1;
    if(!l || !l->ncols) return XmStringCreateLtoR((char *)p,XmFONTLIST_DEFAULT_TAG);
    XtVaGetValues(list,XmNfontList,&font,NULL);
    space=cell_width251(font," ");
    if(space<1) space=1;
    used=cell_width251(font,p);
    out=XtNewString(p);
    p=*next;
    for(j=0;j<l->ncols;j++) {
        struct column251 *c=l->columns+j;
        int align=*p?*p-1:c->align;
        int width,pad,slack;
        size_t len=strlen(++p);
        if(!c->visible) {p+=len+1;continue;}
        width=cell_width251(font,p);
        slack=c->measured-width-4;
        pad=target-used;
        if(slack>0) pad+=align==2?slack:align==1?slack/2:0;
        pad=pad>0?(pad+space/2)/space:target?1:0;
        out=XtRealloc(out,n+pad+len+1);
        memset(out+n,' ',pad);
        memcpy(out+n+pad,p,len+1);
        n+=pad+len;
        used+=pad*space+width;
        target+=c->measured;
        p+=len+1;
    }
    *next=p;
    result=XmStringCreateLtoR(out,XmFONTLIST_DEFAULT_TAG);
    XtFree(out);
    return result;
}
