/* Measure from the innermost form out. Allocate space for spanning
   children after the single-cell minima are known. */
static Widget grid_child251(Widget grid,Widget child) {
    while(child && XtParent(child)!=grid) child=XtParent(child);
    return child;
}
static int arrange_grid251(struct form251 *f,int index) {
    Widget grid=f->widgets[index];
    int offsets[2][65]={{0}};
    int axis,i;
    for(axis=0;axis<2;axis++) {
        int pass,n=0;
        for(pass=0;pass<2;pass++) for(i=index+1;i<f->count;i++) {
            struct layout251 *l=&f->layout[i];
            Widget child;
            Dimension width,height;
            int start,span,need,j;
            if(l->parent!=index) continue;
            start=l->cell[axis];span=l->span[axis];
            if(start<0 || start>=64 || span<1 || span>64-start) return 0;
            if((span>1)!=pass) continue;
            child=grid_child251(grid,f->widgets[i]);
            if(!child) return 0;
            XtVaGetValues(child,XmNwidth,&width,XmNheight,&height,NULL);
            need=(axis?height:width)+4;
            for(j=start;j<start+span;j++) need-=offsets[axis][j+1];
            if(need>0) offsets[axis][start+span]+=need;
            if(start+span>n) n=start+span;
        }
        for(i=1;i<=n;i++) offsets[axis][i]+=offsets[axis][i-1];
        if(offsets[axis][n]>32767) return 0;
        if(n) XtVaSetValues(grid,axis?XmNheight:XmNwidth,offsets[axis][n],NULL);
    }
    for(i=index+1;i<f->count;i++) {
        struct layout251 *l=&f->layout[i];
        int x,y,w,h;
        Widget child;
        if(l->parent!=index) continue;
        child=grid_child251(grid,f->widgets[i]);
        x=offsets[0][l->cell[0]];y=offsets[1][l->cell[1]];
        w=offsets[0][l->cell[0]+l->span[0]]-x-4;
        h=offsets[1][l->cell[1]+l->span[1]]-y-4;
        XtVaSetValues(child,XmNleftAttachment,XmATTACH_FORM,XmNleftOffset,x,
            XmNtopAttachment,XmATTACH_FORM,XmNtopOffset,y,XmNwidth,w,XmNheight,h,NULL);
    }
    return 1;
}
