/* Measure from the innermost form out. Allocate space for spanning
   children after the single-cell minima are known. */
static Widget grid_child251(Widget grid,Widget child) {
    while(child && XtParent(child)!=grid) child=XtParent(child);
    return child;
}
/* Compress empty tracks. A distant attachment must not allocate its
   index in words on a small SPARC. Only occupied boundaries matter. */
#include <limits.h>
struct edge251 {int index,offset,stretch,above,below;};
/* Each boundary has a minimum pixel offset and a share of excess
   space. XmForm recomputes positions when the parent changes size. */
static int grid_position251(int shares,int total) {
    return (int)(((long long)shares*GRID_BASE251+total/2)/total);
}
static int grid_pixel251(int position,int extent) {
    return (position*extent+GRID_BASE251/2)/GRID_BASE251;
}
static int edge_cmp251(const void *left,const void *right) {
    const struct edge251 *a=left,*b=right;
    return (a->index>b->index)-(a->index<b->index);
}
static int edge_index251(const struct edge251 *edges,int count,int key) {
    int lo=0,hi=count;
    while(lo<hi) {
        int mid=lo+(hi-lo)/2;
        if(edges[mid].index<key) lo=mid+1; else hi=mid;
    }
    return lo;
}
/* A box with flexible children is a one-dimensional form. Compute
   tracks on the mount copy only. The next mount may have a different
   child order or different visible pages. Ordinary boxes stay RowColumns. */
enum { FLEX_BOX251=4 };
static int pack_boxes251(struct layout251 *rows,const struct item251 *items,int fields) {
    int i;
    for(i=fields-1;i>=0;--i) {
        int parent=rows[i].parent;
        struct layout251 *box;
        if(parent<0) continue;
        if(parent>=i) return 0;
        box=rows+parent;
        if(items[parent].kind!=GROUPBOX251 || box->frame) continue;
        if(rows[i].grow || rows[i].align || (box->hidden&(GROW_X251|GROW_Y251))) {
            box->hidden|=FLEX_BOX251;
            box->grow|=rows[i].grow;
        }
    }
    for(i=0;i<fields;++i) {
        int parent=rows[i].parent;
        struct layout251 *box;
        if(parent<0 || items[parent].kind!=GROUPBOX251) continue;
        box=rows+parent;
        if(!(box->hidden&FLEX_BOX251)) continue;
        rows[i].cell[!!box->vertical]=box->value++;
        rows[i].cell[!box->vertical]=0;
        rows[i].span[0]=rows[i].span[1]=1;
    }
    for(i=0;i<fields;++i) {
        struct layout251 *box=rows+i;
        int spacing;
        if(items[i].kind!=GROUPBOX251 || !(box->hidden&FLEX_BOX251)) continue;
        spacing=box->count?box->count:4;
        box->value=box->vertical?1:spacing;
        box->count=box->vertical?spacing:1;
    }
    return 1;
}
struct grid_item251 {
    Widget child;
    struct layout251 *layout;
    int start,end,minimum,baseline;
};
static int arrange_grid251(struct form251 *f,int index) {
    Widget grid=f->widgets[index];
    struct edge251 *edges;
    struct grid_item251 *cells;
    int i,n=0,axis,k=0;
    for(i=index+1;i<f->count;i++) if(f->layout[i].parent==index) ++n;
    if(!n) return 1;
    if(n>INT_MAX/2) return 0;
    edges=calloc(2*n,sizeof(*edges));
    if(!edges) return 0;
    cells=calloc(n,sizeof(*cells));
    if(!cells) {free(edges);return 0;}
    for(i=index+1;i<f->count;i++) {
        if(f->layout[i].parent!=index) continue;
        cells[k].child=grid_child251(grid,f->widgets[i]);
        if(!cells[k].child) goto bad;
        cells[k++].layout=&f->layout[i];
    }
    for(axis=0;axis<2;axis++) {
        int pass,count=0,unique=0,maxTrack=0,stretch=0,extent;
        const struct layout251 *host=&f->layout[index];
        int encoded=axis?host->count:host->value;
        int gap=encoded?encoded-1:4;
        int equal=host->hidden&(1<<axis);
        if(encoded<0 || encoded>32767) goto bad;
        for(i=0;i<n;i++) {
            struct layout251 *l=cells[i].layout;
            int start,span;
            start=l->cell[axis];span=l->span[axis];
            if(start<0 || span<1 || start>INT_MAX-span) goto bad;
            edges[count++].index=start;
            edges[count++].index=start+span;
        }
        qsort(edges,count,sizeof(*edges),edge_cmp251);
        for(i=0;i<count;i++) {
            if(unique && edges[unique-1].index==edges[i].index) continue;
            edges[unique].index=edges[i].index;
            edges[unique].above=edges[unique].below=0;
            edges[unique].stretch=0;
            edges[unique++].offset=0;
        }
        for(pass=0;pass<2;pass++) for(i=0;i<n;i++) {
            struct layout251 *l=cells[i].layout;
            Widget child;
            Dimension size;
            int start,end,need,j;
            if((l->span[axis]>1)!=pass) continue;
            child=cells[i].child;
            XtVaGetValues(child,axis?XmNheight:XmNwidth,&size,NULL);
            {
                XtWidgetGeometry preferred;
                memset(&preferred,0,sizeof(preferred));
                XtQueryGeometry(child,NULL,&preferred);
                if(axis && (preferred.request_mode&CWHeight) && preferred.height>size)
                    size=preferred.height;
                if(!axis && (preferred.request_mode&CWWidth) && preferred.width>size)
                    size=preferred.width;
            }
            start=edge_index251(edges,unique,l->cell[axis]);
            end=edge_index251(edges,unique,l->cell[axis]+l->span[axis]);
            cells[i].start=start;
            cells[i].end=end;
            cells[i].minimum=size?size:1;
            need=cells[i].minimum+gap;
            /* Only text-bearing single-row widgets can supply an Xm
               baseline. A viewport has no text baseline and fills its row. */
            if(axis && !pass && (l->align>>4)==CELL_BASELINE251 && XmIsLabel(child)) {
                Dimension *lines=NULL;
                int num=0,above,below;
                if(!XmWidgetGetBaselines(child,&lines,&num) || !lines || num<1) {
                    if(lines) XtFree((char *)lines);
                    goto bad;
                }
                above=lines[0];XtFree((char *)lines);
                below=cells[i].minimum-above;
                if(below<0) goto bad;
                cells[i].baseline=above+1;
                if(above>edges[end].above) edges[end].above=above;
                if(below>edges[end].below) edges[end].below=below;
                need=edges[end].above+edges[end].below+gap;
            }
            if(l->grow&(1<<axis)) {
                /* A spanning request first uses already flexible tracks. */
                for(j=start+1;j<=end && !edges[j].stretch;j++) {}
                if(j>end) for(j=start+1;j<=end;j++) edges[j].stretch=1;
            }
            if(equal) {
                int cells=end-start;
                int track=need/cells+(need%cells!=0);
                if(track>maxTrack) maxTrack=track;
            } else if(!pass && need>edges[end].offset) {
                edges[end].offset=need;
            }
        }
        /* Now all expansion requests are known, including requests from
           later siblings. A wide label above an entry and a fixed button
           should enlarge the entry, not the empty area around the button.
           Keep sparse grids without flexible tracks anchored as before. */
        if(!equal) for(i=0;i<n;i++) {
            int j,flex=0,need,start=cells[i].start,end=cells[i].end;
            if(cells[i].layout->span[axis]==1) continue;
            need=cells[i].minimum+gap;
            for(j=start+1;j<=end && need>0;j++) {
                need-=edges[j].offset;
                flex+=edges[j].stretch;
            }
            if(need<=0) continue;
            if(!flex) edges[end].offset+=need;
            else for(j=start+1;j<=end && flex;j++) if(edges[j].stretch) {
                int share=need/flex;
                edges[j].offset+=share;
                need-=share;
                --flex;
            }
        }
        for(i=1;i<unique;i++) {
            if(equal) edges[i].offset=maxTrack;
            edges[i].offset+=edges[i-1].offset;
            stretch+=edges[i].stretch;
            edges[i].stretch=stretch;
            if(edges[i].offset>32767+(encoded?gap:0)) goto bad;
        }
        extent=edges[unique-1].offset-(encoded?gap:0);
        if(extent<=0 || extent>32767) goto bad;
        XtVaSetValues(grid,axis?XmNheight:XmNwidth,extent,NULL);
        for(i=0;i<n;i++) {
            struct layout251 *l=cells[i].layout;
            int start=cells[i].start,end=cells[i].end;
            Widget child=cells[i].child;
            int align=(l->align>>(axis*4))&15;
            int low=edges[start].offset,high=edges[end].offset-gap;
            int left=0,right=0;
            if(stretch) {
                left=grid_position251(equal?start:edges[start].stretch,equal?unique-1:stretch);
                right=grid_position251(equal?end:edges[end].stretch,equal?unique-1:stretch);
            }
            /* Fix the control's extent, not the track's. For a centered
               control the two edges follow the midpoint of the cell. */
            if(align==CELL_BASELINE251) {
                if(axis && cells[i].baseline) {
                    int spare=high-low-edges[end].above-edges[end].below;
                    if(spare<0) goto bad;
                    low+=spare/2+edges[end].above-(cells[i].baseline-1);
                    high=low+cells[i].minimum;
                    left=right=(left+right)/2;
                }
            } else if(align!=CELL_FILL251) {
                int slack=high-low-cells[i].minimum;
                if(slack<0) goto bad;
                if(align==CELL_END251) {low+=slack;left=right;}
                else if(align==CELL_CENTER251) {low+=slack/2;left=(left+right)/2;}
                high=low+cells[i].minimum;
                right=left;
            }
            if(stretch) {
                int a=low-grid_pixel251(left,extent);
                int b=grid_pixel251(right,extent)-high;
                XtVaSetValues(child,
                    axis?XmNtopAttachment:XmNleftAttachment,XmATTACH_POSITION,
                    axis?XmNtopPosition:XmNleftPosition,left,
                    axis?XmNtopOffset:XmNleftOffset,a,
                    axis?XmNbottomAttachment:XmNrightAttachment,XmATTACH_POSITION,
                    axis?XmNbottomPosition:XmNrightPosition,right,
                    axis?XmNbottomOffset:XmNrightOffset,b,NULL);
            } else {
                XtVaSetValues(child,axis?XmNtopAttachment:XmNleftAttachment,XmATTACH_FORM,
                    axis?XmNtopOffset:XmNleftOffset,low,
                    axis?XmNheight:XmNwidth,high-low,NULL);
            }
        }
    }
    free(cells);free(edges);
    return 1;
bad:
    free(cells);free(edges);
    return 0;
}
