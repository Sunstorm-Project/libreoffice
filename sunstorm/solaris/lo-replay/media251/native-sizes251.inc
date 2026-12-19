/* All members are bound before negotiation. Use Motif's preferred
   dimensions including the CDE font and any explicit size request. */
static int group_sizes251(struct form251 *f) {
    int axis,i;
    for(axis=0;axis<2;axis++) {
        int limit=0;
        Dimension *maximum;
        for(i=0;i<f->count;i++) {
            int id=f->layout[i].sizeGroup[axis];
            if(id<0 || id>f->count) return 0;
            if(id>limit) limit=id;
        }
        if(!limit) continue;
        maximum=calloc((size_t)limit+1,sizeof(*maximum));
        if(!maximum) return 0;
        for(i=0;i<f->count;i++) {
            int id=f->layout[i].sizeGroup[axis];
            Dimension w,h,d;
            XtWidgetGeometry pref;
            if(!id) continue;
            memset(&pref,0,sizeof(pref));
            XtVaGetValues(f->widgets[i],XmNwidth,&w,XmNheight,&h,NULL);
            XtQueryGeometry(f->widgets[i],NULL,&pref);
            if((pref.request_mode&CWWidth) && pref.width>w) w=pref.width;
            if((pref.request_mode&CWHeight) && pref.height>h) h=pref.height;
            d=axis?h:w;
            if(maximum[id]<d) maximum[id]=d;
        }
        for(i=0;i<f->count;i++) {
            int id=f->layout[i].sizeGroup[axis];
            if(id && maximum[id])
                XtVaSetValues(f->widgets[i],axis?XmNheight:XmNwidth,maximum[id],NULL);
        }
        free(maximum);
    }
    return 1;
}
