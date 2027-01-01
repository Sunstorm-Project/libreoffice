#ifndef WRAP251_H
#define WRAP251_H
/* 2 starts a toolbar, 1 a group, -1 joins a split button. */
struct slot251 { int width,height,boundary,x,y; };
static int wrap251(struct slot251 *a, int count, int width) {
    int i=0,x=0,y=0,h=0;
    while(i<count) {
        int j=i+1, span=a[i].width;
        while(j<count && a[j].boundary<=0) span+=2+a[j++].width;
        if(x && (a[i].boundary==2 || x+8+span>width)) {
            y+=h+2; x=h=0;
        }
        if(x) x+=8;
        for(;i<j;++i) {
            int need=a[i].width;
            if(i+1<j && a[i+1].boundary<0) need+=2+a[i+1].width;
            if(x && a[i].boundary>=0 && x+need>width) {y+=h+2; x=h=0;}
            a[i].x=x; a[i].y=y;
            if(a[i].height>h) h=a[i].height;
            x+=a[i].width;
            if(i+1<j) x+=2;
        }
    }
    return y+h;
}
/* Rotate the same section layout for a left-docked tool strip. */
static int vertical251(struct slot251 *slots,int count,int height) {
    int i,w;
    for(i=0;i<count;++i) {
        int v=slots[i].width;
        slots[i].width=slots[i].height;
        slots[i].height=v;
    }
    w=wrap251(slots,count,height);
    for(i=0;i<count;++i) {
        int v=slots[i].width,x=slots[i].x;
        slots[i].width=slots[i].height;
        slots[i].height=v;
        slots[i].x=slots[i].y;
        slots[i].y=x;
    }
    return w;
}
#endif
