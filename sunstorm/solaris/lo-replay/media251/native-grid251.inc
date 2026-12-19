/* Measure from the innermost form out. Allocate space for spanning
   children after the single-cell minima are known. */
static Widget grid_child251(Widget grid,Widget child) {
    while(child && XtParent(child)!=grid) child=XtParent(child);
    return child;
}
/* Compress empty tracks. A distant attachment must not allocate its
   index in words on a small SPARC. Only occupied boundaries matter. */
#include <limits.h>
struct edge251 {int index,offset;};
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
static int arrange_grid251(struct form251 *f,int index) {
    Widget grid=f->widgets[index];
    struct edge251 *edges;
    int i,n=0,axis;
    for(i=index+1;i<f->count;i++) if(f->layout[i].parent==index) ++n;
    if(!n) return 1;
    if(n>INT_MAX/2) return 0;
    edges=calloc(2*n,sizeof(*edges));
    if(!edges) return 0;
    for(axis=0;axis<2;axis++) {
        int pass,count=0,unique=0;
        for(i=index+1;i<f->count;i++) {
            struct layout251 *l=&f->layout[i];
            int start,span;
            if(l->parent!=index) continue;
            start=l->cell[axis];span=l->span[axis];
            if(start<0 || span<1 || start>INT_MAX-span) goto bad;
            edges[count++].index=start;
            edges[count++].index=start+span;
        }
        qsort(edges,count,sizeof(*edges),edge_cmp251);
        for(i=0;i<count;i++) {
            if(unique && edges[unique-1].index==edges[i].index) continue;
            edges[unique].index=edges[i].index;
            edges[unique++].offset=0;
        }
        for(pass=0;pass<2;pass++) for(i=index+1;i<f->count;i++) {
            struct layout251 *l=&f->layout[i];
            Widget child;
            Dimension size;
            int start,end,need,j;
            if(l->parent!=index || (l->span[axis]>1)!=pass) continue;
            child=grid_child251(grid,f->widgets[i]);
            if(!child) goto bad;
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
            need=size+4;
            for(j=start+1;j<=end && need>0;j++) need-=edges[j].offset;
            if(need>0) edges[end].offset+=need;
        }
        for(i=1;i<unique;i++) {
            edges[i].offset+=edges[i-1].offset;
            if(edges[i].offset>32767) goto bad;
        }
        XtVaSetValues(grid,axis?XmNheight:XmNwidth,edges[unique-1].offset,NULL);
        for(i=index+1;i<f->count;i++) {
            struct layout251 *l=&f->layout[i];
            int start,end;
            Widget child;
            if(l->parent!=index) continue;
            child=grid_child251(grid,f->widgets[i]);
            start=edges[edge_index251(edges,unique,l->cell[axis])].offset;
            end=edges[edge_index251(edges,unique,l->cell[axis]+l->span[axis])].offset;
            XtVaSetValues(child,axis?XmNtopAttachment:XmNleftAttachment,XmATTACH_FORM,
                axis?XmNtopOffset:XmNleftOffset,start,axis?XmNheight:XmNwidth,end-start-4,NULL);
        }
    }
    free(edges);
    return 1;
bad:
    free(edges);
    return 0;
}
